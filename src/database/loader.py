"""High-performance, idempotent PostgreSQL data ingestion engine for BitePulse."""

from __future__ import annotations

import io
import logging
import time
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import psycopg2
from psycopg2 import sql
from psycopg2.extensions import connection as PgConnection

from config.settings import settings
from src.database.connection import get_connection

logger = logging.getLogger("bitepulse.database")


class IngestionConflictError(Exception):
    """Raised when staged data contains duplicate primary keys or conflicting business attributes for existing primary keys."""
    pass


# Ingestion configuration mapping source CSV to target table, primary key, and column lists
TABLE_INGESTION_CONFIG = [
    {
        "table": "dim_users",
        "csv_name": "users.csv",
        "pk": "user_id",
        "columns": [
            "user_id", "signup_timestamp", "signup_date", "signup_cohort_month",
            "acquisition_channel", "city", "device_family"
        ],
    },
    {
        "table": "dim_restaurants",
        "csv_name": "restaurants.csv",
        "pk": "restaurant_id",
        "columns": [
            "restaurant_id", "restaurant_name", "city", "cuisine_type",
            "pricing_tier", "commission_rate", "average_rating", "is_active"
        ],
    },
    {
        "table": "dim_menu_items",
        "csv_name": "menu_items.csv",
        "pk": "item_id",
        "columns": [
            "item_id", "restaurant_id", "item_name", "item_category",
            "price", "is_vegetarian"
        ],
    },
    {
        "table": "fct_sessions",
        "csv_name": "sessions.csv",
        "pk": "session_id",
        "columns": [
            "session_id", "user_id", "session_start", "session_end",
            "session_date", "session_hour", "duration_seconds", "platform",
            "referrer_medium", "is_bounce"
        ],
    },
    {
        "table": "fct_orders",
        "csv_name": "orders.csv",
        "pk": "order_id",
        "columns": [
            "order_id", "session_id", "user_id", "restaurant_id",
            "order_timestamp", "delivery_timestamp", "order_date", "order_month",
            "order_hour", "order_status", "is_delivered", "is_cancelled", "is_refunded",
            "subtotal_amount", "delivery_fee", "discount_amount", "tip_amount",
            "total_amount", "platform_commission", "payment_method", "delivery_time_minutes"
        ],
    },
    {
        "table": "fct_order_items",
        "csv_name": "order_items.csv",
        "pk": "order_item_id",
        "columns": [
            "order_item_id", "order_id", "item_id", "quantity",
            "unit_price", "item_subtotal"
        ],
    },
    {
        "table": "fct_events",
        "csv_name": "events.csv",
        "pk": "event_id",
        "columns": [
            "event_id", "session_id", "user_id", "event_timestamp",
            "event_date", "event_type", "screen_name", "restaurant_id", "item_id"
        ],
    },
    {
        "table": "fct_experiment_assignments",
        "csv_name": "experiment_assignments.csv",
        "pk": "assignment_id",
        "columns": [
            "assignment_id", "user_id", "experiment_id", "experiment_name",
            "variant", "assigned_at", "assigned_date"
        ],
    },
]


