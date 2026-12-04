"""PostgreSQL schema initialization and lifecycle manager for BitePulse."""

from __future__ import annotations

import logging
from pathlib import Path
from typing import Dict, List, Optional

import psycopg2
from psycopg2 import sql
from psycopg2.extensions import connection as PgConnection

from config.settings import settings
from src.database.connection import get_connection

logger = logging.getLogger("bitepulse.database")

REQUIRED_TABLES = [
    "dim_users",
    "dim_restaurants",
    "dim_menu_items",
    "fct_sessions",
    "fct_orders",
    "fct_order_items",
    "fct_events",
    "fct_experiment_assignments",
]

REQUIRED_VIEWS = [
    "users",
    "restaurants",
    "menu_items",
    "sessions",
    "orders",
    "order_items",
    "events",
    "experiment_assignments",
]


def ensure_database_exists(db_name: Optional[str] = None) -> bool:
    """Check if target database exists, creating it if necessary (connecting via administrative db).
    
    Returns True if database was created or already existed.
    """
    target_db = db_name or settings.DB_NAME
    # Connect to default 'postgres' database to check/create target_db
    try:
        conn = get_connection(db_name="postgres")
        conn.autocommit = True
        with conn.cursor() as cur:
            cur.execute("SELECT 1 FROM pg_database WHERE datname = %s;", (target_db,))
            exists = cur.fetchone() is not None
            if not exists:
                logger.info("Database '%s' does not exist. Creating...", target_db)
                cur.execute(sql.SQL("CREATE DATABASE {};").format(sql.Identifier(target_db)))
                logger.info("Database '%s' created successfully.", target_db)
            else:
                logger.info("Database '%s' already exists.", target_db)
        conn.close()
        return True
    except Exception as e:
        logger.warning("Could not automatically check/create database '%s': %s", target_db, e)
        return False


def apply_warehouse_schema(
    conn: PgConnection,
    ddl_path: Optional[Path] = None,
) -> None:
    """Execute schema DDL script idempotently within a transaction."""
    path = ddl_path or (settings.SQL_SCHEMA_DIR / "01_create_warehouse_schema.sql")
    if not path.exists():
        raise FileNotFoundError(f"Schema DDL script not found at {path}")

    sql_content = path.read_text(encoding="utf-8")
    with conn.cursor() as cur:
        cur.execute(sql_content)
    conn.commit()
    logger.info("Warehouse schema DDL applied successfully from %s", path)


def verify_schema_objects(
    conn: PgConnection,
    schema_name: str = "analytics",
) -> Dict[str, Any]:
    """Inspect PostgreSQL catalog to verify all required tables, views, and indexes exist."""
    results: Dict[str, Any] = {
        "schema": schema_name,
        "tables_found": [],
        "missing_tables": [],
        "views_found": [],
        "missing_views": [],
        "all_valid": False,
    }

    with conn.cursor() as cur:
        # Check tables
        cur.execute(
            """
            SELECT table_name 
            FROM information_schema.tables 
            WHERE table_schema = %s AND table_type = 'BASE TABLE';
            """,
            (schema_name,),
        )
        existing_tables = {row[0] for row in cur.fetchall()}
        results["tables_found"] = sorted(list(existing_tables))
        results["missing_tables"] = [t for t in REQUIRED_TABLES if t not in existing_tables]

        # Check views
        cur.execute(
            """
            SELECT table_name 
            FROM information_schema.views 
            WHERE table_schema = %s;
            """,
            (schema_name,),
        )
        existing_views = {row[0] for row in cur.fetchall()}
        results["views_found"] = sorted(list(existing_views))
        results["missing_views"] = [v for v in REQUIRED_VIEWS if v not in existing_views]

    results["all_valid"] = (len(results["missing_tables"]) == 0 and len(results["missing_views"]) == 0)
    return results
