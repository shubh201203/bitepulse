"""Automated verification suite for the BitePulse Data Quality & Validation Framework."""

from __future__ import annotations

import csv
import hashlib
from datetime import datetime
from pathlib import Path
from typing import Dict, List
import pytest

from src.validation.engine import DataQualityEngine
from src.validation.models import CheckSeverity, CheckStatus
from src.validation.run_quality_checks import run_checks_cli


def _compute_file_hash(path: Path) -> str:
    hasher = hashlib.md5()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            hasher.update(chunk)
    return hasher.hexdigest()


@pytest.fixture
def clean_dataset(tmp_path: Path) -> Path:
    """Create a minimal 100% valid BitePulse raw dataset fixture."""
    raw = tmp_path / "clean_raw"
    raw.mkdir()

    users_csv = (
        "user_id,signup_timestamp,acquisition_channel,city,device_family\n"
        "USR-000001,2025-05-10 10:00:00,Organic,Bengaluru,Android\n"
        "USR-000002,2025-05-11 11:30:00,Instagram Ads,Mumbai,iOS\n"
    )
    restaurants_csv = (
        "restaurant_id,restaurant_name,city,cuisine_type,pricing_tier,commission_rate,average_rating,is_active\n"
        "RST-00001,Biryani Palace,Bengaluru,Biryani,$$,0.200,4.50,True\n"
        "RST-00002,Dosa Corner,Mumbai,South Indian,$,0.180,4.20,True\n"
    )
    menu_items_csv = (
        "item_id,restaurant_id,item_name,item_category,price,is_vegetarian\n"
        "ITM-000001,RST-00001,Chicken Biryani,Mains,250.00,False\n"
        "ITM-000002,RST-00001,Raita,Appetizers,50.00,True\n"
        "ITM-000003,RST-00002,Masala Dosa,Mains,120.00,True\n"
    )
    sessions_csv = (
        "session_id,user_id,session_start,session_end,duration_seconds,platform,referrer_medium,is_bounce\n"
        "SES-000001,USR-000001,2025-05-10 12:00:00,2025-05-10 12:20:00,1200,Android,Direct,False\n"
        "SES-000002,USR-000002,2025-05-11 14:00:00,2025-05-11 14:00:20,20,iOS,Social Media Ad,True\n"
    )
    orders_csv = (
        "order_id,session_id,user_id,restaurant_id,order_timestamp,delivery_timestamp,order_status,subtotal_amount,delivery_fee,discount_amount,tip_amount,total_amount,payment_method,delivery_time_minutes\n"
        "ORD-000001,SES-000001,USR-000001,RST-00001,2025-05-10 12:15:00,2025-05-10 12:45:00,delivered,300.00,29.00,20.00,10.00,319.00,UPI,30\n"
    )
    order_items_csv = (
        "order_item_id,order_id,item_id,quantity,unit_price,item_subtotal\n"
        "ORI-0000001,ORD-000001,ITM-000001,1,250.00,250.00\n"
        "ORI-0000002,ORD-000001,ITM-000002,1,50.00,50.00\n"
    )
    events_csv = (
        "event_id,session_id,user_id,event_timestamp,event_type,screen_name,restaurant_id,item_id\n"
        "EVT-00000001,SES-000001,USR-000001,2025-05-10 12:00:00,app_open,Home,,\n"
        "EVT-00000002,SES-000001,USR-000001,2025-05-10 12:05:00,view_restaurant,RestaurantPage,RST-00001,\n"
        "EVT-00000003,SES-000001,USR-000001,2025-05-10 12:15:00,order_confirmed,OrderTracking,RST-00001,\n"
        "EVT-00000004,SES-000002,USR-000002,2025-05-11 14:00:00,app_open,Home,,\n"
    )
    assignments_csv = (
        "assignment_id,user_id,experiment_id,experiment_name,variant,assigned_at\n"
        "EXP-000001,USR-000001,EXP_CHECKOUT_ONE_CLICK,One-Click Checkout,control,2025-05-10 10:15:00\n"
        "EXP-000002,USR-000002,EXP_CHECKOUT_ONE_CLICK,One-Click Checkout,treatment,2025-05-11 12:00:00\n"
    )

    (raw / "users.csv").write_text(users_csv, encoding="utf-8")
    (raw / "restaurants.csv").write_text(restaurants_csv, encoding="utf-8")
    (raw / "menu_items.csv").write_text(menu_items_csv, encoding="utf-8")
    (raw / "sessions.csv").write_text(sessions_csv, encoding="utf-8")
    (raw / "orders.csv").write_text(orders_csv, encoding="utf-8")
    (raw / "order_items.csv").write_text(order_items_csv, encoding="utf-8")
    (raw / "events.csv").write_text(events_csv, encoding="utf-8")
    (raw / "experiment_assignments.csv").write_text(assignments_csv, encoding="utf-8")

    return raw


