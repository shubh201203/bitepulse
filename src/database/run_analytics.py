"""BitePulse Analytical SQL Query Runner & Reporting CLI.

Executes production-grade analytical queries across the 6 core business domains:
1. Executive Performance & Unit Economics
2. Restaurant & Menu Performance
3. Customer Intelligence, RFM & Retention Cohorts
4. Funnel & Session Conversion
5. Delivery & Operational Performance
6. Experimentation & A/B Testing
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path
from typing import Dict, List, Tuple

from config.settings import settings
from src.database.connection import get_connection, test_connection as check_db_connection

ANALYTICAL_FILES = {
    "executive": "01_executive_kpis.sql",
    "restaurant": "02_restaurant_menu_performance.sql",
    "customer": "03_customer_intelligence_rfm.sql",
    "funnel": "04_funnel_session_conversion.sql",
    "delivery": "05_delivery_operations.sql",
    "experiment": "06_experimentation_ab_testing.sql",
}


def execute_sql_file(file_path: Path) -> List[Tuple[str, List[str], List[Tuple]]]:
    """Parse and execute multi-query SQL files against PostgreSQL."""
    conn = get_connection()
    results = []
    try:
        content = file_path.read_text(encoding="utf-8")
        # Split by semicolon, filtering out SET commands and whitespace
        raw_queries = [
            q.strip()
            for q in content.split(";")
            if q.strip() and not q.strip().upper().startswith("SET ")
        ]

        with conn.cursor() as cur:
            for idx, query in enumerate(raw_queries, 1):
                cur.execute(query)
                if cur.description:
                    col_names = [desc[0] for desc in cur.description]
                    rows = cur.fetchall()
                    results.append((f"Query {idx}", col_names, rows))
                else:
                    results.append((f"Command {idx}", [], []))
        return results
    finally:
        conn.close()


def print_table(title: str, columns: List[str], rows: List[Tuple], limit: int = 10) -> None:
    """Print an ASCII table of query results."""
    print(f"\n--- {title} ({len(rows)} total rows, showing top {min(limit, len(rows))}) ---")
    if not columns or not rows:
        print("  (No rows returned)")
        return

    display_rows = rows[:limit]
    # Calculate column widths
    col_widths = [len(c) for c in columns]
    for r in display_rows:
        for i, val in enumerate(r):
            col_widths[i] = max(col_widths[i], len(str(val) if val is not None else "NULL"))

    header = " | ".join(c.ljust(col_widths[i]) for i, c in enumerate(columns))
    sep = "-+-".join("-" * col_widths[i] for i in range(len(columns)))
    print(header)
    print(sep)
    for r in display_rows:
        row_str = " | ".join((str(val) if val is not None else "NULL").ljust(col_widths[i]) for i, val in enumerate(r))
        print(row_str)


def run_analytics(domain: str = "all") -> int:
    """Execute selected domain or all analytical suites."""
    print("=== BitePulse Product Analytics Suite ===")
    can_connect, info = check_db_connection()
    if not can_connect:
        print(f"[X] Database connection failed: {info}")
        return 1

    sql_dir = settings.SQL_DIR / "analysis"
    domains_to_run = list(ANALYTICAL_FILES.keys()) if domain == "all" else [domain]

    for dom in domains_to_run:
        fname = ANALYTICAL_FILES[dom]
        fpath = sql_dir / fname
        if not fpath.exists():
            print(f"[!] File not found: {fpath}")
            continue

        print(f"\n=======================================================")
        print(f" Executing Domain: {dom.upper()} ({fname})")
        print(f"=======================================================")
        try:
            results = execute_sql_file(fpath)
            for title, cols, rows in results:
                print_table(title, cols, rows, limit=5)
        except Exception as e:
            print(f"[X] Failed executing {fname}: {e}")
            return 1

    print("\n[OK] All requested analytical queries executed successfully.")
    return 0


def main() -> None:
    parser = argparse.ArgumentParser(description="BitePulse Analytics SQL Runner")
    parser.add_argument(
        "--domain",
        choices=["all", "executive", "restaurant", "customer", "funnel", "delivery", "experiment"],
        default="all",
        help="Analytical domain to execute",
    )
    args = parser.parse_args()
    code = run_analytics(domain=args.domain)
    sys.exit(code)


if __name__ == "__main__":
    main()
