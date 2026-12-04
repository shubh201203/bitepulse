"""Automated tests for BitePulse PostgreSQL Warehouse Schema, Ingestion, and Reconciliation."""

from __future__ import annotations

import re
from pathlib import Path
import pytest

from config.settings import settings
from src.database.connection import get_connection, get_connection_params, test_connection as check_db_connection
from src.database.loader import TABLE_INGESTION_CONFIG
from src.database.reconciler import count_source_csv_rows
from src.database.schema_manager import REQUIRED_TABLES, REQUIRED_VIEWS


def test_ddl_file_exists_and_contains_all_entities():
    """Verify that the DDL file exists and defines all 8 analytical tables, constraints, and views."""
    ddl_path = settings.SQL_SCHEMA_DIR / "01_create_warehouse_schema.sql"
    assert ddl_path.exists(), f"DDL file missing at {ddl_path}"

    content = ddl_path.read_text(encoding="utf-8")

    # Verify all 8 tables are defined
    for tbl in REQUIRED_TABLES:
        assert f"CREATE TABLE IF NOT EXISTS {tbl}" in content, f"Table {tbl} not found in DDL"

    # Verify all 8 analytical views are defined
    for view in REQUIRED_VIEWS:
        assert f"CREATE OR REPLACE VIEW {view}" in content, f"View {view} not found in DDL"

    # Verify explicit financial constraints
    assert "chk_orders_total_math" in content
    assert "chk_order_items_math" in content
    assert "NUMERIC(10,2)" in content
    assert "TIMESTAMP WITHOUT TIME ZONE" in content


def test_topological_ingestion_order():
    """Verify that parent tables are loaded before child tables to preserve FK constraints."""
    table_order = [cfg["table"] for cfg in TABLE_INGESTION_CONFIG]

    # dim_users and dim_restaurants must precede dependent tables
    users_idx = table_order.index("dim_users")
    restaurants_idx = table_order.index("dim_restaurants")
    menu_items_idx = table_order.index("dim_menu_items")
    sessions_idx = table_order.index("fct_sessions")
    orders_idx = table_order.index("fct_orders")
    order_items_idx = table_order.index("fct_order_items")
    events_idx = table_order.index("fct_events")
    exp_idx = table_order.index("fct_experiment_assignments")

    assert restaurants_idx < menu_items_idx, "dim_restaurants must precede dim_menu_items"
    assert users_idx < sessions_idx, "dim_users must precede fct_sessions"
    assert sessions_idx < orders_idx, "fct_sessions must precede fct_orders"
    assert restaurants_idx < orders_idx, "dim_restaurants must precede fct_orders"
    assert orders_idx < order_items_idx, "fct_orders must precede fct_order_items"
    assert menu_items_idx < order_items_idx, "dim_menu_items must precede fct_order_items"
    assert sessions_idx < events_idx, "fct_sessions must precede fct_events"
    assert users_idx < exp_idx, "dim_users must precede fct_experiment_assignments"


def test_source_csv_row_counter(tmp_path: Path):
    """Verify count_source_csv_rows accurately counts records excluding header."""
    csv_file = tmp_path / "test.csv"
    csv_file.write_text("id,name\n1,Alice\n2,Bob\n3,Charlie\n", encoding="utf-8")
    assert count_source_csv_rows(csv_file) == 3

    # Empty file
    empty_file = tmp_path / "empty.csv"
    empty_file.write_text("", encoding="utf-8")
    assert count_source_csv_rows(empty_file) == 0

    # Non-existent file
    assert count_source_csv_rows(tmp_path / "missing.csv") == 0


def test_connection_error_sanitization():
    """Verify that connection failure messages never leak passwords."""
    from unittest.mock import patch

    secret_pwd = "SuperSecretPassword123!"
    with patch.object(settings, "_DB_PASSWORD", secret_pwd):
        with patch.object(settings, "DB_HOST", "invalid_nonexistent_host"):
            with pytest.raises(ConnectionError) as exc_info:
                get_connection()

            err_str = str(exc_info.value)
            assert secret_pwd not in err_str, "Raw password was leaked in connection error message!"
            assert "***" in err_str or "invalid_nonexistent_host" in err_str