def test_clean_raw_dataset_passes_all_checks(clean_dataset: Path):
    """Verify that a 100% compliant dataset produces 0 failures across all categories."""
    engine = DataQualityEngine(data_dir=clean_dataset, layer="raw")
    report = engine.run_all_checks()

    assert report.failed_checks == 0, f"Expected 0 failures, got {report.failed_checks}"
    assert report.passed_checks > 0
    assert report.total_checks == report.passed_checks + report.warning_checks


def test_clean_processed_dataset_passes_all_checks(clean_dataset: Path, tmp_path: Path):
    """Verify that a processed dataset with derived columns passes all processed checks."""
    proc = tmp_path / "clean_proc"
    proc.mkdir()

    # Create processed versions with derived fields
    users_csv = (
        "user_id,signup_timestamp,signup_date,signup_cohort_month,acquisition_channel,city,device_family\n"
        "USR-000001,2025-05-10 10:00:00,2025-05-10,2025-05,Organic,Bengaluru,Android\n"
        "USR-000002,2025-05-11 11:30:00,2025-05-11,2025-05,Instagram Ads,Mumbai,iOS\n"
    )
    sessions_csv = (
        "session_id,user_id,session_start,session_end,session_date,session_hour,duration_seconds,platform,referrer_medium,is_bounce\n"
        "SES-000001,USR-000001,2025-05-10 12:00:00,2025-05-10 12:20:00,2025-05-10,12,1200,Android,Direct,False\n"
        "SES-000002,USR-000002,2025-05-11 14:00:00,2025-05-11 14:00:20,2025-05-11,14,20,iOS,Social Media Ad,True\n"
    )
    orders_csv = (
        "order_id,session_id,user_id,restaurant_id,order_timestamp,delivery_timestamp,order_date,order_month,order_hour,order_status,is_delivered,is_cancelled,is_refunded,subtotal_amount,delivery_fee,discount_amount,tip_amount,total_amount,platform_commission,payment_method,delivery_time_minutes\n"
        "ORD-000001,SES-000001,USR-000001,RST-00001,2025-05-10 12:15:00,2025-05-10 12:45:00,2025-05-10,2025-05,12,delivered,True,False,False,300.00,29.00,20.00,10.00,319.00,60.00,UPI,30\n"
    )
    events_csv = (
        "event_id,session_id,user_id,event_timestamp,event_date,event_type,screen_name,restaurant_id,item_id\n"
        "EVT-00000001,SES-000001,USR-000001,2025-05-10 12:00:00,2025-05-10,app_open,Home,,\n"
        "EVT-00000002,SES-000001,USR-000001,2025-05-10 12:05:00,2025-05-10,view_restaurant,RestaurantPage,RST-00001,\n"
        "EVT-00000003,SES-000001,USR-000001,2025-05-10 12:15:00,2025-05-10,order_confirmed,OrderTracking,RST-00001,\n"
        "EVT-00000004,SES-000002,USR-000002,2025-05-11 14:00:00,2025-05-11,app_open,Home,,\n"
    )
    assignments_csv = (
        "assignment_id,user_id,experiment_id,experiment_name,variant,assigned_at,assigned_date\n"
        "EXP-000001,USR-000001,EXP_CHECKOUT_ONE_CLICK,One-Click Checkout,control,2025-05-10 10:15:00,2025-05-10\n"
        "EXP-000002,USR-000002,EXP_CHECKOUT_ONE_CLICK,One-Click Checkout,treatment,2025-05-11 12:00:00,2025-05-11\n"
    )

    for f in ["restaurants.csv", "menu_items.csv", "order_items.csv"]:
        (proc / f).write_text((clean_dataset / f).read_text(encoding="utf-8"), encoding="utf-8")

    (proc / "users.csv").write_text(users_csv, encoding="utf-8")
    (proc / "sessions.csv").write_text(sessions_csv, encoding="utf-8")
    (proc / "orders.csv").write_text(orders_csv, encoding="utf-8")
    (proc / "events.csv").write_text(events_csv, encoding="utf-8")
    (proc / "experiment_assignments.csv").write_text(assignments_csv, encoding="utf-8")

    engine = DataQualityEngine(data_dir=proc, layer="processed")
    report = engine.run_all_checks()
    assert report.failed_checks == 0
    assert report.passed_checks > 0


