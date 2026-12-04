"""Automated test suite for BitePulse ETL pipeline, data transformations, and quarantine engine."""

from __future__ import annotations

import csv
import json
import shutil
from datetime import datetime
from pathlib import Path
from typing import Tuple
import pytest
import pandas as pd

from src.data_generation.generator import DataGenerator
from src.etl.pipeline import ETLPipeline, _compute_file_hash


@pytest.fixture(scope="module")
def small_raw_data(tmp_path_factory) -> Path:
    """Generate a small deterministic raw dataset for ETL testing."""
    raw_dir = tmp_path_factory.mktemp("raw_fixture")
    gen = DataGenerator(
        output_dir=raw_dir,
        seed=42,
        num_users=50,
        num_restaurants=8,
        num_menu_items=60,
        num_sessions=300,
        num_events=2000,
        num_orders=80,
        num_assignments=30,
    )
    gen.run()
    return raw_dir


@pytest.fixture(scope="module")
def executed_etl(small_raw_data: Path, tmp_path_factory) -> Tuple[Path, Path, dict]:
    """Execute the ETL pipeline once on the small raw fixture."""
    processed_dir = tmp_path_factory.mktemp("processed_fixture")
    pipeline = ETLPipeline(
        raw_dir=small_raw_data,
        processed_dir=processed_dir,
        chunk_size=500,
        write_csv=True,
        write_parquet=True,
    )
    summary = pipeline.run()
    return small_raw_data, processed_dir, summary


def test_etl_small_fixture_end_to_end(executed_etl):
    """Verify that all 8 Parquet files, CSV files, and summary report are created."""
    _, processed_dir, summary = executed_etl

    expected_tables = [
        "users", "restaurants", "menu_items", "sessions",
        "orders", "order_items", "events", "experiment_assignments"
    ]
    for table in expected_tables:
        parquet_file = processed_dir / f"{table}.parquet"
        csv_file = processed_dir / f"{table}.csv"
        assert parquet_file.exists(), f"Missing Parquet output for {table}"
        assert csv_file.exists(), f"Missing CSV output for {table}"
        assert parquet_file.stat().st_size > 0
        assert csv_file.stat().st_size > 0

    summary_file = processed_dir / "etl_run_summary.json"
    assert summary_file.exists(), "Missing etl_run_summary.json"
    assert summary["raw_files_immutable"] is True
    assert summary["financial_reconciliation"]["subtotal_matches_order_items"] is True
    assert summary["row_reconciliation"]["all_tables_reconciled"] is True


def test_identifier_preservation(executed_etl):
    """Verify that identifiers are preserved as string codes, not converted to numbers."""
    _, processed_dir, _ = executed_etl

    df_users = pd.read_parquet(processed_dir / "users.parquet")
    assert df_users["user_id"].dtype == "object"
    assert df_users["user_id"].str.startswith("USR-").all()

    df_orders = pd.read_parquet(processed_dir / "orders.parquet")
    assert df_orders["order_id"].dtype == "object"
    assert df_orders["order_id"].str.startswith("ORD-").all()
    assert df_orders["session_id"].str.startswith("SES-").all()
    assert df_orders["restaurant_id"].str.startswith("RST-").all()


def test_date_time_parsing_and_derived_fields(executed_etl):
    """Verify derived analytical fields: cohort month, date fields, order hour, and platform commission."""
    _, processed_dir, _ = executed_etl

    df_users = pd.read_parquet(processed_dir / "users.parquet")
    assert "signup_cohort_month" in df_users.columns
    assert "signup_date" in df_users.columns
    assert df_users["signup_cohort_month"].str.match(r"^2025-(0[1-9]|1[0-2])$").all()

    df_orders = pd.read_parquet(processed_dir / "orders.parquet")
    assert "order_date" in df_orders.columns
    assert "order_month" in df_orders.columns
    assert "order_hour" in df_orders.columns
    assert "platform_commission" in df_orders.columns
    assert (df_orders["order_hour"] >= 0).all() and (df_orders["order_hour"] <= 23).all()

    delivered = df_orders[df_orders["is_delivered"]]
    assert (delivered["platform_commission"] > 0).all()