def test_compute_source_financials():
    """Verify compute_source_financials calculates exact mathematical totals from processed datasets."""
    from src.database.reconciler import compute_source_financials

    source_fin = compute_source_financials(settings.DATA_PROCESSED_DIR)

    assert source_fin["source_placed_subtotal"] == 33527479.0
    assert source_fin["source_order_items_subtotal_sum"] == 33527479.0
    assert source_fin["source_total_amount_sum"] == 33792554.85
    assert source_fin["source_delivered_subtotal"] == 30522897.0
    assert source_fin["source_delivery_fee_sum"] == 1303472.0
    assert source_fin["source_discount_amount_sum"] == 1455336.15
    assert source_fin["source_tip_amount_sum"] == 416940.0
    assert source_fin["source_platform_commission_sum"] == 6077750.46


def test_ingestion_conflict_detection_and_rollback():
    """Verify that IngestionConflictError is raised and transaction is rolled back when conflicting attributes exist."""
    from unittest.mock import MagicMock, patch
    from src.database.loader import IngestionConflictError, ingest_table_copy

    mock_conn = MagicMock()
    mock_cur = MagicMock()
    mock_conn.cursor.return_value.__enter__.return_value = mock_cur

    # Mock responses:
    # 1. staged count = 10
    # 2. intra_dupes count = 0
    # 3. conflict check returns (2, ['USR-000001', 'USR-000002']) -> 2 conflicts!
    mock_cur.fetchone.side_effect = [
        [10],  # staged count
        [0],   # intra_dupes
        (2, ['USR-000001', 'USR-000002']),  # conflict count and sample pks
    ]

    csv_path = settings.DATA_PROCESSED_DIR / "users.csv"
    with pytest.raises(IngestionConflictError) as exc_info:
        ingest_table_copy(
            conn=mock_conn,
            target_table="dim_users",
            csv_path=csv_path,
            pk_col="user_id",
            columns=["user_id", "city"],
        )

    assert "Ingestion conflict detected" in str(exc_info.value)
    assert "USR-000001" in str(exc_info.value)
    # Critical: verify transaction rollback was executed
    mock_conn.rollback.assert_called_once()
    mock_conn.commit.assert_not_called()


def test_ingestion_intra_batch_duplicate_pk_triggers_rollback():
    """Verify that intra-batch duplicate primary keys fail immediately and trigger rollback."""
    from unittest.mock import MagicMock
    from src.database.loader import IngestionConflictError, ingest_table_copy

    mock_conn = MagicMock()
    mock_cur = MagicMock()
    mock_conn.cursor.return_value.__enter__.return_value = mock_cur

    # Mock responses:
    # 1. staged count = 10
    # 2. intra_dupes count = 1 (duplicate PK within CSV batch)
    mock_cur.fetchone.side_effect = [
        [10],  # staged count
        [1],   # intra_dupes
    ]

    csv_path = settings.DATA_PROCESSED_DIR / "users.csv"
    with pytest.raises(IngestionConflictError) as exc_info:
        ingest_table_copy(
            conn=mock_conn,
            target_table="dim_users",
            csv_path=csv_path,
            pk_col="user_id",
            columns=["user_id", "city"],
        )

    assert "Duplicate primary key" in str(exc_info.value)
    mock_conn.rollback.assert_called_once()
    mock_conn.commit.assert_not_called()


def test_ingestion_idempotent_pass():
    """Verify that identical records pass conflict checks, commit cleanly, and return accurate stats."""
    from unittest.mock import MagicMock
    from src.database.loader import ingest_table_copy

    mock_conn = MagicMock()
    mock_cur = MagicMock()
    mock_conn.cursor.return_value.__enter__.return_value = mock_cur

    # Mock responses:
    # 1. staged count = 10
    # 2. intra_dupes count = 0
    # 3. conflict check returns (0, None) -> zero conflicts
    # 4. unchanged count = 10 (all already exist identically)
    mock_cur.fetchone.side_effect = [
        [10],         # staged count
        [0],          # intra_dupes
        (0, None),    # conflict count
        [10],         # unchanged count
    ]
    mock_cur.rowcount = 0  # 0 new rows inserted

    csv_path = settings.DATA_PROCESSED_DIR / "users.csv"
    res = ingest_table_copy(
        conn=mock_conn,
        target_table="dim_users",
        csv_path=csv_path,
        pk_col="user_id",
        columns=["user_id", "city"],
    )

    assert res["staged"] == 10
    assert res["inserted"] == 0
    assert res["unchanged"] == 10
    assert res["conflicts"] == 0
    mock_conn.commit.assert_called_once()
    mock_conn.rollback.assert_not_called()