def test_duplicate_primary_key_fails(clean_dataset: Path, tmp_path: Path):
    """Verify that duplicate primary keys are detected and trigger FAIL."""
    dirty = tmp_path / "dup_pk"
    dirty.mkdir()
    for f in clean_dataset.glob("*.csv"):
        (dirty / f.name).write_text(f.read_text(encoding="utf-8"), encoding="utf-8")

    # Append duplicate user
    with open(dirty / "users.csv", "a", encoding="utf-8") as f:
        f.write("USR-000001,2025-05-12 10:00:00,Organic,Bengaluru,Android\n")

    engine = DataQualityEngine(data_dir=dirty, layer="raw")
    report = engine.run_all_checks()

    pk_check = next(c for c in report.checks if c.check_id == "STR-02-users")
    assert pk_check.status == CheckStatus.FAIL.value
    assert pk_check.failure_count >= 1
    assert "Duplicate primary key value 'USR-000001'" in pk_check.details[0]


def test_null_primary_key_fails(clean_dataset: Path, tmp_path: Path):
    """Verify that a blank primary key triggers FAIL."""
    dirty = tmp_path / "null_pk"
    dirty.mkdir()
    for f in clean_dataset.glob("*.csv"):
        (dirty / f.name).write_text(f.read_text(encoding="utf-8"), encoding="utf-8")

    # Add order with empty ID
    with open(dirty / "orders.csv", "a", encoding="utf-8") as f:
        f.write(",SES-000001,USR-000001,RST-00001,2025-05-10 12:15:00,,cancelled_by_user,300.00,0.00,0.00,0.00,300.00,UPI,\n")

    engine = DataQualityEngine(data_dir=dirty, layer="raw")
    report = engine.run_all_checks()

    pk_check = next(c for c in report.checks if c.check_id == "STR-02-orders")
    assert pk_check.status == CheckStatus.FAIL.value
    assert any("null or blank" in d for d in pk_check.details)


def test_orphaned_foreign_key_fails(clean_dataset: Path, tmp_path: Path):
    """Verify that orphaned relational foreign keys are detected and trigger FAIL."""
    dirty = tmp_path / "orphan_fk"
    dirty.mkdir()
    for f in clean_dataset.glob("*.csv"):
        (dirty / f.name).write_text(f.read_text(encoding="utf-8"), encoding="utf-8")

    # Point menu item to nonexistent restaurant RST-99999
    (dirty / "menu_items.csv").write_text(
        "item_id,restaurant_id,item_name,item_category,price,is_vegetarian\n"
        "ITM-000001,RST-99999,Biryani,Mains,250.00,False\n",
        encoding="utf-8"
    )

    engine = DataQualityEngine(data_dir=dirty, layer="raw")
    report = engine.run_all_checks()

    fk_check = next(c for c in report.checks if c.check_id == "STR-03-menu_items-restaurant")
    assert fk_check.status == CheckStatus.FAIL.value
    assert any("RST-99999" in d for d in fk_check.details)


def test_session_chronology_inversion_fails(clean_dataset: Path, tmp_path: Path):
    """Verify that session_start > session_end triggers FAIL."""
    dirty = tmp_path / "chrono_inv"
    dirty.mkdir()
    for f in clean_dataset.glob("*.csv"):
        (dirty / f.name).write_text(f.read_text(encoding="utf-8"), encoding="utf-8")

    # Inverted session
    (dirty / "sessions.csv").write_text(
        "session_id,user_id,session_start,session_end,duration_seconds,platform,referrer_medium,is_bounce\n"
        "SES-000001,USR-000001,2025-05-10 12:30:00,2025-05-10 12:00:00,1800,Android,Direct,False\n",
        encoding="utf-8"
    )

    engine = DataQualityEngine(data_dir=dirty, layer="raw")
    report = engine.run_all_checks()

    chrono_check = next(c for c in report.checks if c.check_id == "TMP-02-sessions")
    assert chrono_check.status == CheckStatus.FAIL.value
    assert any("start exceeds end" in d for d in chrono_check.details)


def test_event_outside_session_bounds_fails(clean_dataset: Path, tmp_path: Path):
    """Verify that event timestamp outside session bounds triggers FAIL."""
    dirty = tmp_path / "evt_bounds"
    dirty.mkdir()
    for f in clean_dataset.glob("*.csv"):
        (dirty / f.name).write_text(f.read_text(encoding="utf-8"), encoding="utf-8")

    # Event occurs at 13:00 while session ends at 12:20
    (dirty / "events.csv").write_text(
        "event_id,session_id,user_id,event_timestamp,event_type,screen_name,restaurant_id,item_id\n"
        "EVT-00000001,SES-000001,USR-000001,2025-05-10 13:00:00,app_open,Home,,\n",
        encoding="utf-8"
    )

    engine = DataQualityEngine(data_dir=dirty, layer="raw")
    report = engine.run_all_checks()

    evt_check = next(c for c in report.checks if c.check_id == "TMP-03-events-bounds")
    assert evt_check.status == CheckStatus.FAIL.value
    assert any("outside session" in d for d in evt_check.details)


