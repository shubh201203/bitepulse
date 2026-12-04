"""Master pipeline orchestrator for BitePulse ETL."""

from __future__ import annotations

import argparse
import csv
import hashlib
import os
import shutil
import sys
import time
from datetime import datetime
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Set

# Ensure project root is in sys.path
_PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
if str(_PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(_PROJECT_ROOT))

from config.settings import settings
from src.etl.cleaner import QuarantineCollector
from src.etl.loader import (
    ChunkedEventWriter,
    write_quarantine_logs,
    write_summary_report,
    write_table_outputs,
)
from src.etl.schema import TABLE_SCHEMAS
from src.etl.transformer import (
    transform_events_chunk,
    transform_experiment_assignments,
    transform_menu_items,
    transform_order_items,
    transform_orders,
    transform_restaurants,
    transform_sessions,
    transform_users,
)


def _safe_rmtree(path: Path) -> None:
    """Safely remove a directory tree, handling Windows transient file locks."""
    if not path.exists():
        return
    for _ in range(5):
        try:
            shutil.rmtree(path)
            return
        except Exception:
            time.sleep(0.05)
    try:
        shutil.rmtree(path, ignore_errors=True)
    except Exception:
        pass


def _read_csv_to_dicts(path: Path) -> List[Dict[str, Any]]:
    """Helper to read CSV into list of string dictionaries."""
    with open(path, "r", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        return list(reader)


def _compute_file_hash(path: Path) -> str:
    """Compute MD5 hash to verify raw file immutability."""
    hasher = hashlib.md5()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            hasher.update(chunk)
    return hasher.hexdigest()


def _validate_raw_headers(raw_dir: Path) -> None:
    """Validate that all raw CSV files contain all required schema columns upfront."""
    for table_name, schema_info in TABLE_SCHEMAS.items():
        csv_path = raw_dir / f"{table_name}.csv"
        if not csv_path.exists():
            raise FileNotFoundError(f"Missing required raw file: {csv_path}")
        with open(csv_path, "r", encoding="utf-8") as f:
            reader = csv.reader(f)
            try:
                header = [h.strip() for h in next(reader)]
            except StopIteration:
                raise ValueError(f"Raw file {table_name}.csv is empty (missing header)")

        missing = [col for col in schema_info["required_columns"] if col not in header]
        if missing:
            raise ValueError(
                f"Schema contract violation in '{table_name}.csv': missing required column(s): {missing}"
            )


class ETLPipeline:
    """Orchestrates end-to-end cleaning, transformation, and output generation."""

    def __init__(
        self,
        raw_dir: Optional[Path] = None,
        processed_dir: Optional[Path] = None,
        chunk_size: int = 100000,
        write_csv: bool = True,
        write_parquet: bool = True,
    ):
        self.raw_dir = Path(raw_dir or settings.DATA_RAW_DIR)
        self.processed_dir = Path(processed_dir or settings.DATA_PROCESSED_DIR)
        self.chunk_size = chunk_size
        self.write_csv = write_csv
        self.write_parquet = write_parquet

        self.quarantine = QuarantineCollector()

    def run(self, _publish_hook: Optional[Callable[[], None]] = None) -> Dict[str, Any]:
        """Execute full ETL pipeline with atomic transactional publication via directory swap."""
        start_time = time.time()
        print("=== BitePulse ETL Pipeline Execution ===")
        print(f"Raw source directory:       {self.raw_dir}")
        print(f"Processed target directory: {self.processed_dir}")

        # 1. Upfront Schema Validation: verify all required CSV headers exist
        _validate_raw_headers(self.raw_dir)

        # 2. Record raw files hashes to guarantee immutability
        raw_files = [
            "users.csv", "restaurants.csv", "menu_items.csv", "sessions.csv",
            "orders.csv", "order_items.csv", "events.csv", "experiment_assignments.csv"
        ]
        initial_hashes = {fname: _compute_file_hash(self.raw_dir / fname) for fname in raw_files}

        # 3. Initialize atomic staging and backup sibling directories
        # Must be siblings on the same drive volume to allow atomic NTFS rename
        staging_dir = self.processed_dir.parent / f".{self.processed_dir.name}_staging"
        backup_dir = self.processed_dir.parent / f".{self.processed_dir.name}_backup"

        _safe_rmtree(staging_dir)
        _safe_rmtree(backup_dir)
        staging_dir.mkdir(parents=True, exist_ok=True)
        staging_quarantine_dir = staging_dir / "quarantine"
        staging_quarantine_dir.mkdir(exist_ok=True)

        # Preserve .gitkeep if present in existing target directory
        gitkeep = self.processed_dir / ".gitkeep"
        if gitkeep.exists():
            try:
                shutil.copy2(gitkeep, staging_dir / ".gitkeep")
            except Exception:
                pass

        summary: Dict[str, Any] = {
            "execution_timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "raw_dir": str(self.raw_dir),
            "processed_dir": str(self.processed_dir),
            "input_row_counts": {},
            "processed_row_counts": {},
            "quarantined_row_counts": {},
            "row_reconciliation": {},
            "financial_reconciliation": {},
            "files_written": {},
        }

        try:
            # 4. Transform Users
            print("\n[1/7] Transforming Users...")
            raw_users = _read_csv_to_dicts(self.raw_dir / "users.csv")
            summary["input_row_counts"]["users"] = len(raw_users)
            clean_users, user_lookup = transform_users(raw_users, self.quarantine)
            summary["processed_row_counts"]["users"] = len(clean_users)
            u_out = write_table_outputs(clean_users, "users", staging_dir, self.write_csv, self.write_parquet)
            summary["files_written"]["users"] = u_out
            print(f"  -> Processed {len(clean_users):,} users ({len(self.quarantine.get_records('users'))} quarantined)")

            # 5. Transform Restaurants
            print("\n[2/7] Transforming Restaurants...")
            raw_restaurants = _read_csv_to_dicts(self.raw_dir / "restaurants.csv")
            summary["input_row_counts"]["restaurants"] = len(raw_restaurants)
            clean_restaurants, rst_lookup = transform_restaurants(raw_restaurants, self.quarantine)
            summary["processed_row_counts"]["restaurants"] = len(clean_restaurants)
            r_out = write_table_outputs(clean_restaurants, "restaurants", staging_dir, self.write_csv, self.write_parquet)
            summary["files_written"]["restaurants"] = r_out
            print(f"  -> Processed {len(clean_restaurants):,} restaurants ({len(self.quarantine.get_records('restaurants'))} quarantined)")

            # 6. Transform Menu Items
            print("\n[3/7] Transforming Menu Items...")
            raw_menu = _read_csv_to_dicts(self.raw_dir / "menu_items.csv")
            summary["input_row_counts"]["menu_items"] = len(raw_menu)
            clean_menu, item_lookup = transform_menu_items(raw_menu, rst_lookup, self.quarantine)
            summary["processed_row_counts"]["menu_items"] = len(clean_menu)
            m_out = write_table_outputs(clean_menu, "menu_items", staging_dir, self.write_csv, self.write_parquet)
            summary["files_written"]["menu_items"] = m_out
            print(f"  -> Processed {len(clean_menu):,} menu items ({len(self.quarantine.get_records('menu_items'))} quarantined)")

            # 7. Transform Sessions
            print("\n[4/7] Transforming Sessions...")
            raw_sessions = _read_csv_to_dicts(self.raw_dir / "sessions.csv")
            summary["input_row_counts"]["sessions"] = len(raw_sessions)
            clean_sessions, sess_lookup = transform_sessions(raw_sessions, user_lookup, self.quarantine)
            summary["processed_row_counts"]["sessions"] = len(clean_sessions)
            s_out = write_table_outputs(clean_sessions, "sessions", staging_dir, self.write_csv, self.write_parquet)
            summary["files_written"]["sessions"] = s_out
            print(f"  -> Processed {len(clean_sessions):,} sessions ({len(self.quarantine.get_records('sessions'))} quarantined)")

            # 8. Transform Orders & Order Items
            print("\n[5/7] Transforming Orders and Order Items...")
            raw_orders = _read_csv_to_dicts(self.raw_dir / "orders.csv")
            summary["input_row_counts"]["orders"] = len(raw_orders)
            clean_orders, order_lookup = transform_orders(raw_orders, sess_lookup, user_lookup, rst_lookup, self.quarantine)
            summary["processed_row_counts"]["orders"] = len(clean_orders)
            o_out = write_table_outputs(clean_orders, "orders", staging_dir, self.write_csv, self.write_parquet)
            summary["files_written"]["orders"] = o_out

            raw_items = _read_csv_to_dicts(self.raw_dir / "order_items.csv")
            summary["input_row_counts"]["order_items"] = len(raw_items)
            clean_items, order_subtotals = transform_order_items(raw_items, order_lookup, item_lookup, self.quarantine)
            summary["processed_row_counts"]["order_items"] = len(clean_items)
            oi_out = write_table_outputs(clean_items, "order_items", staging_dir, self.write_csv, self.write_parquet)
            summary["files_written"]["order_items"] = oi_out
            print(f"  -> Processed {len(clean_orders):,} orders and {len(clean_items):,} line items")

            # Financial Reconciliation Invariant
            total_subtotal = round(sum(o["subtotal_amount"] for o in clean_orders), 2)
            total_delivered_subtotal = round(sum(o["subtotal_amount"] for o in clean_orders if o["is_delivered"]), 2)
            total_items_subtotal = round(sum(i["item_subtotal"] for i in clean_items), 2)
            reconciled = (total_subtotal == total_items_subtotal)

            summary["financial_reconciliation"] = {
                "total_placed_revenue": total_subtotal,
                "total_delivered_revenue": total_delivered_subtotal,
                "sum_order_items_subtotal": total_items_subtotal,
                "subtotal_matches_order_items": reconciled,
            }

            # 9. Transform Events (Chunked Stream)
            print("\n[6/7] Transforming Behavioral Events (Chunked)...")
            event_writer = ChunkedEventWriter(staging_dir, self.write_csv, self.write_parquet)
            events_path = self.raw_dir / "events.csv"

            seen_event_ids: Set[str] = set()
            raw_events_count = 0
            transformed_events_count = 0

            with open(events_path, "r", encoding="utf-8") as fp:
                reader = csv.DictReader(fp)
                chunk: List[Dict[str, Any]] = []
                for row in reader:
                    raw_events_count += 1
                    chunk.append(row)
                    if len(chunk) >= self.chunk_size:
                        clean_chunk = transform_events_chunk(
                            chunk, sess_lookup, user_lookup, rst_lookup, item_lookup,
                            self.quarantine, seen_event_ids
                        )
                        event_writer.write_chunk(clean_chunk)
                        transformed_events_count += len(clean_chunk)
                        chunk = []
                        print(f"    Processed {transformed_events_count:,} events...", end="\r")

                if chunk:
                    clean_chunk = transform_events_chunk(
                        chunk, sess_lookup, user_lookup, rst_lookup, item_lookup,
                        self.quarantine, seen_event_ids
                    )
                    event_writer.write_chunk(clean_chunk)
                    transformed_events_count += len(clean_chunk)

            evt_out = event_writer.close()
            summary["input_row_counts"]["events"] = raw_events_count
            summary["processed_row_counts"]["events"] = transformed_events_count
            summary["files_written"]["events"] = evt_out
            print(f"\n  -> Processed {transformed_events_count:,} events ({len(self.quarantine.get_records('events'))} quarantined)")

            # 10. Transform Experiment Assignments
            print("\n[7/7] Transforming Experiment Assignments...")
            raw_exp = _read_csv_to_dicts(self.raw_dir / "experiment_assignments.csv")
            summary["input_row_counts"]["experiment_assignments"] = len(raw_exp)
            clean_exp = transform_experiment_assignments(raw_exp, user_lookup, self.quarantine)
            summary["processed_row_counts"]["experiment_assignments"] = len(clean_exp)
            exp_out = write_table_outputs(clean_exp, "experiment_assignments", staging_dir, self.write_csv, self.write_parquet)
            summary["files_written"]["experiment_assignments"] = exp_out
            print(f"  -> Processed {len(clean_exp):,} assignments ({len(self.quarantine.get_records('experiment_assignments'))} quarantined)")

            # 11. Write Quarantine Logs into Staging
            write_quarantine_logs(self.quarantine.get_all(), staging_quarantine_dir)
            tables = [
                "users", "restaurants", "menu_items", "sessions",
                "orders", "order_items", "events", "experiment_assignments"
            ]
            summary["quarantined_row_counts"] = {t: len(self.quarantine.get_records(t)) for t in tables}

            # 12. Complete Row Count Reconciliation Check
            reconciliation_table = {}
            all_reconciled = True
            for t in tables:
                inp = summary["input_row_counts"].get(t, 0)
                proc = summary["processed_row_counts"].get(t, 0)
                quar = summary["quarantined_row_counts"].get(t, 0)
                is_rec = (inp == proc + quar)
                if not is_rec:
                    all_reconciled = False
                reconciliation_table[t] = {
                    "input": inp,
                    "processed": proc,
                    "quarantined": quar,
                    "reconciled": is_rec,
                }

            summary["row_reconciliation"] = {
                "all_tables_reconciled": all_reconciled,
                "table_breakdown": reconciliation_table,
            }

            # 13. Verify Raw Files Immutability
            for fname, orig_hash in initial_hashes.items():
                current_hash = _compute_file_hash(self.raw_dir / fname)
                if current_hash != orig_hash:
                    raise RuntimeError(f"Raw file {fname} was modified during ETL pipeline!")
            summary["raw_files_immutable"] = True

            # 14. Adjust files_written paths to reflect published processed_dir
            for tbl, file_info in summary["files_written"].items():
                for key in ["parquet_path", "csv_path"]:
                    if key in file_info and file_info[key]:
                        file_info[key] = str(self.processed_dir / Path(file_info[key]).name)

            # Write Summary to Staging
            total_runtime = time.time() - start_time
            summary["runtime_seconds"] = round(total_runtime, 2)
            write_summary_report(summary, staging_dir)

            # 15. TRANSACTIONAL PUBLICATION VIA DIRECTORY SWAP
            # Guaranteed all-or-nothing publication on Windows/NTFS:
            # 1. If target exists, rename target -> backup (instantaneous NTFS metadata move).
            # 2. Rename staging -> target (instantaneous promotion of complete new output).
            # 3. If any failure occurs during this sequence, roll back: rename backup -> target.
            # 4. Cleanup backup only after promotion is confirmed.
            target_existed = self.processed_dir.exists()
            if target_existed:
                os.rename(self.processed_dir, backup_dir)

            # Injected failure hook for testing transactional publish safety
            if _publish_hook:
                _publish_hook()

            os.rename(staging_dir, self.processed_dir)

            # Publication succeeded: cleanup backup directory
            if backup_dir.exists():
                _safe_rmtree(backup_dir)

            print(f"\nETL Execution Complete in {total_runtime:.2f} seconds.")
            print(f"Summary report saved to: {self.processed_dir / 'etl_run_summary.json'}")
            return summary

        except Exception as e:
            # TRANSACTIONAL ROLLBACK: If publication failed after target was moved to backup, restore backup
            if backup_dir.exists() and not self.processed_dir.exists():
                try:
                    os.rename(backup_dir, self.processed_dir)
                except Exception:
                    pass
            # Cleanup temporary staging and backup artifacts
            if staging_dir.exists():
                _safe_rmtree(staging_dir)
            if self.processed_dir.exists() and backup_dir.exists():
                _safe_rmtree(backup_dir)
            raise e


def main():
    parser = argparse.ArgumentParser(description="BitePulse ETL Pipeline")
    parser.add_argument("--raw-dir", type=str, default=None, help="Input directory containing raw CSVs")
    parser.add_argument("--processed-dir", type=str, default=None, help="Output directory for processed data")
    parser.add_argument("--chunk-size", type=int, default=100000, help="Chunk size for streaming event processing")
    parser.add_argument("--no-csv", action="store_true", help="Do not write processed CSV files")
    parser.add_argument("--no-parquet", action="store_true", help="Do not write processed Parquet files")

    args = parser.parse_args()

    pipeline = ETLPipeline(
        raw_dir=Path(args.raw_dir) if args.raw_dir else None,
        processed_dir=Path(args.processed_dir) if args.processed_dir else None,
        chunk_size=args.chunk_size,
        write_csv=not args.no_csv,
        write_parquet=not args.no_parquet,
    )
    pipeline.run()


if __name__ == "__main__":
    main()