def test_financial_reconciliation_before_and_after(executed_etl):
    """Verify exact financial equality: total = subtotal + fee - discount + tip across all processed orders."""
    _, processed_dir, summary = executed_etl

    df_orders = pd.read_parquet(processed_dir / "orders.parquet")
    df_items = pd.read_parquet(processed_dir / "order_items.parquet")

    # Invariant 1: total = subtotal + fee - discount + tip
    calc_total = (
        df_orders["subtotal_amount"] + df_orders["delivery_fee"] -
        df_orders["discount_amount"] + df_orders["tip_amount"]
    ).round(2)
    assert (df_orders["total_amount"].round(2) == calc_total).all()

    # Invariant 2: order items rollup
    items_subtotal_sum = df_items["item_subtotal"].round(2).sum()
    orders_subtotal_sum = df_orders["subtotal_amount"].round(2).sum()
    assert round(items_subtotal_sum, 2) == round(orders_subtotal_sum, 2)


def test_quarantine_behavior_invalid_records(tmp_path):
    """Verify that corrupt or invalid records are safely quarantined with explicit reasons."""
    dirty_raw = tmp_path / "dirty_raw"
    dirty_raw.mkdir()
    proc_dir = tmp_path / "dirty_proc"

    # Minimal clean reference files with all required headers
    (dirty_raw / "restaurants.csv").write_text(
        "restaurant_id,restaurant_name,city,cuisine_type,pricing_tier,commission_rate,average_rating,is_active\n"
        "RST-00001,Test Kitchen,Bengaluru,Biryani,$,0.180,4.20,True\n",
        encoding="utf-8"
    )
    (dirty_raw / "menu_items.csv").write_text(
        "item_id,restaurant_id,item_name,item_category,price,is_vegetarian\n"
        "ITM-000001,RST-00001,Biryani,Mains,250.00,False\n"
        "ITM-000002,RST-99999,Orphan Item,Mains,150.00,False\n",
        encoding="utf-8"
    )
    (dirty_raw / "users.csv").write_text(
        "user_id,signup_timestamp,acquisition_channel,city,device_family\n"
        "USR-000001,2025-05-10 10:00:00,Organic,Bengaluru,Android\n"
        "USR-000001,2025-05-10 11:00:00,Organic,Bengaluru,Android\n",
        encoding="utf-8"
    )
    (dirty_raw / "sessions.csv").write_text(
        "session_id,user_id,session_start,session_end,duration_seconds,platform,referrer_medium,is_bounce\n"
        "SES-000001,USR-000001,2025-05-10 12:00:00,2025-05-10 12:15:00,900,Android,Direct,False\n"
        "SES-000002,USR-000001,2025-05-10 14:00:00,2025-05-10 13:00:00,900,Android,Direct,False\n",
        encoding="utf-8"
    )
    (dirty_raw / "orders.csv").write_text(
        "order_id,session_id,user_id,restaurant_id,order_timestamp,delivery_timestamp,order_status,subtotal_amount,delivery_fee,discount_amount,tip_amount,total_amount,payment_method,delivery_time_minutes\n"
        "ORD-000001,SES-000001,USR-000001,RST-00001,2025-05-10 12:10:00,2025-05-10 12:40:00,delivered,250.00,29.00,0.00,20.00,999.00,UPI,30\n",
        encoding="utf-8"
    )
    (dirty_raw / "order_items.csv").write_text(
        "order_item_id,order_id,item_id,quantity,unit_price,item_subtotal\n"
        "ORI-0000001,ORD-000001,ITM-000001,1,250.00,250.00\n",
        encoding="utf-8"
    )
    (dirty_raw / "events.csv").write_text(
        "event_id,session_id,user_id,event_timestamp,event_type,screen_name,restaurant_id,item_id\n"
        "EVT-00000001,SES-000001,USR-000001,2025-05-10 12:00:00,app_open,Home,,\n",
        encoding="utf-8"
    )
    (dirty_raw / "experiment_assignments.csv").write_text(
        "assignment_id,user_id,experiment_id,experiment_name,variant,assigned_at\n"
        "EXP-000001,USR-000001,EXP_A,Test A,control,2025-05-10 10:30:00\n",
        encoding="utf-8"
    )

    pipeline = ETLPipeline(raw_dir=dirty_raw, processed_dir=proc_dir)
    summary = pipeline.run()

    q_counts = summary["quarantined_row_counts"]
    assert q_counts.get("users", 0) >= 1, "Duplicate user was not quarantined"
    assert q_counts.get("menu_items", 0) >= 1, "Orphaned menu item was not quarantined"
    assert q_counts.get("sessions", 0) >= 1, "Inverted session was not quarantined"
    assert q_counts.get("orders", 0) >= 1, "Financial imbalance order was not quarantined"

    assert (proc_dir / "quarantine" / "users_quarantine.csv").exists()
    assert (proc_dir / "quarantine" / "menu_items_quarantine.csv").exists()
    assert (proc_dir / "quarantine" / "orders_quarantine.csv").exists()


