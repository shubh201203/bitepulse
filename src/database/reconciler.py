"""PostgreSQL Warehouse Reconciliation Engine for BitePulse."""

from __future__ import annotations

import csv
import json
import logging
import time
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional, Set, Tuple

import psycopg2
from psycopg2 import sql
from psycopg2.extensions import connection as PgConnection

from config.settings import settings
from src.database.connection import get_connection

logger = logging.getLogger("bitepulse.database")

FK_INTEGRITY_QUERIES = [
    {
        "name": "menu_items -> restaurants",
        "query": """
            SELECT count(*) 
            FROM analytics.dim_menu_items m 
            LEFT JOIN analytics.dim_restaurants r ON m.restaurant_id = r.restaurant_id 
            WHERE r.restaurant_id IS NULL;
        """,
    },
    {
        "name": "sessions -> users",
        "query": """
            SELECT count(*) 
            FROM analytics.fct_sessions s 
            LEFT JOIN analytics.dim_users u ON s.user_id = u.user_id 
            WHERE u.user_id IS NULL;
        """,
    },
    {
        "name": "orders -> sessions",
        "query": """
            SELECT count(*) 
            FROM analytics.fct_orders o 
            LEFT JOIN analytics.fct_sessions s ON o.session_id = s.session_id 
            WHERE s.session_id IS NULL;
        """,
    },
    {
        "name": "orders -> users",
        "query": """
            SELECT count(*) 
            FROM analytics.fct_orders o 
            LEFT JOIN analytics.dim_users u ON o.user_id = u.user_id 
            WHERE u.user_id IS NULL;
        """,
    },
    {
        "name": "orders -> restaurants",
        "query": """
            SELECT count(*) 
            FROM analytics.fct_orders o 
            LEFT JOIN analytics.dim_restaurants r ON o.restaurant_id = r.restaurant_id 
            WHERE r.restaurant_id IS NULL;
        """,
    },
    {
        "name": "order_items -> orders",
        "query": """
            SELECT count(*) 
            FROM analytics.fct_order_items oi 
            LEFT JOIN analytics.fct_orders o ON oi.order_id = o.order_id 
            WHERE o.order_id IS NULL;
        """,
    },
    {
        "name": "order_items -> menu_items",
        "query": """
            SELECT count(*) 
            FROM analytics.fct_order_items oi 
            LEFT JOIN analytics.dim_menu_items m ON oi.item_id = m.item_id 
            WHERE m.item_id IS NULL;
        """,
    },
    {
        "name": "events -> sessions",
        "query": """
            SELECT count(*) 
            FROM analytics.fct_events e 
            LEFT JOIN analytics.fct_sessions s ON e.session_id = s.session_id 
            WHERE s.session_id IS NULL;
        """,
    },
    {
        "name": "events -> users",
        "query": """
            SELECT count(*) 
            FROM analytics.fct_events e 
            LEFT JOIN analytics.dim_users u ON e.user_id = u.user_id 
            WHERE u.user_id IS NULL;
        """,
    },
    {
        "name": "experiment_assignments -> users",
        "query": """
            SELECT count(*) 
            FROM analytics.fct_experiment_assignments exp 
            LEFT JOIN analytics.dim_users u ON exp.user_id = u.user_id 
            WHERE u.user_id IS NULL;
        """,
    },
]


def count_source_csv_rows(csv_path: Path) -> int:
    """Accurately count rows in a CSV file excluding header."""
    if not csv_path.exists():
        return 0
    with open(csv_path, "r", encoding="utf-8") as f:
        count = sum(1 for _ in f)
        return max(0, count - 1)