def test_event_user_session_mismatch_fails(clean_dataset: Path, tmp_path: Path):
    """Verify that event user differing from session owner triggers FAIL."""
    dirty = tmp_path / "user_sess_mismatch"
    dirty.mkdir()
    for f in clean_dataset.glob("*.csv"):
        (dirty / f.name).write_text(f.read_text(encoding="utf-8"), encoding="utf-8")

    # Session 1 belongs to USR-000001, but event says USR-000002
    (dirty / "events.csv").write_text(
        "event_id,session_id,user_id,event_timestamp,event_type,screen_name,restaurant_id,item_id\n"
        "EVT-00000001,SES-000001,USR-000002,2025-05-10 12:05:00,app_open,Home,,\n",
        encoding="utf-8"
    )

    engine = DataQualityEngine(data_dir=dirty, layer="raw")
    report = engine.run_all_checks()

    fk_check = next(c for c in report.checks if c.check_id == "STR-03-events-fk")
    assert fk_check.status == CheckStatus.FAIL.value
    assert any("does not match session" in d for d in fk_check.details)


def test_order_lifecycle_inconsistency_fails(clean_dataset: Path, tmp_path: Path):
    """Verify that delivered orders missing delivery metrics trigger FAIL."""
    dirty = tmp_path / "lifecycle_err"
    dirty.mkdir()
    for f in clean_dataset.glob("*.csv"):
        (dirty / f.name).write_text(f.read_text(encoding="utf-8"), encoding="utf-8")

    # Delivered order with empty delivery timestamp
    (dirty / "orders.csv").write_text(
        "order_id,session_id,user_id,restaurant_id,order_timestamp,delivery_timestamp,order_status,subtotal_amount,delivery_fee,discount_amount,tip_amount,total_amount,payment_method,delivery_time_minutes\n"
        "ORD-000001,SES-000001,USR-000001,RST-00001,2025-05-10 12:15:00,,delivered,300.00,29.00,20.00,10.00,319.00,UPI,\n",
        encoding="utf-8"
    )

    engine = DataQualityEngine(data_dir=dirty, layer="raw")
    report = engine.run_all_checks()

    life_check = next(c for c in report.checks if c.check_id == "TMP-03-orders")
    assert life_check.status == CheckStatus.FAIL.value
    assert any("missing delivery_timestamp" in d for d in life_check.details)


def test_financial_total_imbalance_fails(clean_dataset: Path, tmp_path: Path):
    """Verify that total != subtotal + fee - discount + tip triggers FAIL."""
    dirty = tmp_path / "fin_imbalance"
    dirty.mkdir()
    for f in clean_dataset.glob("*.csv"):
        (dirty / f.name).write_text(f.read_text(encoding="utf-8"), encoding="utf-8")

    # Total says 999.00 instead of 319.00
    (dirty / "orders.csv").write_text(
        "order_id,session_id,user_id,restaurant_id,order_timestamp,delivery_timestamp,order_status,subtotal_amount,delivery_fee,discount_amount,tip_amount,total_amount,payment_method,delivery_time_minutes\n"
        "ORD-000001,SES-000001,USR-000001,RST-00001,2025-05-10 12:15:00,2025-05-10 12:45:00,delivered,300.00,29.00,20.00,10.00,999.00,UPI,30\n",
        encoding="utf-8"
    )

    engine = DataQualityEngine(data_dir=dirty, layer="raw")
    report = engine.run_all_checks()

    fin_check = next(c for c in report.checks if c.check_id == "FIN-01-order-total")
    assert fin_check.status == CheckStatus.FAIL.value
    assert any("balance mismatch" in d for d in fin_check.details)


def test_line_item_subtotal_calculation_fails(clean_dataset: Path, tmp_path: Path):
    """Verify that item_subtotal != quantity * unit_price triggers FAIL."""
    dirty = tmp_path / "subtotal_calc_err"
    dirty.mkdir()
    for f in clean_dataset.glob("*.csv"):
        (dirty / f.name).write_text(f.read_text(encoding="utf-8"), encoding="utf-8")

    # 1 * 250.00 says 999.00
    (dirty / "order_items.csv").write_text(
        "order_item_id,order_id,item_id,quantity,unit_price,item_subtotal\n"
        "ORI-0000001,ORD-000001,ITM-000001,1,250.00,999.00\n",
        encoding="utf-8"
    )

    engine = DataQualityEngine(data_dir=dirty, layer="raw")
    report = engine.run_all_checks()

    sub_check = next(c for c in report.checks if c.check_id == "FIN-02-line-item-subtotal")
    assert sub_check.status == CheckStatus.FAIL.value
    assert any("calculation error" in d for d in sub_check.details)


