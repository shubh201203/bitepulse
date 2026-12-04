"""Storage writer for processed Parquet, CSV, quarantine logs, and ETL run summaries."""

from __future__ import annotations

import csv
import json
from pathlib import Path
from typing import Any, Dict, List, Optional

import pandas as pd
import pyarrow as pa
import pyarrow.parquet as pq

# Processed Schema Column Lists
PROCESSED_TABLE_COLUMNS: Dict[str, List[str]] = {
    "users": [
        "user_id", "signup_timestamp", "signup_date", "signup_cohort_month",
        "acquisition_channel", "city", "device_family"
    ],
    "restaurants": [
        "restaurant_id", "restaurant_name", "city", "cuisine_type",
        "pricing_tier", "commission_rate", "average_rating", "is_active"
    ],
    "menu_items": [
        "item_id", "restaurant_id", "item_name", "item_category", "price", "is_vegetarian"
    ],
    "sessions": [
        "session_id", "user_id", "session_start", "session_end",
        "session_date", "session_hour", "duration_seconds", "platform",
        "referrer_medium", "is_bounce"
    ],
    "orders": [
        "order_id", "session_id", "user_id", "restaurant_id",
        "order_timestamp", "delivery_timestamp", "order_date", "order_month", "order_hour",
        "order_status", "is_delivered", "is_cancelled", "is_refunded",
        "subtotal_amount", "delivery_fee", "discount_amount", "tip_amount", "total_amount",
        "platform_commission", "payment_method", "delivery_time_minutes"
    ],
    "order_items": [
        "order_item_id", "order_id", "item_id", "quantity", "unit_price", "item_subtotal"
    ],
    "events": [
        "event_id", "session_id", "user_id", "event_timestamp",
        "event_date", "event_type", "screen_name", "restaurant_id", "item_id"
    ],
    "experiment_assignments": [
        "assignment_id", "user_id", "experiment_id", "experiment_name", "variant",
        "assigned_at", "assigned_date"
    ],
}

# Explicit Arrow Schemas to prevent chunk type drift
EVENT_ARROW_SCHEMA = pa.schema([
    ("event_id", pa.string()),
    ("session_id", pa.string()),
    ("user_id", pa.string()),
    ("event_timestamp", pa.string()),
    ("event_date", pa.string()),
    ("event_type", pa.string()),
    ("screen_name", pa.string()),
    ("restaurant_id", pa.string()),
    ("item_id", pa.string()),
])


def write_table_outputs(
    records: List[Dict[str, Any]],
    table_name: str,
    output_dir: Path,
    write_csv: bool = True,
    write_parquet: bool = True,
) -> Dict[str, Any]:
    """Write transformed records to Parquet and/or CSV in data/processed."""
    output_dir.mkdir(parents=True, exist_ok=True)
    results = {}

    cols = PROCESSED_TABLE_COLUMNS.get(table_name, [])
    if not records:
        df = pd.DataFrame(columns=cols)
    else:
        df = pd.DataFrame(records)

    # Cast nullable columns explicitly
    if table_name == "orders" and not df.empty:
        df["delivery_time_minutes"] = df["delivery_time_minutes"].astype("Int64")
        df["delivery_timestamp"] = df["delivery_timestamp"].astype("string")
    elif table_name == "events" and not df.empty:
        df["restaurant_id"] = df["restaurant_id"].astype("string")
        df["item_id"] = df["item_id"].astype("string")

    # 1. Parquet Output
    if write_parquet:
        parquet_path = output_dir / f"{table_name}.parquet"
        df.to_parquet(parquet_path, index=False, engine="pyarrow")
        results["parquet_path"] = str(parquet_path)
        results["parquet_size_mb"] = round(parquet_path.stat().st_size / (1024 * 1024), 2)

    # 2. Clean CSV Output
    if write_csv:
        csv_path = output_dir / f"{table_name}.csv"
        df.to_csv(csv_path, index=False, na_rep="", encoding="utf-8")
        results["csv_path"] = str(csv_path)
        results["csv_size_mb"] = round(csv_path.stat().st_size / (1024 * 1024), 2)

    results["row_count"] = len(df)
    return results