def ingest_table_copy(
    conn: PgConnection,
    target_table: str,
    csv_path: Path,
    pk_col: str,
    columns: List[str],
    schema_name: str = "analytics",
) -> Dict[str, Any]:
    """Bulk-load a CSV file into PostgreSQL with strict conflict detection.
    
    Ingestion contract:
    - New primary key: inserted.
    - Existing primary key with identical attributes: unchanged (idempotent no-op).
    - Existing primary key with different attributes: explicit IngestionConflictError and full rollback.
    - Intra-batch duplicate primary keys: explicit IngestionConflictError and full rollback.
    - Source deletions: unchanged (analytical append-only warehouse preserves history).
    
    Guarantees:
    - Memory-bounded streaming via COPY into temporary staging table.
    - Atomicity: Any conflict or error triggers conn.rollback().
    """
    if not csv_path.exists():
        raise FileNotFoundError(f"Source processed file not found: {csv_path}")

    start_t = time.time()
    cols_sql = sql.SQL(", ").join([sql.Identifier(c) for c in columns])
    full_table = sql.SQL("{}.{}").format(sql.Identifier(schema_name), sql.Identifier(target_table))
    temp_table_name = f"staging_{target_table}"
    temp_table = sql.Identifier(temp_table_name)

    try:
        with conn.cursor() as cur:
            # 1. Create temporary staging table with identical structure
            cur.execute(
                sql.SQL("CREATE TEMP TABLE {} (LIKE {} INCLUDING DEFAULTS) ON COMMIT DROP;").format(
                    temp_table, full_table
                )
            )

            # 2. Fast streaming COPY from CSV into temporary staging table (bounded memory)
            col_names_str = ", ".join(f'"{c}"' for c in columns)
            copy_sql = f'COPY "{temp_table_name}" ({col_names_str}) FROM STDIN WITH (FORMAT csv, HEADER true);'
            with open(csv_path, "r", encoding="utf-8") as f:
                cur.copy_expert(copy_sql, f)

            # 3. Count staged rows
            cur.execute(sql.SQL("SELECT count(*) FROM {};").format(temp_table))
            staged_count = cur.fetchone()[0]

            # 4. Intra-batch duplicate primary key check
            cur.execute(
                sql.SQL(
                    "SELECT count(*) FROM (SELECT {} FROM {} GROUP BY {} HAVING count(*) > 1) dupes;"
                ).format(sql.Identifier(pk_col), temp_table, sql.Identifier(pk_col))
            )
            intra_dupes = cur.fetchone()[0]
            if intra_dupes > 0:
                raise IngestionConflictError(
                    f"Duplicate primary key '{pk_col}' found within incoming batch for '{target_table}' "
                    f"({intra_dupes} keys duplicated). Ingestion rolled back."
                )

            # 5. Detect conflicting records (existing PK with different business attributes)
            non_pk_cols = [c for c in columns if c != pk_col]
            if non_pk_cols:
                distinct_conditions = sql.SQL(" OR ").join([
                    sql.SQL("s.{} IS DISTINCT FROM t.{}").format(sql.Identifier(c), sql.Identifier(c))
                    for c in non_pk_cols
                ])
                conflict_query = sql.SQL(
                    """
                    SELECT count(*), array_agg(sub.pk_val) FILTER (WHERE sub.row_num <= 5)
                    FROM (
                        SELECT s.{} AS pk_val, row_number() OVER () AS row_num
                        FROM {} s
                        JOIN {} t ON s.{} = t.{}
                        WHERE {}
                    ) sub;
                    """
                ).format(
                    sql.Identifier(pk_col),
                    temp_table,
                    full_table,
                    sql.Identifier(pk_col),
                    sql.Identifier(pk_col),
                    distinct_conditions,
                )
                cur.execute(conflict_query)
                conflict_row = cur.fetchone()
                conflict_count = conflict_row[0] if conflict_row else 0
                sample_pks = conflict_row[1] if conflict_row and len(conflict_row) > 1 else None

                if conflict_count > 0:
                    sample_str = ", ".join(str(k) for k in (sample_pks or []))
                    raise IngestionConflictError(
                        f"Ingestion conflict detected for table '{target_table}': {conflict_count} incoming records "
                        f"match existing primary keys but contain conflicting attributes (sample keys: [{sample_str}]). "
                        f"Load rolled back to prevent silent corruption."
                    )

            # 6. Count identical existing records (unchanged)
            cur.execute(
                sql.SQL(
                    "SELECT count(*) FROM {} s JOIN {} t ON s.{} = t.{};"
                ).format(temp_table, full_table, sql.Identifier(pk_col), sql.Identifier(pk_col))
            )
            unchanged_count = cur.fetchone()[0]

            # 7. Insert new records (guaranteed no conflicts among matching PKs)
            insert_query = sql.SQL(
                """
                INSERT INTO {} ({})
                SELECT {} FROM {}
                ON CONFLICT ({}) DO NOTHING;
                """
            ).format(
                full_table,
                cols_sql,
                cols_sql,
                temp_table,
                sql.Identifier(pk_col),
            )
            cur.execute(insert_query)
            inserted_count = cur.rowcount

        conn.commit()
    except Exception as exc:
        conn.rollback()
        logger.error("Ingestion failed and rolled back for %s: %s", target_table, exc)
        raise

    elapsed = time.time() - start_t

    logger.info(
        "Ingested %s: %d staged, %d inserted, %d unchanged, 0 updated, 0 conflicts (%.2fs)",
        target_table, staged_count, inserted_count, unchanged_count, elapsed
    )

    return {
        "table": target_table,
        "staged": staged_count,
        "inserted": inserted_count,
        "unchanged": unchanged_count,
        "updated": 0,
        "conflicts": 0,
        "duration_seconds": round(elapsed, 2),
    }


def ingest_all_processed_data(
    conn: PgConnection,
    processed_dir: Optional[Path] = None,
    schema_name: str = "analytics",
) -> Dict[str, Any]:
    """Execute complete topological bulk load across all eight processed datasets."""
    data_dir = Path(processed_dir or settings.DATA_PROCESSED_DIR)
    overall_start = time.time()
    results: Dict[str, Any] = {
        "data_dir": str(data_dir),
        "tables": {},
        "total_staged": 0,
        "total_inserted": 0,
        "total_unchanged": 0,
        "total_updated": 0,
        "total_conflicts": 0,
        "total_duration_seconds": 0.0,
    }

    # Ensure schema search path
    with conn.cursor() as cur:
        cur.execute(sql.SQL("SET search_path TO {}, public;").format(sql.Identifier(schema_name)))
    conn.commit()

    for config in TABLE_INGESTION_CONFIG:
        tbl = config["table"]
        csv_file = data_dir / config["csv_name"]
        pk = config["pk"]
        cols = config["columns"]

        res = ingest_table_copy(
            conn=conn,
            target_table=tbl,
            csv_path=csv_file,
            pk_col=pk,
            columns=cols,
            schema_name=schema_name,
        )
        results["tables"][tbl] = res
        results["total_staged"] += res["staged"]
        results["total_inserted"] += res["inserted"]
        results["total_unchanged"] += res["unchanged"]
        results["total_updated"] += res["updated"]
        results["total_conflicts"] += res["conflicts"]

    results["total_duration_seconds"] = round(time.time() - overall_start, 2)
    return results