def test_order_subtotal_rollup_mismatch_fails(clean_dataset: Path, tmp_path: Path):
    """Verify that order.subtotal != sum(item_subtotals) triggers FAIL."""
    dirty = tmp_path / "subtotal_rollup_err"
    dirty.mkdir()
    for f in clean_dataset.glob("*.csv"):
        (dirty / f.name).write_text(f.read_text(encoding="utf-8"), encoding="utf-8")

    # Order says subtotal 300.00 but items only sum to 250.00
    (dirty / "order_items.csv").write_text(
        "order_item_id,order_id,item_id,quantity,unit_price,item_subtotal\n"
        "ORI-0000001,ORD-000001,ITM-000001,1,250.00,250.00\n",
        encoding="utf-8"
    )

    engine = DataQualityEngine(data_dir=dirty, layer="raw")
    report = engine.run_all_checks()

    rollup_check = next(c for c in report.checks if c.check_id == "FIN-03-subtotal-rollup")
    assert rollup_check.status == CheckStatus.FAIL.value
    assert any("rollup" in d for d in rollup_check.details)


def test_invalid_categorical_domain_fails(clean_dataset: Path, tmp_path: Path):
    """Verify that unauthorized categorical domain values trigger FAIL."""
    dirty = tmp_path / "cat_domain_err"
    dirty.mkdir()
    for f in clean_dataset.glob("*.csv"):
        (dirty / f.name).write_text(f.read_text(encoding="utf-8"), encoding="utf-8")

    # Invalid city 'Atlantis'
    (dirty / "users.csv").write_text(
        "user_id,signup_timestamp,acquisition_channel,city,device_family\n"
        "USR-000001,2025-05-10 10:00:00,Organic,Atlantis,Android\n",
        encoding="utf-8"
    )

    engine = DataQualityEngine(data_dir=dirty, layer="raw")
    report = engine.run_all_checks()

    cat_check = next(c for c in report.checks if c.check_id == "STR-04-users-city")
    assert cat_check.status == CheckStatus.FAIL.value
    assert any("Atlantis" in d for d in cat_check.details)


def test_missing_required_column_fails(clean_dataset: Path, tmp_path: Path):
    """Verify that a missing required schema column header triggers FAIL."""
    dirty = tmp_path / "missing_col_err"
    dirty.mkdir()
    for f in clean_dataset.glob("*.csv"):
        (dirty / f.name).write_text(f.read_text(encoding="utf-8"), encoding="utf-8")

    # Omit 'pricing_tier' from restaurants.csv
    (dirty / "restaurants.csv").write_text(
        "restaurant_id,restaurant_name,city,cuisine_type,commission_rate,average_rating,is_active\n"
        "RST-00001,Biryani Palace,Bengaluru,Biryani,0.200,4.50,True\n",
        encoding="utf-8"
    )

    engine = DataQualityEngine(data_dir=dirty, layer="raw")
    report = engine.run_all_checks()

    col_check = next(c for c in report.checks if c.check_id == "STR-01-restaurants")
    assert col_check.status == CheckStatus.FAIL.value
    assert any("pricing_tier" in d for d in col_check.details)


def test_restaurant_item_ownership_fails(clean_dataset: Path, tmp_path: Path):
    """Verify that an order containing dishes from a different restaurant triggers FAIL."""
    dirty = tmp_path / "cross_restaurant_err"
    dirty.mkdir()
    for f in clean_dataset.glob("*.csv"):
        (dirty / f.name).write_text(f.read_text(encoding="utf-8"), encoding="utf-8")

    # Order ORD-000001 is with RST-00001, but line item ITM-000003 belongs to RST-00002
    (dirty / "order_items.csv").write_text(
        "order_item_id,order_id,item_id,quantity,unit_price,item_subtotal\n"
        "ORI-0000001,ORD-000001,ITM-000003,1,300.00,300.00\n",
        encoding="utf-8"
    )

    engine = DataQualityEngine(data_dir=dirty, layer="raw")
    report = engine.run_all_checks()

    own_check = next(c for c in report.checks if c.check_id == "PRD-01-restaurant-item-ownership")
    assert own_check.status == CheckStatus.FAIL.value
    assert any("does not match order" in d for d in own_check.details)