def test_missing_required_column_header_fails_run(tmp_path):
    """Verify that a raw file missing an entire required column fails the run immediately."""
    broken_raw = tmp_path / "broken_raw"
    broken_raw.mkdir()
    proc_dir = tmp_path / "broken_proc"

    # Copy files from a minimal setup, but omit 'subtotal_amount' from orders.csv
    files = {
        "restaurants.csv": "restaurant_id,restaurant_name,city,cuisine_type,pricing_tier,commission_rate,average_rating,is_active\nRST-00001,Test Kitchen,Bengaluru,Biryani,$,0.180,4.20,True\n",
        "menu_items.csv": "item_id,restaurant_id,item_name,item_category,price,is_vegetarian\nITM-000001,RST-00001,Biryani,Mains,250.00,False\n",
        "users.csv": "user_id,signup_timestamp,acquisition_channel,city,device_family\nUSR-000001,2025-05-10 10:00:00,Organic,Bengaluru,Android\n",
        "sessions.csv": "session_id,user_id,session_start,session_end,duration_seconds,platform,referrer_medium,is_bounce\nSES-000001,USR-000001,2025-05-10 12:00:00,2025-05-10 12:15:00,900,Android,Direct,False\n",
        "orders.csv": "order_id,session_id,user_id,restaurant_id,order_timestamp,delivery_timestamp,order_status,delivery_fee,discount_amount,tip_amount,total_amount,payment_method,delivery_time_minutes\nORD-000001,SES-000001,USR-000001,RST-00001,2025-05-10 12:10:00,2025-05-10 12:40:00,delivered,29.00,0.00,20.00,299.00,UPI,30\n",  # Missing subtotal_amount
        "order_items.csv": "order_item_id,order_id,item_id,quantity,unit_price,item_subtotal\nORI-0000001,ORD-000001,ITM-000001,1,250.00,250.00\n",
        "events.csv": "event_id,session_id,user_id,event_timestamp,event_type,screen_name,restaurant_id,item_id\nEVT-00000001,SES-000001,USR-000001,2025-05-10 12:00:00,app_open,Home,,\n",
        "experiment_assignments.csv": "assignment_id,user_id,experiment_id,experiment_name,variant,assigned_at\nEXP-000001,USR-000001,EXP_A,Test A,control,2025-05-10 10:30:00\n",
    }
    for name, content in files.items():
        (broken_raw / name).write_text(content, encoding="utf-8")

    pipeline = ETLPipeline(raw_dir=broken_raw, processed_dir=proc_dir)
    with pytest.raises(ValueError, match="Schema contract violation in 'orders.csv'"):
        pipeline.run()


def test_atomic_failure_safety_no_stale_files(tmp_path):
    """Verify that a failed pipeline leaves zero stale or partially written files in processed_dir."""
    raw_dir = tmp_path / "raw_err"
    raw_dir.mkdir()
    proc_dir = tmp_path / "proc_err"
    proc_dir.mkdir()

    # Pre-populate a marker file in processed_dir to test it remains uncorrupted
    marker_file = proc_dir / "existing_valid_file.txt"
    marker_file.write_text("DO_NOT_CORRUPT", encoding="utf-8")

    # Missing file triggers FileNotFoundError
    pipeline = ETLPipeline(raw_dir=raw_dir, processed_dir=proc_dir)
    with pytest.raises(FileNotFoundError):
        pipeline.run()

    # Staging directory must be cleaned up and no partial outputs promoted
    assert not (proc_dir.parent / f".{proc_dir.name}_staging").exists(), "Staging directory was not cleaned up on failure"
    assert not (proc_dir / ".staging").exists(), "Staging directory was not cleaned up on failure"
    assert not (proc_dir / "users.parquet").exists(), "Partial output was leaked into processed directory"
    assert marker_file.read_text(encoding="utf-8") == "DO_NOT_CORRUPT"