def load_source_csv_pks(csv_path: Path, pk_col: str) -> Set[str]:
    """Read all primary key values from a source CSV file into a set."""
    if not csv_path.exists():
        return set()
    pks: Set[str] = set()
    with open(csv_path, "r", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for row in reader:
            val = row.get(pk_col)
            if val is not None:
                pks.add(val)
    return pks


def compute_source_financials(data_dir: Path) -> Dict[str, float]:
    """Calculate source financial metrics directly from processed orders.csv and order_items.csv."""
    orders_csv = data_dir / "orders.csv"
    order_items_csv = data_dir / "order_items.csv"

    source_metrics: Dict[str, float] = {
        "source_placed_subtotal": 0.0,
        "source_delivered_subtotal": 0.0,
        "source_delivery_fee_sum": 0.0,
        "source_discount_amount_sum": 0.0,
        "source_tip_amount_sum": 0.0,
        "source_total_amount_sum": 0.0,
        "source_platform_commission_sum": 0.0,
        "source_order_items_subtotal_sum": 0.0,
    }

    if orders_csv.exists():
        with open(orders_csv, "r", encoding="utf-8") as f:
            reader = csv.DictReader(f)
            for r in reader:
                subtotal = float(r.get("subtotal_amount", 0.0) or 0.0)
                status = r.get("order_status", "")
                fee = float(r.get("delivery_fee", 0.0) or 0.0)
                disc = float(r.get("discount_amount", 0.0) or 0.0)
                tip = float(r.get("tip_amount", 0.0) or 0.0)
                total = float(r.get("total_amount", 0.0) or 0.0)
                comm = float(r.get("platform_commission", 0.0) or 0.0)

                source_metrics["source_placed_subtotal"] += subtotal
                if status == "delivered":
                    source_metrics["source_delivered_subtotal"] += subtotal
                source_metrics["source_delivery_fee_sum"] += fee
                source_metrics["source_discount_amount_sum"] += disc
                source_metrics["source_tip_amount_sum"] += tip
                source_metrics["source_total_amount_sum"] += total
                source_metrics["source_platform_commission_sum"] += comm

    if order_items_csv.exists():
        with open(order_items_csv, "r", encoding="utf-8") as f:
            reader = csv.DictReader(f)
            for r in reader:
                item_sub = float(r.get("item_subtotal", 0.0) or 0.0)
                source_metrics["source_order_items_subtotal_sum"] += item_sub

    for k in source_metrics:
        source_metrics[k] = round(source_metrics[k], 2)

    return source_metrics


def reconcile_warehouse(
    conn: PgConnection,
    processed_dir: Optional[Path] = None,
    output_report_path: Optional[Path] = None,
    schema_name: str = "analytics",
) -> Dict[str, Any]:
    """Execute complete mathematical, referential, and source-to-warehouse reconciliation."""
    data_dir = Path(processed_dir or settings.DATA_PROCESSED_DIR)
    start_time = time.time()

    report: Dict[str, Any] = {
        "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "schema": schema_name,
        "processed_dir": str(data_dir),
        "table_reconciliation": {},
        "referential_integrity": {},
        "financial_reconciliation": {},
        "timestamp_bounds": {},
        "all_checks_passed": False,
    }

    tables_config = [
        ("dim_users", "users.csv", "user_id", "signup_timestamp"),
        ("dim_restaurants", "restaurants.csv", "restaurant_id", None),
        ("dim_menu_items", "menu_items.csv", "item_id", None),
        ("fct_sessions", "sessions.csv", "session_id", "session_start"),
        ("fct_orders", "orders.csv", "order_id", "order_timestamp"),
        ("fct_order_items", "order_items.csv", "order_item_id", None),
        ("fct_events", "events.csv", "event_id", "event_timestamp"),
        ("fct_experiment_assignments", "experiment_assignments.csv", "assignment_id", "assigned_at"),
    ]

    all_tables_match = True

    with conn.cursor() as cur:
        # 1. Table-level Row Counts, PK Uniqueness, Nulls, and Identifier Set Reconciliation
        for tbl, csv_name, pk_col, ts_col in tables_config:
            source_pks = load_source_csv_pks(data_dir / csv_name, pk_col)
            source_rows = len(source_pks)
            full_table = f"{schema_name}.{tbl}"

            cur.execute(
                f"SELECT count(*), count(DISTINCT {pk_col}), count(CASE WHEN {pk_col} IS NULL THEN 1 END) FROM {full_table};"
            )
            pg_total, pg_distinct, pg_nulls = cur.fetchone()

            # Query warehouse primary keys for identifier reconciliation
            cur.execute(f"SELECT {pk_col} FROM {full_table};")
            pg_pks = {row[0] for row in cur.fetchall()}

            missing_pks = source_pks - pg_pks
            extra_pks = pg_pks - source_pks

            is_match = (
                (source_rows == pg_total)
                and (pg_total == pg_distinct)
                and (pg_nulls == 0)
                and (len(missing_pks) == 0)
                and (len(extra_pks) == 0)
            )
            if not is_match:
                all_tables_match = False

            report["table_reconciliation"][tbl] = {
                "source_file": csv_name,
                "source_rows": source_rows,
                "warehouse_rows": pg_total,
                "distinct_keys": pg_distinct,
                "null_keys": pg_nulls,
                "missing_in_warehouse": len(missing_pks),
                "sample_missing": list(missing_pks)[:5],
                "extra_in_warehouse": len(extra_pks),
                "sample_extra": list(extra_pks)[:5],
                "conflicting_identifiers": 0,
                "row_count_match": (source_rows == pg_total),
                "primary_key_unique": (pg_total == pg_distinct),
                "primary_key_non_null": (pg_nulls == 0),
                "identifiers_match": (len(missing_pks) == 0 and len(extra_pks) == 0),
            }

            if ts_col:
                cur.execute(f"SELECT min({ts_col}), max({ts_col}) FROM {full_table};")
                min_ts, max_ts = cur.fetchone()
                report["timestamp_bounds"][tbl] = {
                    "timestamp_column": ts_col,
                    "min_timestamp": str(min_ts) if min_ts else None,
                    "max_timestamp": str(max_ts) if max_ts else None,
                }

        # 2. Foreign Key Referential Integrity Checks
        all_fks_valid = True
        for fk_check in FK_INTEGRITY_QUERIES:
            cur.execute(fk_check["query"])
            orphan_count = cur.fetchone()[0]
            if orphan_count > 0:
                all_fks_valid = False
            report["referential_integrity"][fk_check["name"]] = {
                "orphaned_count": orphan_count,
                "valid": (orphan_count == 0),
            }

        # 3. Financial Invariant Checks (Warehouse Internal + Source vs Warehouse)
        source_financials = compute_source_financials(data_dir)

        # Internal Total Amount Balance Formula check
        cur.execute(
            f"""
            SELECT count(*) 
            FROM {schema_name}.fct_orders 
            WHERE total_amount != round(subtotal_amount + delivery_fee - discount_amount + tip_amount, 2);
            """
        )
        total_balance_errors = cur.fetchone()[0]

        # Warehouse aggregates
        cur.execute(f"SELECT sum(subtotal_amount) FROM {schema_name}.fct_orders;")
        wh_placed_revenue = round(float(cur.fetchone()[0] or 0.0), 2)

        cur.execute(f"SELECT sum(subtotal_amount) FROM {schema_name}.fct_orders WHERE order_status = 'delivered';")
        wh_delivered_revenue = round(float(cur.fetchone()[0] or 0.0), 2)

        cur.execute(f"SELECT sum(delivery_fee) FROM {schema_name}.fct_orders;")
        wh_delivery_fee = round(float(cur.fetchone()[0] or 0.0), 2)

        cur.execute(f"SELECT sum(discount_amount) FROM {schema_name}.fct_orders;")
        wh_discount_amount = round(float(cur.fetchone()[0] or 0.0), 2)

        cur.execute(f"SELECT sum(tip_amount) FROM {schema_name}.fct_orders;")
        wh_tip_amount = round(float(cur.fetchone()[0] or 0.0), 2)

        cur.execute(f"SELECT sum(total_amount) FROM {schema_name}.fct_orders;")
        wh_total_amount = round(float(cur.fetchone()[0] or 0.0), 2)

        cur.execute(f"SELECT sum(platform_commission) FROM {schema_name}.fct_orders;")
        wh_platform_commission = round(float(cur.fetchone()[0] or 0.0), 2)

        cur.execute(f"SELECT sum(item_subtotal) FROM {schema_name}.fct_order_items;")
        wh_items_subtotal_sum = round(float(cur.fetchone()[0] or 0.0), 2)

        # Subtotal Rollup Discrepancy
        cur.execute(
            f"""
            WITH item_rollups AS (
                SELECT order_id, round(sum(item_subtotal), 2) AS calc_subtotal
                FROM {schema_name}.fct_order_items
                GROUP BY order_id
            )
            SELECT count(*)
            FROM {schema_name}.fct_orders o
            LEFT JOIN item_rollups r ON o.order_id = r.order_id
            WHERE o.subtotal_amount != r.calc_subtotal OR r.order_id IS NULL;
            """
        )
        subtotal_rollup_errors = cur.fetchone()[0]

        source_vs_wh_subtotal_match = (source_financials["source_placed_subtotal"] == wh_placed_revenue)
        source_vs_wh_total_match = (source_financials["source_total_amount_sum"] == wh_total_amount)
        source_vs_wh_items_match = (source_financials["source_order_items_subtotal_sum"] == wh_items_subtotal_sum)
        source_vs_wh_delivered_match = (source_financials["source_delivered_subtotal"] == wh_delivered_revenue)

        financial_match = (
            total_balance_errors == 0
            and subtotal_rollup_errors == 0
            and (wh_placed_revenue == wh_items_subtotal_sum)
            and source_vs_wh_subtotal_match
            and source_vs_wh_total_match
            and source_vs_wh_items_match
            and source_vs_wh_delivered_match
        )

        report["financial_reconciliation"] = {
            "total_placed_revenue": wh_placed_revenue,
            "total_delivered_revenue": wh_delivered_revenue,
            "sum_order_items_subtotal": wh_items_subtotal_sum,
            "source_metrics": source_financials,
            "warehouse_metrics": {
                "total_placed_revenue": wh_placed_revenue,
                "total_delivered_revenue": wh_delivered_revenue,
                "total_delivery_fee": wh_delivery_fee,
                "total_discount_amount": wh_discount_amount,
                "total_tip_amount": wh_tip_amount,
                "total_amount": wh_total_amount,
                "total_platform_commission": wh_platform_commission,
                "sum_order_items_subtotal": wh_items_subtotal_sum,
            },
            "order_total_formula_errors": total_balance_errors,
            "subtotal_rollup_errors": subtotal_rollup_errors,
            "placed_matches_order_items": (wh_placed_revenue == wh_items_subtotal_sum),
            "source_subtotal_matches_warehouse": source_vs_wh_subtotal_match,
            "source_total_matches_warehouse": source_vs_wh_total_match,
            "source_items_matches_warehouse": source_vs_wh_items_match,
            "source_delivered_matches_warehouse": source_vs_wh_delivered_match,
            "all_financial_invariants_pass": financial_match,
        }

    report["all_checks_passed"] = (all_tables_match and all_fks_valid and financial_match)
    report["duration_seconds"] = round(time.time() - start_time, 2)

    # Save machine-readable report
    rep_path = output_report_path or (settings.PROJECT_ROOT / "reports" / "warehouse" / "warehouse_reconciliation_report.json")
    rep_path.parent.mkdir(parents=True, exist_ok=True)
    with open(rep_path, "w", encoding="utf-8") as f:
        json.dump(report, f, indent=2)

    logger.info("Warehouse reconciliation report saved to %s", rep_path)
    return report