def test_funnel_unconfirmed_order_fails(clean_dataset: Path, tmp_path: Path):
    """Verify that an order lacking an order_confirmed event triggers FAIL."""
    dirty = tmp_path / "funnel_err"
    dirty.mkdir()
    for f in clean_dataset.glob("*.csv"):
        (dirty / f.name).write_text(f.read_text(encoding="utf-8"), encoding="utf-8")

    # Remove the order_confirmed event
    (dirty / "events.csv").write_text(
        "event_id,session_id,user_id,event_timestamp,event_type,screen_name,restaurant_id,item_id\n"
        "EVT-00000001,SES-000001,USR-000001,2025-05-10 12:00:00,app_open,Home,,\n",
        encoding="utf-8"
    )

    engine = DataQualityEngine(data_dir=dirty, layer="raw")
    report = engine.run_all_checks()

    funnel_check = next(c for c in report.checks if c.check_id == "PRD-05-funnel-order-linkage")
    assert funnel_check.status == CheckStatus.FAIL.value
    assert any("has no corresponding 'order_confirmed' event" in d for d in funnel_check.details)


def test_warning_vs_hard_failure_distinction(clean_dataset: Path, tmp_path: Path):
    """Verify that warning-level checks (e.g. variant imbalance) set status WARN without failing run."""
    skewed = tmp_path / "warn_skew"
    skewed.mkdir()
    for f in clean_dataset.glob("*.csv"):
        (skewed / f.name).write_text(f.read_text(encoding="utf-8"), encoding="utf-8")

    # 4 control vs 0 treatment -> 100% control (triggers warning check PRD-03)
    (skewed / "experiment_assignments.csv").write_text(
        "assignment_id,user_id,experiment_id,experiment_name,variant,assigned_at\n"
        "EXP-000001,USR-000001,EXP_CHECKOUT_ONE_CLICK,One-Click Checkout,control,2025-05-10 10:15:00\n"
        "EXP-000002,USR-000001,EXP_CHECKOUT_ONE_CLICK,One-Click Checkout,control,2025-05-10 10:20:00\n"
        "EXP-000003,USR-000002,EXP_CHECKOUT_ONE_CLICK,One-Click Checkout,control,2025-05-11 12:00:00\n"
        "EXP-000004,USR-000002,EXP_CHECKOUT_ONE_CLICK,One-Click Checkout,control,2025-05-11 12:05:00\n",
        encoding="utf-8"
    )

    engine = DataQualityEngine(data_dir=skewed, layer="raw")
    report = engine.run_all_checks()

    warn_check = next(c for c in report.checks if c.check_id == "PRD-03-variant-balance")
    assert warn_check.status == CheckStatus.WARN.value
    assert warn_check.severity == CheckSeverity.WARNING.value
    assert report.failed_checks == 0
    assert report.warning_checks == 1


def test_quality_report_json_schema(clean_dataset: Path):
    """Verify that report dictionary contains expected schema keys."""
    engine = DataQualityEngine(data_dir=clean_dataset, layer="raw")
    report = engine.run_all_checks()
    data = report.to_dict()

    assert "layer" in data
    assert "timestamp" in data
    assert "data_dir" in data
    assert "summary" in data
    assert "checks" in data
    assert "metrics" in data
    assert isinstance(data["checks"], list)
    for c in data["checks"]:
        assert {"check_id", "check_name", "category", "table", "status", "severity", "failure_count", "details"}.issubset(c.keys())


def test_cli_exit_codes(clean_dataset: Path, tmp_path: Path):
    """Verify CLI exit codes: 0 for clean data, 1 for malformed data."""
    rep_dir = tmp_path / "reports_test"

    # Clean data returns 0
    code_clean = run_checks_cli(layer="raw", raw_dir=clean_dataset, output_dir=rep_dir)
    assert code_clean == 0

    # Malformed data returns 1
    dirty = tmp_path / "cli_dirty"
    dirty.mkdir()
    for f in clean_dataset.glob("*.csv"):
        (dirty / f.name).write_text(f.read_text(encoding="utf-8"), encoding="utf-8")
    # Break total amount
    (dirty / "orders.csv").write_text(
        "order_id,session_id,user_id,restaurant_id,order_timestamp,delivery_timestamp,order_status,subtotal_amount,delivery_fee,discount_amount,tip_amount,total_amount,payment_method,delivery_time_minutes\n"
        "ORD-000001,SES-000001,USR-000001,RST-00001,2025-05-10 12:15:00,2025-05-10 12:45:00,delivered,300.00,29.00,20.00,10.00,999.00,UPI,30\n",
        encoding="utf-8"
    )

    code_dirty = run_checks_cli(layer="raw", raw_dir=dirty, output_dir=rep_dir)
    assert code_dirty == 1