def test_atomic_publish_failure_preserves_prior_outputs(tmp_path, small_raw_data: Path):
    """Verify that an injected failure during publication rolls back and preserves the prior valid output."""
    proc_dir = tmp_path / "proc_publish_test"

    # Step 1: Execute initial successful pipeline run
    pipeline1 = ETLPipeline(raw_dir=small_raw_data, processed_dir=proc_dir)
    summary1 = pipeline1.run()
    assert (proc_dir / "users.parquet").exists()
    assert (proc_dir / "etl_run_summary.json").exists()

    # Pre-populate a marker file and record summary contents in processed_dir
    marker_file = proc_dir / "sentinel_marker.txt"
    marker_file.write_text("PRIOR_VALID_OUTPUT_UNTOUCHED", encoding="utf-8")
    prior_summary_text = (proc_dir / "etl_run_summary.json").read_text(encoding="utf-8")
    prior_users_size = (proc_dir / "users.parquet").stat().st_size

    # Step 2: Second run injecting a crash during the publication step
    pipeline2 = ETLPipeline(raw_dir=small_raw_data, processed_dir=proc_dir)

    def injected_publish_crash():
        raise RuntimeError("SIMULATED_DISK_FAILURE_DURING_PUBLICATION")

    with pytest.raises(RuntimeError, match="SIMULATED_DISK_FAILURE_DURING_PUBLICATION"):
        pipeline2.run(_publish_hook=injected_publish_crash)

    # Step 3: Verify prior valid state was preserved via rollback
    assert proc_dir.exists(), "Processed directory was lost during failed publication"
    assert marker_file.exists(), "Prior valid file marker was destroyed"
    assert marker_file.read_text(encoding="utf-8") == "PRIOR_VALID_OUTPUT_UNTOUCHED"
    assert (proc_dir / "etl_run_summary.json").read_text(encoding="utf-8") == prior_summary_text, (
        "Summary file was overwritten by incomplete run"
    )
    assert (proc_dir / "users.parquet").stat().st_size == prior_users_size

    # Verify temporary staging and backup directories were cleaned up
    staging_dir = proc_dir.parent / f".{proc_dir.name}_staging"
    backup_dir = proc_dir.parent / f".{proc_dir.name}_backup"
    assert not staging_dir.exists(), "Staging directory was not cleaned up after rollback"
    assert not backup_dir.exists(), "Backup directory was not cleaned up after rollback"

    # Step 4: Verify subsequent clean run publishes successfully
    summary3 = pipeline2.run()
    assert summary3["financial_reconciliation"]["subtotal_matches_order_items"] is True
    assert (proc_dir / "users.parquet").exists()


def test_input_processed_quarantine_reconciliation(executed_etl):
    """Verify that for 100% of tables: input_count == processed_count + quarantined_count."""
    _, _, summary = executed_etl

    rec_table = summary["row_reconciliation"]["table_breakdown"]
    for table_name, counts in rec_table.items():
        assert counts["reconciled"] is True, (
            f"Table {table_name} failed row reconciliation: "
            f"Input ({counts['input']}) != Processed ({counts['processed']}) + Quarantined ({counts['quarantined']})"
        )