class ChunkedEventWriter:
    """Streams large event datasets to Parquet and CSV in bounded chunks to prevent memory spikes."""

    def __init__(self, output_dir: Path, write_csv: bool = True, write_parquet: bool = True):
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)
        self.write_csv = write_csv
        self.write_parquet = write_parquet

        self.csv_path = self.output_dir / "events.csv"
        self.parquet_path = self.output_dir / "events.parquet"

        self._csv_file = None
        self._csv_writer = None
        self._parquet_writer = None
        self._total_rows = 0
        self._schema = EVENT_ARROW_SCHEMA

    def _init_writers(self, fieldnames: List[str]) -> None:
        if self.write_csv and self._csv_file is None:
            self._csv_file = open(self.csv_path, "w", newline="", encoding="utf-8")
            self._csv_writer = csv.DictWriter(self._csv_file, fieldnames=fieldnames)
            self._csv_writer.writeheader()

        if self.write_parquet and self._parquet_writer is None:
            self._parquet_writer = pq.ParquetWriter(self.parquet_path, self._schema, compression="snappy")

    def write_chunk(self, chunk: List[Dict[str, Any]]) -> None:
        """Append a chunk of events to CSV and Parquet."""
        if not chunk:
            return

        if self._csv_file is None and self.write_csv:
            self._init_writers(list(chunk[0].keys()))
        elif self._parquet_writer is None and self.write_parquet:
            self._init_writers(list(chunk[0].keys()))

        if self.write_csv and self._csv_writer:
            csv_rows = [
                {k: ("" if v is None else v) for k, v in row.items()}
                for row in chunk
            ]
            self._csv_writer.writerows(csv_rows)

        if self.write_parquet and self._parquet_writer:
            df_chunk = pd.DataFrame(chunk)
            for col in ["restaurant_id", "item_id"]:
                if col in df_chunk.columns:
                    df_chunk[col] = df_chunk[col].astype("string")
            arrow_table = pa.Table.from_pandas(df_chunk, schema=self._schema, preserve_index=False)
            self._parquet_writer.write_table(arrow_table)

        self._total_rows += len(chunk)

    def close(self) -> Dict[str, Any]:
        """Close open file handles and return metadata."""
        if self._total_rows == 0:
            cols = PROCESSED_TABLE_COLUMNS["events"]
            if self.write_csv:
                with open(self.csv_path, "w", newline="", encoding="utf-8") as f:
                    writer = csv.DictWriter(f, fieldnames=cols)
                    writer.writeheader()
            if self.write_parquet:
                empty_table = pa.Table.from_arrays(
                    [pa.array([], type=f.type) for f in self._schema],
                    schema=self._schema
                )
                pq.write_table(empty_table, self.parquet_path)
        else:
            if self._csv_file:
                self._csv_file.close()
            if self._parquet_writer:
                self._parquet_writer.close()

        csv_mb = round(self.csv_path.stat().st_size / (1024 * 1024), 2) if self.csv_path.exists() else 0.0
        parquet_mb = round(self.parquet_path.stat().st_size / (1024 * 1024), 2) if self.parquet_path.exists() else 0.0

        return {
            "row_count": self._total_rows,
            "csv_path": str(self.csv_path),
            "csv_size_mb": csv_mb,
            "parquet_path": str(self.parquet_path),
            "parquet_size_mb": parquet_mb,
        }


def write_quarantine_logs(
    quarantine_records: Dict[str, List[Dict[str, Any]]],
    quarantine_dir: Path,
) -> Dict[str, int]:
    """Write quarantined records to dedicated CSV logs with audit reasons."""
    quarantine_dir.mkdir(parents=True, exist_ok=True)
    counts = {}

    for table_name, records in quarantine_records.items():
        counts[table_name] = len(records)
        if records:
            out_file = quarantine_dir / f"{table_name}_quarantine.csv"
            with open(out_file, "w", newline="", encoding="utf-8") as f:
                writer = csv.DictWriter(
                    f, fieldnames=["record_data", "quarantine_reason", "quarantine_timestamp"]
                )
                writer.writeheader()
                writer.writerows(records)

    return counts


def write_summary_report(
    summary_data: Dict[str, Any],
    output_dir: Path,
) -> Path:
    """Save structured execution summary as JSON in data/processed."""
    summary_path = output_dir / "etl_run_summary.json"
    with open(summary_path, "w", encoding="utf-8") as f:
        json.dump(summary_data, f, indent=2)
    return summary_path
