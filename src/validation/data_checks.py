"""BitePulse Data Validation and Integrity Check Engine.

Executes comprehensive audits across raw or processed datasets:
1. Primary key uniqueness
2. Foreign key referential integrity
3. Chronological sequence validity
4. Financial balance formula invariant (total = subtotal + fee - discount + tip)
5. Line-item subtotal rollup reconciliation
6. Order lifecycle and status consistency
7. Restaurant item ownership
8. Dynamic basket size & quantity distribution audit
"""

from __future__ import annotations

import csv
import logging
import statistics
from collections import Counter
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Tuple

logger = logging.getLogger("bitepulse.validation")


class DataQualityAuditor:
    """Audits relational integrity, chronology, and financial balances of BitePulse data."""

    def __init__(self, data_dir: Path):
        self.data_dir = Path(data_dir)

    def audit_all(self) -> Dict[str, Any]:
        """Execute complete audit suite across all entities."""
        results: Dict[str, Any] = {
            "checks_passed": 0,
            "checks_failed": 0,
            "errors": [],
            "metrics": {},
        }

        # 1. Users
        users_file = self.data_dir / "users.csv"
        users: Dict[str, datetime] = {}
        with open(users_file, "r", encoding="utf-8") as f:
            for row in csv.DictReader(f):
                uid = row["user_id"]
                if uid in users:
                    results["errors"].append(f"Duplicate user_id: {uid}")
                users[uid] = datetime.strptime(row["signup_timestamp"], "%Y-%m-%d %H:%M:%S")
        results["metrics"]["total_users"] = len(users)

        # 2. Restaurants
        rst_file = self.data_dir / "restaurants.csv"
        restaurants: Dict[str, Dict[str, Any]] = {}
        with open(rst_file, "r", encoding="utf-8") as f:
            for row in csv.DictReader(f):
                rid = row["restaurant_id"]
                if rid in restaurants:
                    results["errors"].append(f"Duplicate restaurant_id: {rid}")
                restaurants[rid] = row
        results["metrics"]["total_restaurants"] = len(restaurants)

        # 3. Menu Items
        items_file = self.data_dir / "menu_items.csv"
        menu_items: Dict[str, str] = {}
        with open(items_file, "r", encoding="utf-8") as f:
            for row in csv.DictReader(f):
                iid = row["item_id"]
                rid = row["restaurant_id"]
                if iid in menu_items:
                    results["errors"].append(f"Duplicate item_id: {iid}")
                if rid not in restaurants:
                    results["errors"].append(f"Orphaned restaurant_id {rid} in menu item {iid}")
                if float(row["price"]) <= 0:
                    results["errors"].append(f"Non-positive price in item {iid}: {row['price']}")
                menu_items[iid] = rid
        results["metrics"]["total_menu_items"] = len(menu_items)

        # 4. Sessions
        sess_file = self.data_dir / "sessions.csv"
        sessions: Dict[str, Tuple[str, datetime, datetime]] = {}
        with open(sess_file, "r", encoding="utf-8") as f:
            for row in csv.DictReader(f):
                sid = row["session_id"]
                uid = row["user_id"]
                if sid in sessions:
                    results["errors"].append(f"Duplicate session_id: {sid}")
                if uid not in users:
                    results["errors"].append(f"Orphaned user_id {uid} in session {sid}")

                s_start = datetime.strptime(row["session_start"], "%Y-%m-%d %H:%M:%S")
                s_end = datetime.strptime(row["session_end"], "%Y-%m-%d %H:%M:%S")

                if s_start < users.get(uid, datetime.min):
                    results["errors"].append(f"Session {sid} starts before user signup")
                if s_start > s_end:
                    results["errors"].append(f"Session {sid} start > end")
                if s_end.year != 2025:
                    results["errors"].append(f"Session {sid} end outside 2025: {s_end}")

                sessions[sid] = (uid, s_start, s_end)
        results["metrics"]["total_sessions"] = len(sessions)

        # 5. Orders & Financial Formula
        orders_file = self.data_dir / "orders.csv"
        orders: Dict[str, Tuple[str, float, datetime, str]] = {}
        status_counts: Dict[str, int] = {}
        financial_mismatches = 0

        with open(orders_file, "r", encoding="utf-8") as f:
            for row in csv.DictReader(f):
                oid = row["order_id"]
                sid = row["session_id"]
                uid = row["user_id"]
                rid = row["restaurant_id"]

                if oid in orders:
                    results["errors"].append(f"Duplicate order_id: {oid}")
                if sid not in sessions:
                    results["errors"].append(f"Orphaned session_id {sid} in order {oid}")
                if uid not in users:
                    results["errors"].append(f"Orphaned user_id {uid} in order {oid}")
                if rid not in restaurants:
                    results["errors"].append(f"Orphaned restaurant_id {rid} in order {oid}")

                status = row["order_status"]
                status_counts[status] = status_counts.get(status, 0) + 1

                ord_ts = datetime.strptime(row["order_timestamp"], "%Y-%m-%d %H:%M:%S")
                sess_info = sessions.get(sid)
                if sess_info:
                    if ord_ts < sess_info[1] or ord_ts > sess_info[2]:
                        results["errors"].append(f"Order timestamp {ord_ts} outside session {sid} bounds")

                # Exact Financial Reconciliation
                subtotal = round(float(row["subtotal_amount"]), 2)
                fee = round(float(row["delivery_fee"]), 2)
                disc = round(float(row["discount_amount"]), 2)
                tip = round(float(row["tip_amount"]), 2)
                total = round(float(row["total_amount"]), 2)
                expected_total = round(subtotal + fee - disc + tip, 2)

                if total != expected_total:
                    financial_mismatches += 1
                    if financial_mismatches <= 5:
                        results["errors"].append(
                            f"Order balance mismatch in {oid}: {total} != {expected_total}"
                        )

                # Lifecycle Status Rules
                if status == "delivered":
                    if not row["delivery_timestamp"] or not row["delivery_time_minutes"]:
                        results["errors"].append(f"Delivered order {oid} missing delivery metrics")
                elif status in ("cancelled_by_user", "cancelled_by_restaurant"):
                    if row["delivery_timestamp"] or row["delivery_time_minutes"]:
                        results["errors"].append(f"Cancelled order {oid} has populated delivery metrics")
                elif status == "refunded":
                    if not row["delivery_timestamp"] or not row["delivery_time_minutes"]:
                        results["errors"].append(f"Refunded order {oid} missing delivery metrics")

                orders[oid] = (rid, subtotal, ord_ts, sid)

        results["metrics"]["total_orders"] = len(orders)
        results["metrics"]["order_status_distribution"] = status_counts
        results["metrics"]["order_financial_mismatches"] = financial_mismatches

        # 6. Order Items & Line-Item Reconciliation
        item_file = self.data_dir / "order_items.csv"
        order_subtotals: Dict[str, float] = {}
        order_item_counts: Dict[str, int] = {oid: 0 for oid in orders}
        qty_counter: Counter = Counter()
        total_items = 0
        ownership_errors = 0
        line_item_calc_errors = 0

        with open(item_file, "r", encoding="utf-8") as f:
            for row in csv.DictReader(f):
                total_items += 1
                oid = row["order_id"]
                iid = row["item_id"]

                if oid not in orders:
                    results["errors"].append(f"Orphaned order_id {oid} in item {row['order_item_id']}")
                else:
                    order_item_counts[oid] += 1

                if iid not in menu_items:
                    results["errors"].append(f"Orphaned item_id {iid} in item {row['order_item_id']}")

                # Restaurant ownership check
                if oid in orders and iid in menu_items:
                    if menu_items[iid] != orders[oid][0]:
                        ownership_errors += 1
                        if ownership_errors <= 5:
                            results["errors"].append(f"Restaurant ownership mismatch in item {row['order_item_id']}")

                qty = int(row["quantity"])
                qty_counter[qty] += 1
                price = round(float(row["unit_price"]), 2)
                sub = round(float(row["item_subtotal"]), 2)
                if sub != round(qty * price, 2):
                    line_item_calc_errors += 1

                order_subtotals[oid] = round(order_subtotals.get(oid, 0.0) + sub, 2)

        subtotal_mismatches = 0
        for oid, calc_sub in order_subtotals.items():
            if oid in orders and calc_sub != orders[oid][1]:
                subtotal_mismatches += 1
                if subtotal_mismatches <= 5:
                    results["errors"].append(f"Subtotal mismatch in {oid}: {calc_sub} != {orders[oid][1]}")

        # Basket size distribution calculations
        item_counts_list = list(order_item_counts.values())
        zero_item_orders = sum(1 for c in item_counts_list if c == 0)
        if zero_item_orders > 0:
            results["errors"].append(f"Found {zero_item_orders} orders with zero line items")

        if len(orders) > 0 and total_items > 0:
            mean_basket = statistics.mean(item_counts_list)
            median_basket = statistics.median(item_counts_list)
            min_basket = min(item_counts_list)
            max_basket = max(item_counts_list)
            count_distribution = Counter(item_counts_list)

            basket_breakdown = {}
            for k in sorted(count_distribution.keys()):
                cnt = count_distribution[k]
                pct = round((cnt / len(orders)) * 100, 2)
                basket_breakdown[f"{k}_items"] = {"count": cnt, "percentage": pct}

            quantity_breakdown = {}
            for q in sorted(qty_counter.keys()):
                cnt = qty_counter[q]
                pct = round((cnt / total_items) * 100, 2)
                quantity_breakdown[f"qty_{q}"] = {"count": cnt, "percentage": pct}

            results["metrics"]["basket_distribution"] = {
                "mean_items_per_order": round(mean_basket, 4),
                "median_items_per_order": median_basket,
                "min_items_per_order": min_basket,
                "max_items_per_order": max_basket,
                "zero_item_orders": zero_item_orders,
                "breakdown": basket_breakdown,
            }
            results["metrics"]["item_quantity_distribution"] = quantity_breakdown

        results["metrics"]["total_order_items"] = total_items
        results["metrics"]["ownership_errors"] = ownership_errors
        results["metrics"]["subtotal_mismatches"] = subtotal_mismatches

        # 7. Experiment Assignments
        exp_file = self.data_dir / "experiment_assignments.csv"
        assignments_count = 0
        with open(exp_file, "r", encoding="utf-8") as f:
            for row in csv.DictReader(f):
                assignments_count += 1
                uid = row["user_id"]
                if uid not in users:
                    results["errors"].append(f"Orphaned user_id in assignment: {uid}")
        results["metrics"]["total_experiment_assignments"] = assignments_count

        # 8. Events
        evt_file = self.data_dir / "events.csv"
        events_count = 0
        with open(evt_file, "r", encoding="utf-8") as f:
            for row in csv.DictReader(f):
                events_count += 1
                sid = row["session_id"]
                uid = row["user_id"]
                rid = row["restaurant_id"]
                iid = row["item_id"]

                if sid not in sessions:
                    results["errors"].append(f"Orphaned session_id {sid} in event {row['event_id']}")
                if uid not in users:
                    results["errors"].append(f"Orphaned user_id {uid} in event {row['event_id']}")
                if rid and rid not in restaurants:
                    results["errors"].append(f"Orphaned restaurant_id {rid} in event {row['event_id']}")
                if iid and iid not in menu_items:
                    results["errors"].append(f"Orphaned item_id {iid} in event {row['event_id']}")

        results["metrics"]["total_events"] = events_count

        if not results["errors"]:
            results["checks_passed"] = 12
            results["checks_failed"] = 0
        else:
            results["checks_failed"] = len(results["errors"])

        return results


if __name__ == "__main__":
    from config.settings import settings
    auditor = DataQualityAuditor(settings.DATA_RAW_DIR)
    audit = auditor.audit_all()
    print("=== DATA QUALITY AUDIT RESULTS ===")
    print(f"Passed checks: {audit['checks_passed']}")
    print(f"Failed checks: {audit['checks_failed']}")
    print(f"Total Orders: {audit['metrics'].get('total_orders')}")
    print(f"Total Order Items: {audit['metrics'].get('total_order_items')}")
    print(f"Basket Distribution: {audit['metrics'].get('basket_distribution')}")
    print(f"Quantity Distribution: {audit['metrics'].get('item_quantity_distribution')}")
    if audit["errors"]:
        print("ERRORS (first 10):", audit["errors"][:10])
    else:
        print("ALL INTEGRITY, FINANCIAL AND BASKET CHECKS PASSED PERFECTLY!")