def test_live_postgresql_integration(tmp_path: Path):
    """Live PostgreSQL integration test.
    
    Exercises actual generated conflict and staging SQL against a live PostgreSQL server
    in an isolated disposable schema:
    1. Initial insert of new rows.
    2. Identical re-run (idempotency, 0 inserts, 0 conflicts).
    3. Partial new rows + identical rows.
    4. Conflicting row (modified content) raising IngestionConflictError and verifying rollback.
    """
    can_connect, info = check_db_connection()
    if not can_connect:
        pytest.skip(
            f"Live PostgreSQL server is not authenticated (Details: {info}). "
            "Skipping live database integration test as instructed."
        )

    from src.database.loader import IngestionConflictError, ingest_table_copy

    conn = get_connection()
    test_schema = f"test_bitepulse_{int(settings.RANDOM_SEED)}"

    try:
        with conn.cursor() as cur:
            cur.execute(f"CREATE SCHEMA IF NOT EXISTS {test_schema};")
            cur.execute(
                f"""
                CREATE TABLE IF NOT EXISTS {test_schema}.test_catalog (
                    item_id VARCHAR(10) PRIMARY KEY,
                    item_name VARCHAR(50) NOT NULL,
                    price NUMERIC(8,2) NOT NULL
                );
                """
            )
        conn.commit()

        # Step 1: Initial load (2 new rows)
        csv1 = tmp_path / "batch1.csv"
        csv1.write_text("item_id,item_name,price\nITM-01,Biryani,250.00\nITM-02,Paneer,180.00\n", encoding="utf-8")
        cols = ["item_id", "item_name", "price"]

        res1 = ingest_table_copy(
            conn=conn,
            target_table="test_catalog",
            csv_path=csv1,
            pk_col="item_id",
            columns=cols,
            schema_name=test_schema,
        )
        assert res1["staged"] == 2
        assert res1["inserted"] == 2
        assert res1["unchanged"] == 0
        assert res1["conflicts"] == 0

        # Step 2: Identical re-run (0 new rows, 2 unchanged, 0 conflicts)
        res2 = ingest_table_copy(
            conn=conn,
            target_table="test_catalog",
            csv_path=csv1,
            pk_col="item_id",
            columns=cols,
            schema_name=test_schema,
        )
        assert res2["staged"] == 2
        assert res2["inserted"] == 0
        assert res2["unchanged"] == 2
        assert res2["conflicts"] == 0

        # Step 3: Partial new row + identical row
        csv3 = tmp_path / "batch3.csv"
        csv3.write_text("item_id,item_name,price\nITM-01,Biryani,250.00\nITM-03,Lassi,60.00\n", encoding="utf-8")
        res3 = ingest_table_copy(
            conn=conn,
            target_table="test_catalog",
            csv_path=csv3,
            pk_col="item_id",
            columns=cols,
            schema_name=test_schema,
        )
        assert res3["staged"] == 2
        assert res3["inserted"] == 1
        assert res3["unchanged"] == 1
        assert res3["conflicts"] == 0

        # Step 4: Conflicting row (different price for existing ITM-01) -> must raise IngestionConflictError
        csv4 = tmp_path / "batch4_conflict.csv"
        csv4.write_text("item_id,item_name,price\nITM-01,Biryani,999.00\n", encoding="utf-8")

        with pytest.raises(IngestionConflictError) as exc_info:
            ingest_table_copy(
                conn=conn,
                target_table="test_catalog",
                csv_path=csv4,
                pk_col="item_id",
                columns=cols,
                schema_name=test_schema,
            )
        assert "Ingestion conflict detected" in str(exc_info.value)
        assert "ITM-01" in str(exc_info.value)

        # Step 5: Verify rollback: ITM-01 price must still be 250.00
        with conn.cursor() as cur:
            cur.execute(f"SELECT price FROM {test_schema}.test_catalog WHERE item_id = 'ITM-01';")
            val = cur.fetchone()[0]
            assert float(val) == 250.00, f"Expected 250.00 after rollback, got {val}"

    finally:
        with conn.cursor() as cur:
            cur.execute(f"DROP SCHEMA IF EXISTS {test_schema} CASCADE;")
        conn.commit()
        conn.close()