def test_validation_determinism(clean_dataset: Path):
    """Verify that running validator repeatedly on unchanged data produces identical results."""
    engine1 = DataQualityEngine(data_dir=clean_dataset, layer="raw")
    rep1 = engine1.run_all_checks()

    engine2 = DataQualityEngine(data_dir=clean_dataset, layer="raw")
    rep2 = engine2.run_all_checks()

    assert rep1.total_checks == rep2.total_checks
    assert rep1.passed_checks == rep2.passed_checks
    assert rep1.failed_checks == rep2.failed_checks
    for c1, c2 in zip(rep1.checks, rep2.checks):
        assert c1.check_id == c2.check_id
        assert c1.status == c2.status
        assert c1.failure_count == c2.failure_count


def test_raw_data_immutability_during_validation(clean_dataset: Path):
    """Verify that raw files are not modified during validation."""
    hashes_before = {f.name: _compute_file_hash(f) for f in clean_dataset.glob("*.csv")}

    engine = DataQualityEngine(data_dir=clean_dataset, layer="raw")
    engine.run_all_checks()

    hashes_after = {f.name: _compute_file_hash(f) for f in clean_dataset.glob("*.csv")}
    assert hashes_before == hashes_after, "Validation modified raw files!"


def test_malformed_timestamp_text_fails(clean_dataset: Path, tmp_path: Path):
    """Verify that unparseable non-timestamp text in date fields triggers FAIL."""
    dirty = tmp_path / "malformed_ts_err"
    dirty.mkdir()
    for f in clean_dataset.glob("*.csv"):
        (dirty / f.name).write_text(f.read_text(encoding="utf-8"), encoding="utf-8")

    # Malformed text instead of ISO timestamp
    (dirty / "users.csv").write_text(
        "user_id,signup_timestamp,acquisition_channel,city,device_family\n"
        "USR-000001,NOT_A_REAL_TIMESTAMP,Organic,Bengaluru,Android\n",
        encoding="utf-8"
    )

    engine = DataQualityEngine(data_dir=dirty, layer="raw")
    report = engine.run_all_checks()

    ts_check = next(c for c in report.checks if c.check_id == "TMP-01-users")
    assert ts_check.status == CheckStatus.FAIL.value
    assert any("invalid signup_timestamp" in d for d in ts_check.details)


def test_invalid_experiment_id_and_variant_fails(clean_dataset: Path, tmp_path: Path):
    """Verify that unauthorized experiment identifiers or variants trigger FAIL."""
    dirty = tmp_path / "exp_domain_err"
    dirty.mkdir()
    for f in clean_dataset.glob("*.csv"):
        (dirty / f.name).write_text(f.read_text(encoding="utf-8"), encoding="utf-8")

    # Invalid experiment ID and invalid variant
    (dirty / "experiment_assignments.csv").write_text(
        "assignment_id,user_id,experiment_id,experiment_name,variant,assigned_at\n"
        "EXP-000001,USR-000001,EXP_INVALID_UNKNOWN,Fake Campaign,random_variant,2025-05-10 10:15:00\n",
        encoding="utf-8"
    )

    engine = DataQualityEngine(data_dir=dirty, layer="raw")
    report = engine.run_all_checks()

    exp_id_check = next(c for c in report.checks if c.check_id == "STR-04-experiment_assignments-experiment_id")
    variant_check = next(c for c in report.checks if c.check_id == "STR-04-experiment_assignments-variant")
    assert exp_id_check.status == CheckStatus.FAIL.value
    assert variant_check.status == CheckStatus.FAIL.value


def test_incorrect_derived_cohort_calendar_fields_fail(clean_dataset: Path, tmp_path: Path):
    """Verify that inaccurate derived calendar/cohort fields in processed data trigger FAIL."""
    proc = tmp_path / "proc_derived_err"
    proc.mkdir()
    for f in ["restaurants.csv", "menu_items.csv", "sessions.csv", "orders.csv", "order_items.csv", "events.csv", "experiment_assignments.csv"]:
        (proc / f).write_text((clean_dataset / f).read_text(encoding="utf-8"), encoding="utf-8")

    # Wrong cohort month '2024-01' for a 2025-05 signup
    users_csv = (
        "user_id,signup_timestamp,signup_date,signup_cohort_month,acquisition_channel,city,device_family\n"
        "USR-000001,2025-05-10 10:00:00,2025-05-10,2024-01,Organic,Bengaluru,Android\n"
    )
    (proc / "users.csv").write_text(users_csv, encoding="utf-8")

    engine = DataQualityEngine(data_dir=proc, layer="processed")
    report = engine.run_all_checks()

    derived_check = next(c for c in report.checks if c.check_id == "TMP-04-derived-fields")
    assert derived_check.status == CheckStatus.FAIL.value
    assert any("signup_cohort_month mismatch" in d for d in derived_check.details)