def test_parent_child_referential_integrity_cascade_quarantine(tmp_path):
    """Verify that when a parent user is quarantined, downstream child sessions/orders are also quarantined."""
    raw_dir = tmp_path / "cascade_raw"
    raw_dir.mkdir()
    proc_dir = tmp_path / "cascade_proc"

    files = {
        "restaurants.csv": "restaurant_id,restaurant_name,city,cuisine_type,pricing_tier,commission_rate,average_rating,is_active\nRST-00001,Test Kitchen,Bengaluru,Biryani,$,0.180,4.20,True\n",
        "menu_items.csv": "item_id,restaurant_id,item_name,item_category,price,is_vegetarian\nITM-000001,RST-00001,Biryani,Mains,250.00,False\n",
        # User has invalid signup date outside 2025 -> will be quarantined
        "users.csv": "user_id,signup_timestamp,acquisition_channel,city,device_family\nUSR-000001,2024-05-10 10:00:00,Organic,Bengaluru,Android\n",
        "sessions.csv": "session_id,user_id,session_start,session_end,duration_seconds,platform,referrer_medium,is_bounce\nSES-000001,USR-000001,2025-05-10 12:00:00,2025-05-10 12:15:00,900,Android,Direct,False\n",
        "orders.csv": "order_id,session_id,user_id,restaurant_id,order_timestamp,delivery_timestamp,order_status,subtotal_amount,delivery_fee,discount_amount,tip_amount,total_amount,payment_method,delivery_time_minutes\nORD-000001,SES-000001,USR-000001,RST-00001,2025-05-10 12:10:00,2025-05-10 12:40:00,delivered,250.00,29.00,0.00,20.00,299.00,UPI,30\n",
        "order_items.csv": "order_item_id,order_id,item_id,quantity,unit_price,item_subtotal\nORI-0000001,ORD-000001,ITM-000001,1,250.00,250.00\n",
        "events.csv": "event_id,session_id,user_id,event_timestamp,event_type,screen_name,restaurant_id,item_id\nEVT-00000001,SES-000001,USR-000001,2025-05-10 12:00:00,app_open,Home,,\n",
        "experiment_assignments.csv": "assignment_id,user_id,experiment_id,experiment_name,variant,assigned_at\nEXP-000001,USR-000001,EXP_A,Test A,control,2025-05-10 10:30:00\n",
    }
    for name, content in files.items():
        (raw_dir / name).write_text(content, encoding="utf-8")

    pipeline = ETLPipeline(raw_dir=raw_dir, processed_dir=proc_dir)
    summary = pipeline.run()

    # User was quarantined
    assert summary["quarantined_row_counts"]["users"] == 1
    assert summary["processed_row_counts"]["users"] == 0

    # Downstream session, order, order_items, events, and assignments must be quarantined as orphans
    assert summary["quarantined_row_counts"]["sessions"] == 1
    assert summary["processed_row_counts"]["sessions"] == 0
    assert summary["quarantined_row_counts"]["orders"] == 1
    assert summary["processed_row_counts"]["orders"] == 0
    assert summary["quarantined_row_counts"]["events"] == 1
    assert summary["processed_row_counts"]["events"] == 0

    # Processed output files must be empty
    df_u = pd.read_parquet(proc_dir / "users.parquet")
    assert len(df_u) == 0


def test_raw_file_immutability(small_raw_data: Path, tmp_path):
    """Verify that raw files are not altered in any way during the ETL execution."""
    raw_files = list(small_raw_data.glob("*.csv"))
    hashes_before = {f.name: _compute_file_hash(f) for f in raw_files}

    proc_dir = tmp_path / "proc_immutability"
    pipeline = ETLPipeline(raw_dir=small_raw_data, processed_dir=proc_dir)
    pipeline.run()

    hashes_after = {f.name: _compute_file_hash(f) for f in raw_files}
    assert hashes_before == hashes_after, "Raw files were modified during pipeline execution!"


def test_repeatable_output(small_raw_data: Path, tmp_path):
    """Verify that running the pipeline twice produces identical processed records."""
    proc1 = tmp_path / "proc_run1"
    proc2 = tmp_path / "proc_run2"

    pipeline1 = ETLPipeline(raw_dir=small_raw_data, processed_dir=proc1)
    pipeline1.run()

    pipeline2 = ETLPipeline(raw_dir=small_raw_data, processed_dir=proc2)
    pipeline2.run()

    for table in ["users", "restaurants", "menu_items", "sessions", "orders", "order_items", "events"]:
        df1 = pd.read_parquet(proc1 / f"{table}.parquet")
        df2 = pd.read_parquet(proc2 / f"{table}.parquet")
        pd.testing.assert_frame_equal(df1, df2)
