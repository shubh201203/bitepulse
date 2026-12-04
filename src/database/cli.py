"""Command-Line Interface (CLI) for BitePulse PostgreSQL Warehouse operations."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path
from typing import Optional

# Ensure project root is in sys.path
_PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
if str(_PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(_PROJECT_ROOT))

from config.settings import settings
from src.database.connection import get_connection, test_connection
from src.database.loader import ingest_all_processed_data
from src.database.reconciler import reconcile_warehouse
from src.database.schema_manager import apply_warehouse_schema, ensure_database_exists, verify_schema_objects


def print_connection_help() -> None:
    """Print helpful, credential-safe instructions for configuring local PostgreSQL credentials."""
    print("\n" + "=" * 80)
    print(" PostgreSQL Connection Configuration Required")
    print("=" * 80)
    print(" PostgreSQL service was detected on localhost:5432, but credentials are not yet set.")
    print("\n To configure your database credentials safely:")
    print(" 1. Copy .env.example to .env in your repository root:")
    print(r"    Copy-Item .env.example .env")
    print(" 2. Open .env and set your password:")
    print("    BITEPULSE_DB_PASSWORD=your_actual_password_here")
    print(" 3. Re-run this command.")
    print("\n (Never commit .env or share database passwords in chat.)")
    print("=" * 80 + "\n")


def run_pipeline(action: str, processed_dir: Optional[Path] = None) -> int:
    """Run requested warehouse action."""
    print("=== BitePulse PostgreSQL Warehouse CLI ===")
    print(f"Target Database: {settings.DB_HOST}:{settings.DB_PORT}/{settings.DB_NAME}")
    print(f"User:            {settings.DB_USER}")

    # 1. Test Connection
    connected, info = test_connection()
    if not connected:
        print(f"\n[X] Connection Failed: {info}")
        if "fe_sendauth: no password supplied" in str(info) or "password authentication failed" in str(info):
            print_connection_help()
        return 1

    print(f"[OK] Connected to PostgreSQL: {info}")

    if action == "test-conn":
        return 0

    conn = get_connection()

    try:
        # 2. Schema DDL Execution
        if action in ("schema", "all"):
            print("\n[1/3] Applying Warehouse Schema DDL...")
            apply_warehouse_schema(conn)
            verification = verify_schema_objects(conn)
            if verification["all_valid"]:
                print(f"  -> All {len(verification['tables_found'])} tables and {len(verification['views_found'])} views verified in 'analytics' schema.")
            else:
                print(f"  -> Schema verification warning: Missing tables: {verification['missing_tables']}")
                return 1

        # 3. Data Ingestion
        if action in ("load", "all"):
            print("\n[2/3] Ingesting Processed Datasets (Topological Bulk Load)...")
            ingest_res = ingest_all_processed_data(conn, processed_dir=processed_dir)
            print(f"  -> Total Staged:   {ingest_res['total_staged']:,} records")
            print(f"  -> Total Inserted: {ingest_res['total_inserted']:,} records")
            print(f"  -> Total Unchanged:{ingest_res['total_unchanged']:,} records")
            print(f"  -> Elapsed Time:   {ingest_res['total_duration_seconds']:.2f} seconds")

        # 4. Reconciliation
        if action in ("reconcile", "all"):
            print("\n[3/3] Reconciling Warehouse against Processed Files...")
            rec_res = reconcile_warehouse(conn, processed_dir=processed_dir)
            all_pass = rec_res["all_checks_passed"]
            print(f"  -> All Tables Match:       {all_pass}")
            fin = rec_res["financial_reconciliation"]
            print(f"  -> Placed Revenue:         INR {fin['total_placed_revenue']:,.2f}")
            print(f"  -> Delivered Revenue:      INR {fin['total_delivered_revenue']:,.2f}")
            print(f"  -> Sum Items Subtotal:     INR {fin['sum_order_items_subtotal']:,.2f}")
            print(f"  -> Source Matches Wh Sub:  {fin['source_subtotal_matches_warehouse']}")
            print(f"  -> Source Matches Wh Tot:  {fin['source_total_matches_warehouse']}")
            if not all_pass:
                print("  -> Reconciliation Discrepancies Found! Review report.")
                return 1

        print("\n[OK] Warehouse operation completed successfully.")
        return 0

    finally:
        conn.close()


def main() -> None:
    parser = argparse.ArgumentParser(description="BitePulse PostgreSQL Warehouse CLI")
    parser.add_argument(
        "--action",
        choices=["test-conn", "schema", "load", "reconcile", "all"],
        default="all",
        help="Action to perform",
    )
    parser.add_argument("--processed-dir", type=str, default=None, help="Directory containing clean processed files")
    args = parser.parse_args()

    proc_dir = Path(args.processed_dir) if args.processed_dir else None
    exit_code = run_pipeline(action=args.action, processed_dir=proc_dir)
    sys.exit(exit_code)


if __name__ == "__main__":
    main()
