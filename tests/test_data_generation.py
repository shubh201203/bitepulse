"""Automated verification suite for the BitePulse Synthetic Data Generation Engine."""

from __future__ import annotations

import csv
import statistics
from collections import Counter
from datetime import datetime
from pathlib import Path
import pytest

from src.data_generation.generator import DataGenerator
from src.validation.data_checks import DataQualityAuditor


@pytest.fixture(scope="module")
def small_dataset(tmp_path_factory) -> Path:
    """Generate a small deterministic test fixture in a temporary directory."""
    temp_dir = tmp_path_factory.mktemp("bitepulse_test_data")
    generator = DataGenerator(
        output_dir=temp_dir,
        seed=42,
        num_users=60,
        num_restaurants=10,
        num_menu_items=90,
        num_sessions=400,
        num_events=2800,
        num_orders=120,
        num_assignments=40,
    )
    generator.run()
    return temp_dir


def _read_csv(file_path: Path) -> list[dict]:
    with open(file_path, "r", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        return list(reader)


def test_seed_determinism(tmp_path_factory):
    """Test that two runs with the same seed produce bitwise identical records."""
    dir1 = tmp_path_factory.mktemp("run1")
    dir2 = tmp_path_factory.mktemp("run2")

    gen1 = DataGenerator(
        output_dir=dir1, seed=42, num_users=20, num_restaurants=5,
        num_menu_items=30, num_sessions=80, num_events=500, num_orders=25, num_assignments=15
    )
    gen2 = DataGenerator(
        output_dir=dir2, seed=42, num_users=20, num_restaurants=5,
        num_menu_items=30, num_sessions=80, num_events=500, num_orders=25, num_assignments=15
    )

    gen1.run()
    gen2.run()

    files = [
        "users.csv", "restaurants.csv", "menu_items.csv", "sessions.csv",
        "orders.csv", "order_items.csv", "events.csv", "experiment_assignments.csv"
    ]
    for filename in files:
        content1 = (dir1 / filename).read_text(encoding="utf-8")
        content2 = (dir2 / filename).read_text(encoding="utf-8")
        assert content1 == content2, f"Determinism mismatch in {filename}"


def test_primary_key_uniqueness(small_dataset: Path):
    """Verify primary key uniqueness across all 8 entities."""
    pk_map = {
        "users.csv": "user_id",
        "restaurants.csv": "restaurant_id",
        "menu_items.csv": "item_id",
        "sessions.csv": "session_id",
        "events.csv": "event_id",
        "orders.csv": "order_id",
        "order_items.csv": "order_item_id",
        "experiment_assignments.csv": "assignment_id",
    }

    for filename, pk_col in pk_map.items():
        rows = _read_csv(small_dataset / filename)
        assert len(rows) > 0, f"{filename} is empty"
        pks = [r[pk_col] for r in rows]
        assert len(pks) == len(set(pks)), f"Duplicate primary keys found in {filename} ({pk_col})"


def test_foreign_key_integrity(small_dataset: Path):
    """Verify referential integrity across all relational connections."""
    users = {r["user_id"] for r in _read_csv(small_dataset / "users.csv")}
    restaurants = {r["restaurant_id"] for r in _read_csv(small_dataset / "restaurants.csv")}
    menu_items = {r["item_id"]: r["restaurant_id"] for r in _read_csv(small_dataset / "menu_items.csv")}
    sessions = {r["session_id"]: r["user_id"] for r in _read_csv(small_dataset / "sessions.csv")}
    orders = {r["order_id"]: r for r in _read_csv(small_dataset / "orders.csv")}

    # menu_items -> restaurants
    for itm_id, rst_id in menu_items.items():
        assert rst_id in restaurants, f"Menu item {itm_id} references nonexistent restaurant {rst_id}"

    # sessions -> users
    for sess_id, u_id in sessions.items():
        assert u_id in users, f"Session {sess_id} references nonexistent user {u_id}"

    # orders -> sessions, users, restaurants
    for ord_id, ord_row in orders.items():
        assert ord_row["session_id"] in sessions, f"Order {ord_id} references missing session {ord_row['session_id']}"
        assert ord_row["user_id"] in users, f"Order {ord_id} references missing user {ord_row['user_id']}"
        assert ord_row["restaurant_id"] in restaurants, f"Order {ord_id} references missing restaurant {ord_row['restaurant_id']}"
        assert sessions[ord_row["session_id"]] == ord_row["user_id"], f"User mismatch in order {ord_id}"

    # order_items -> orders, menu_items
    order_items = _read_csv(small_dataset / "order_items.csv")
    for oi in order_items:
        assert oi["order_id"] in orders, f"Order item {oi['order_item_id']} references missing order {oi['order_id']}"
        assert oi["item_id"] in menu_items, f"Order item {oi['order_item_id']} references missing item {oi['item_id']}"

    # events -> sessions, users, restaurants, items
    events = _read_csv(small_dataset / "events.csv")
    for evt in events:
        assert evt["session_id"] in sessions, f"Event {evt['event_id']} references missing session {evt['session_id']}"
        assert evt["user_id"] in users, f"Event {evt['event_id']} references missing user {evt['user_id']}"
        if evt["restaurant_id"]:
            assert evt["restaurant_id"] in restaurants, f"Event {evt['event_id']} has invalid restaurant {evt['restaurant_id']}"
        if evt["item_id"]:
            assert evt["item_id"] in menu_items, f"Event {evt['event_id']} has invalid item {evt['item_id']}"

    # experiment_assignments -> users
    assignments = _read_csv(small_dataset / "experiment_assignments.csv")
    for a in assignments:
        assert a["user_id"] in users, f"Assignment {a['assignment_id']} references missing user {a['user_id']}"


def test_event_timestamp_ordering_and_session_bounds(small_dataset: Path):
    """Verify chronological monotonicity of events and strict session boundary confinement."""
    sessions = {r["session_id"]: r for r in _read_csv(small_dataset / "sessions.csv")}
    events = _read_csv(small_dataset / "events.csv")

    events_by_session: dict[str, list[dict]] = {}
    for evt in events:
        events_by_session.setdefault(evt["session_id"], []).append(evt)

    for sess_id, sess in sessions.items():
        s_start = datetime.strptime(sess["session_start"], "%Y-%m-%d %H:%M:%S")
        s_end = datetime.strptime(sess["session_end"], "%Y-%m-%d %H:%M:%S")
        assert s_start <= s_end, f"Session {sess_id} has start after end"

        sess_evts = events_by_session.get(sess_id, [])
        assert len(sess_evts) >= 1, f"Session {sess_id} has zero events"

        prev_t = s_start
        for evt in sess_evts:
            evt_t = datetime.strptime(evt["event_timestamp"], "%Y-%m-%d %H:%M:%S")
            assert s_start <= evt_t <= s_end, f"Event {evt['event_id']} timestamp outside session {sess_id} bounds"
            assert evt_t >= prev_t, f"Event {evt['event_id']} out of chronological order in session {sess_id}"
            prev_t = evt_t


def test_order_lifecycle_consistency(small_dataset: Path):
    """Verify order statuses and delivery timestamp business rules."""
    orders = _read_csv(small_dataset / "orders.csv")

    for ord_row in orders:
        status = ord_row["order_status"]
        deliv_ts = ord_row["delivery_timestamp"]
        deliv_mins = ord_row["delivery_time_minutes"]

        if status == "delivered":
            assert deliv_ts != "", f"Delivered order {ord_row['order_id']} missing delivery_timestamp"
            assert deliv_mins != "", f"Delivered order {ord_row['order_id']} missing delivery_time_minutes"
            t_ord = datetime.strptime(ord_row["order_timestamp"], "%Y-%m-%d %H:%M:%S")
            t_del = datetime.strptime(deliv_ts, "%Y-%m-%d %H:%M:%S")
            assert t_del > t_ord, f"Delivery before order in {ord_row['order_id']}"
            assert int(deliv_mins) > 0, f"Non-positive delivery time in {ord_row['order_id']}"
        elif status in ("cancelled_by_user", "cancelled_by_restaurant"):
            assert deliv_ts == "", f"Cancelled order {ord_row['order_id']} should have empty delivery_timestamp"
            assert deliv_mins == "", f"Cancelled order {ord_row['order_id']} should have empty delivery_time_minutes"
        elif status == "refunded":
            assert deliv_ts != "", f"Refunded order {ord_row['order_id']} missing delivery_timestamp"
            assert deliv_mins != "", f"Refunded order {ord_row['order_id']} missing delivery_time_minutes"


def test_order_total_calculations(small_dataset: Path):
    """Verify total_amount = subtotal_amount + delivery_fee - discount_amount + tip_amount."""
    orders = _read_csv(small_dataset / "orders.csv")

    for ord_row in orders:
        subtotal = round(float(ord_row["subtotal_amount"]), 2)
        fee = round(float(ord_row["delivery_fee"]), 2)
        discount = round(float(ord_row["discount_amount"]), 2)
        tip = round(float(ord_row["tip_amount"]), 2)
        total = round(float(ord_row["total_amount"]), 2)

        expected_total = round(subtotal + fee - discount + tip, 2)
        assert total == expected_total, (
            f"Financial balance error in order {ord_row['order_id']}: "
            f"{total} != {subtotal} + {fee} - {discount} + {tip}"
        )
        assert total > 0, f"Non-positive total amount in order {ord_row['order_id']}"
        assert subtotal > 0, f"Non-positive subtotal in order {ord_row['order_id']}"
        assert discount < subtotal, f"Discount exceeds subtotal in order {ord_row['order_id']}"


def test_order_item_subtotal_reconciliation(small_dataset: Path):
    """Verify order line items sum exactly to order subtotal_amount with zero pennies drift."""
    orders = _read_csv(small_dataset / "orders.csv")
    order_items = _read_csv(small_dataset / "order_items.csv")

    items_by_order: dict[str, list[dict]] = {}
    for oi in order_items:
        qty = int(oi["quantity"])
        price = round(float(oi["unit_price"]), 2)
        subtotal = round(float(oi["item_subtotal"]), 2)
        expected_subtotal = round(qty * price, 2)
        assert subtotal == expected_subtotal, (
            f"Line item calculation error in {oi['order_item_id']}: {subtotal} != {qty} * {price}"
        )
        items_by_order.setdefault(oi["order_id"], []).append(oi)

    for ord_row in orders:
        ord_id = ord_row["order_id"]
        ord_items = items_by_order.get(ord_id, [])
        assert len(ord_items) >= 1, f"Order {ord_id} has zero line items"

        sum_subtotals = round(sum(float(oi["item_subtotal"]) for oi in ord_items), 2)
        ord_subtotal = round(float(ord_row["subtotal_amount"]), 2)
        assert sum_subtotals == ord_subtotal, (
            f"Subtotal reconciliation mismatch in order {ord_id}: {sum_subtotals} != {ord_subtotal}"
        )


def test_restaurant_item_ownership(small_dataset: Path):
    """Verify all items inside an order belong strictly to the order's restaurant partner."""
    menu_items = {r["item_id"]: r["restaurant_id"] for r in _read_csv(small_dataset / "menu_items.csv")}
    orders = {r["order_id"]: r["restaurant_id"] for r in _read_csv(small_dataset / "orders.csv")}
    order_items = _read_csv(small_dataset / "order_items.csv")

    for oi in order_items:
        ord_id = oi["order_id"]
        item_id = oi["item_id"]
        ord_restaurant = orders[ord_id]
        item_restaurant = menu_items[item_id]
        assert ord_restaurant == item_restaurant, (
            f"Cross-restaurant violation: Order {ord_id} from {ord_restaurant} contains item {item_id} from {item_restaurant}"
        )


def test_funnel_linkage_confirmed_orders(small_dataset: Path):
    """Verify confirmed orders have preceding checkout events and valid funnel continuity."""
    orders = _read_csv(small_dataset / "orders.csv")
    events = _read_csv(small_dataset / "events.csv")

    events_by_session: dict[str, list[dict]] = {}
    for evt in events:
        events_by_session.setdefault(evt["session_id"], []).append(evt)

    for ord_row in orders:
        sess_id = ord_row["session_id"]
        sess_events = events_by_session.get(sess_id, [])

        event_types = [e["event_type"] for e in sess_events]
        assert "app_open" in event_types, f"Missing app_open in order session {sess_id}"
        assert "view_restaurant" in event_types, f"Missing view_restaurant in order session {sess_id}"
        assert "add_to_cart" in event_types, f"Missing add_to_cart in order session {sess_id}"
        assert "initiate_checkout" in event_types, f"Missing initiate_checkout in order session {sess_id}"
        assert "order_confirmed" in event_types, f"Missing order_confirmed in order session {sess_id}"

        confirmed_evts = [e for e in sess_events if e["event_type"] == "order_confirmed"]
        assert len(confirmed_evts) == 1, f"Multiple or zero order_confirmed events in session {sess_id}"
        assert confirmed_evts[0]["event_timestamp"] == ord_row["order_timestamp"], (
            f"Timestamp mismatch between order_confirmed event and order {ord_row['order_id']}"
        )


def test_basket_distribution_and_integrity(small_dataset: Path):
    """Verify basket distribution properties and ensure audit metrics are calculated dynamically."""
    orders = _read_csv(small_dataset / "orders.csv")
    order_items = _read_csv(small_dataset / "order_items.csv")

    order_item_counts: dict[str, int] = {r["order_id"]: 0 for r in orders}
    for oi in order_items:
        order_item_counts[oi["order_id"]] += 1

    # 1. Every generated order has at least one line item
    assert all(c >= 1 for c in order_item_counts.values()), "Found order with 0 line items"
    assert min(order_item_counts.values()) >= 1, "Minimum items per order is less than 1"

    # 2. Total line items equal the sum of per-order item counts
    assert sum(order_item_counts.values()) == len(order_items), (
        f"Sum of per-order counts ({sum(order_item_counts.values())}) != total line items ({len(order_items)})"
    )

    # 3. Mean basket size matches the actual data
    expected_mean = round(sum(order_item_counts.values()) / len(orders), 4)

    # 4. Audit percentages are calculated from actual CSV, not hardcoded
    auditor = DataQualityAuditor(small_dataset)
    audit = auditor.audit_all()
    assert audit["checks_failed"] == 0, f"Audit failed: {audit['errors']}"

    basket_metrics = audit["metrics"]["basket_distribution"]
    assert basket_metrics["zero_item_orders"] == 0
    assert basket_metrics["mean_items_per_order"] == expected_mean

    breakdown = basket_metrics["breakdown"]
    total_breakdown_orders = sum(b["count"] for b in breakdown.values())
    assert total_breakdown_orders == len(orders), "Breakdown counts do not sum to total orders"

    total_breakdown_pct = round(sum(b["percentage"] for b in breakdown.values()), 1)
    assert total_breakdown_pct == 100.0, f"Breakdown percentages sum to {total_breakdown_pct}%, expected 100%"