def test_contradictory_lifecycle_events_fail(clean_dataset: Path, tmp_path: Path):
    """Verify that a bounce session containing an order_confirmed event triggers FAIL."""
    dirty = tmp_path / "bounce_contradiction_err"
    dirty.mkdir()
    for f in clean_dataset.glob("*.csv"):
        (dirty / f.name).write_text(f.read_text(encoding="utf-8"), encoding="utf-8")

    # Session 2 is marked is_bounce=True, but has an order_confirmed event
    (dirty / "events.csv").write_text(
        "event_id,session_id,user_id,event_timestamp,event_type,screen_name,restaurant_id,item_id\n"
        "EVT-00000001,SES-000001,USR-000001,2025-05-10 12:00:00,app_open,Home,,\n"
        "EVT-00000002,SES-000001,USR-000001,2025-05-10 12:15:00,order_confirmed,OrderTracking,RST-00001,\n"
        "EVT-00000003,SES-000002,USR-000002,2025-05-11 14:00:00,app_open,Home,,\n"
        "EVT-00000004,SES-000002,USR-000002,2025-05-11 14:00:10,order_confirmed,OrderTracking,RST-00002,\n",
        encoding="utf-8"
    )

    engine = DataQualityEngine(data_dir=dirty, layer="raw")
    report = engine.run_all_checks()

    event_check = next(c for c in report.checks if c.check_id == "PRD-04-event-uniqueness")
    assert event_check.status == CheckStatus.FAIL.value
    assert any("Contradictory lifecycle event" in d for d in event_check.details)


def test_wrong_data_types_and_nulls_in_required_fields_fail(clean_dataset: Path, tmp_path: Path):
    """Verify that empty non-key required strings or negative integer durations trigger FAIL."""
    dirty = tmp_path / "types_nulls_err"
    dirty.mkdir()
    for f in clean_dataset.glob("*.csv"):
        (dirty / f.name).write_text(f.read_text(encoding="utf-8"), encoding="utf-8")

    # Blank restaurant name and negative duration in session
    (dirty / "restaurants.csv").write_text(
        "restaurant_id,restaurant_name,city,cuisine_type,pricing_tier,commission_rate,average_rating,is_active\n"
        "RST-00001,,Bengaluru,Biryani,$$,0.200,4.50,True\n",
        encoding="utf-8"
    )
    (dirty / "sessions.csv").write_text(
        "session_id,user_id,session_start,session_end,duration_seconds,platform,referrer_medium,is_bounce\n"
        "SES-000001,USR-000001,2025-05-10 12:00:00,2025-05-10 12:20:00,-999,Android,Direct,False\n",
        encoding="utf-8"
    )

    engine = DataQualityEngine(data_dir=dirty, layer="raw")
    report = engine.run_all_checks()

    null_type_check = next(c for c in report.checks if c.check_id == "STR-01B-types-and-nulls")
    assert null_type_check.status == CheckStatus.FAIL.value
    assert any("missing restaurant_name" in d for d in null_type_check.details)
    assert any("invalid duration_seconds" in d for d in null_type_check.details)


def test_cross_layer_identifier_preservation_fails_on_missing_id(clean_dataset: Path, tmp_path: Path):
    """Verify that missing raw IDs in processed tables trigger FAIL."""
    proc = tmp_path / "proc_missing_id"
    proc.mkdir()
    for f in clean_dataset.glob("*.csv"):
        (proc / f.name).write_text(f.read_text(encoding="utf-8"), encoding="utf-8")

    # In processed users table, omit USR-000002
    (proc / "users.csv").write_text(
        "user_id,signup_timestamp,signup_date,signup_cohort_month,acquisition_channel,city,device_family\n"
        "USR-000001,2025-05-10 10:00:00,2025-05-10,2025-05,Organic,Bengaluru,Android\n",
        encoding="utf-8"
    )

    engine = DataQualityEngine(data_dir=proc, layer="processed", raw_dir=clean_dataset)
    report = engine.run_all_checks()

    pres_check = next(c for c in report.checks if c.check_id == "STR-06-identifier-preservation")
    assert pres_check.status == CheckStatus.FAIL.value
    assert any("USR-000002" in d for d in pres_check.details)

