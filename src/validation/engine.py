"""Core Data Quality & Integrity Validation Engine for BitePulse.

Validates raw and processed layers independently across four core categories:
1. Structural integrity (schemas, keys, foreign keys, domains, ID formats)
2. Temporal integrity (timestamps, chronology, session bounds, lifecycle status)
3. Financial integrity (order total, line items subtotal, subtotal rollup, bounds)
4. Product analytics readiness (funnel linkage, restaurant ownership, A/B experiments)

Implements streaming validation for events to ensure low memory footprint (< 100MB).
"""

from __future__ import annotations

import csv
import re
import time
from datetime import datetime
from pathlib import Path
from typing import Any, Callable, Dict, Generator, List, Optional, Set, Tuple

from src.validation.models import (
    CheckCategory,
    CheckResult,
    CheckSeverity,
    CheckStatus,
    QualityReport,
)

# Reference Domains
CITIES = {"Bengaluru", "Mumbai", "Delhi NCR", "Hyderabad", "Chennai", "Kolkata", "Pune"}
CHANNELS = {"Organic", "Google Search", "Instagram Ads", "Referral", "YouTube Promo", "Partner Affiliate"}
DEVICES = {"Android", "iOS", "Web"}
PLATFORMS = {"Android", "iOS", "Web"}
CUISINES = {
    "North Indian", "Biryani", "South Indian", "Chinese", "Fast Food & Burgers",
    "Pizza & Italian", "Desserts & Bakery", "Healthy & Salads", "Mughlai"
}
PRICING_TIERS = {"$", "$$", "$$$"}
ITEM_CATEGORIES = {"Mains", "Appetizers", "Beverages", "Desserts"}
REFERRER_MEDIUMS = {
    "Direct", "Push Notification", "Organic Search", "Social Media Ad",
    "Promotional SMS", "Email"
}
ORDER_STATUSES = {"delivered", "cancelled_by_user", "cancelled_by_restaurant", "refunded"}
PAYMENT_METHODS = {"UPI", "Credit Card", "Debit Card", "Digital Wallet", "Cash on Delivery"}
EVENT_TYPES = {
    "app_open", "search_restaurant", "view_restaurant", "view_menu_item",
    "add_to_cart", "remove_from_cart", "initiate_checkout", "apply_coupon", "order_confirmed"
}
SCREEN_NAMES = {"Home", "Search", "RestaurantPage", "Cart", "Checkout", "OrderTracking"}
EXPERIMENT_IDS = {"EXP_CHECKOUT_ONE_CLICK", "EXP_DYNAMIC_DELIVERY_FEE"}
EXPERIMENT_VARIANTS = {"control", "treatment"}

ID_PATTERNS = {
    "users": re.compile(r"^USR-\d{6}$"),
    "restaurants": re.compile(r"^RST-\d{5}$"),
    "menu_items": re.compile(r"^ITM-\d{6}$"),
    "sessions": re.compile(r"^SES-\d{6}$"),
    "orders": re.compile(r"^ORD-\d{6}$"),
    "order_items": re.compile(r"^ORI-\d{7}$"),
    "events": re.compile(r"^EVT-\d{8}$"),
    "experiment_assignments": re.compile(r"^EXP-\d{6}$"),
}

RAW_REQUIRED_COLUMNS = {
    "users": ["user_id", "signup_timestamp", "acquisition_channel", "city", "device_family"],
    "restaurants": ["restaurant_id", "restaurant_name", "city", "cuisine_type", "pricing_tier", "commission_rate", "average_rating", "is_active"],
    "menu_items": ["item_id", "restaurant_id", "item_name", "item_category", "price", "is_vegetarian"],
    "sessions": ["session_id", "user_id", "session_start", "session_end", "duration_seconds", "platform", "referrer_medium", "is_bounce"],
    "orders": ["order_id", "session_id", "user_id", "restaurant_id", "order_timestamp", "delivery_timestamp", "order_status", "subtotal_amount", "delivery_fee", "discount_amount", "tip_amount", "total_amount", "payment_method", "delivery_time_minutes"],
    "order_items": ["order_item_id", "order_id", "item_id", "quantity", "unit_price", "item_subtotal"],
    "events": ["event_id", "session_id", "user_id", "event_timestamp", "event_type", "screen_name", "restaurant_id", "item_id"],
    "experiment_assignments": ["assignment_id", "user_id", "experiment_id", "experiment_name", "variant", "assigned_at"],
}

PROCESSED_REQUIRED_COLUMNS = {
    "users": RAW_REQUIRED_COLUMNS["users"] + ["signup_date", "signup_cohort_month"],
    "restaurants": RAW_REQUIRED_COLUMNS["restaurants"],
    "menu_items": RAW_REQUIRED_COLUMNS["menu_items"],
    "sessions": RAW_REQUIRED_COLUMNS["sessions"] + ["session_date", "session_hour"],
    "orders": RAW_REQUIRED_COLUMNS["orders"] + ["order_date", "order_month", "order_hour", "is_delivered", "is_cancelled", "is_refunded", "platform_commission"],
    "order_items": RAW_REQUIRED_COLUMNS["order_items"],
    "events": RAW_REQUIRED_COLUMNS["events"] + ["event_date"],
    "experiment_assignments": RAW_REQUIRED_COLUMNS["experiment_assignments"] + ["assigned_date"],
}


def _parse_ts(val: Optional[str]) -> Optional[datetime]:
    if not val:
        return None
    val_str = str(val).strip()
    if not val_str or val_str.lower() in ("null", "none", "nan"):
        return None
    if len(val_str) == 19:
        try:
            return datetime.strptime(val_str, "%Y-%m-%d %H:%M:%S")
        except ValueError:
            pass
    # Also handle ISO strings if present
    try:
        return datetime.fromisoformat(val_str)
    except Exception:
        return None


def _to_float(val: Any) -> Optional[float]:
    if val is None:
        return None
    try:
        return float(val)
    except (ValueError, TypeError):
        return None


def _to_int(val: Any) -> Optional[int]:
    if val is None:
        return None
    try:
        return int(val)
    except (ValueError, TypeError):
        return None


def _to_bool(val: Any) -> Optional[bool]:
    if isinstance(val, bool):
        return val
    if val is None:
        return None
    s = str(val).strip().lower()
    if s in ("true", "1", "t", "yes"):
        return True
    if s in ("false", "0", "f", "no"):
        return False
    return None


class DataQualityEngine:
    """Executes systematic, independent data quality audits on BitePulse datasets."""

    def __init__(
        self,
        data_dir: Path,
        layer: Optional[str] = None,
        raw_dir: Optional[Path] = None,
        use_parquet: bool = False,
    ):
        self.data_dir = Path(data_dir)
        self.raw_dir = Path(raw_dir) if raw_dir else None
        self.use_parquet = use_parquet
        # Auto-detect layer if not supplied
        if layer:
            self.layer = layer.lower()
        else:
            self.layer = "processed" if "processed" in str(self.data_dir).lower() else "raw"

        self.checks: List[CheckResult] = []
        self.metrics: Dict[str, Any] = {}

    def _read_table(self, table_name: str) -> List[Dict[str, Any]]:
        """Read non-events table into memory as list of dicts."""
        parquet_file = self.data_dir / f"{table_name}.parquet"
        csv_file = self.data_dir / f"{table_name}.csv"

        if self.use_parquet and parquet_file.exists():
            import pandas as pd
            df = pd.read_parquet(parquet_file)
            return df.to_dict(orient="records")

        if csv_file.exists():
            with open(csv_file, "r", encoding="utf-8") as f:
                reader = csv.DictReader(f)
                return list(reader)

        raise FileNotFoundError(f"Neither {table_name}.csv nor {table_name}.parquet found in {self.data_dir}")

    def _stream_events(self) -> Generator[Dict[str, Any], None, None]:
        """Stream events row-by-row to conserve memory."""
        parquet_file = self.data_dir / "events.parquet"
        csv_file = self.data_dir / "events.csv"

        if self.use_parquet and parquet_file.exists():
            import pyarrow.parquet as pq
            parquet_table = pq.ParquetFile(parquet_file)
            for batch in parquet_table.iter_batches(batch_size=50000):
                pydict = batch.to_pydict()
                keys = list(pydict.keys())
                num_rows = len(pydict[keys[0]])
                for i in range(num_rows):
                    yield {k: pydict[k][i] for k in keys}
            return

        if csv_file.exists():
            with open(csv_file, "r", encoding="utf-8") as f:
                reader = csv.DictReader(f)
                for row in reader:
                    yield row
            return

        raise FileNotFoundError(f"Neither events.csv nor events.parquet found in {self.data_dir}")

    def _add_check(
        self,
        check_id: str,
        check_name: str,
        category: CheckCategory,
        table: str,
        records_checked: int,
        failures: List[str],
        severity: CheckSeverity = CheckSeverity.HARD,
        runtime: float = 0.0,
    ) -> CheckResult:
        fail_count = len(failures)
        if fail_count == 0:
            status = CheckStatus.PASS.value
        else:
            status = CheckStatus.WARN.value if severity == CheckSeverity.WARNING else CheckStatus.FAIL.value

        res = CheckResult(
            check_id=check_id,
            check_name=check_name,
            category=category.value,
            table=table,
            status=status,
            severity=severity.value,
            records_checked=records_checked,
            failure_count=fail_count,
            details=failures,
            runtime_seconds=runtime,
        )
        self.checks.append(res)
        return res

    def run_all_checks(self) -> QualityReport:
        """Execute complete suite of data quality checks across all four categories."""
        start_time = time.time()
        self.checks = []
        self.metrics = {}

        # -------------------------------------------------------------
        # STEP 1: Load Dimension & Fact Tables (excluding events)
        # -------------------------------------------------------------
        t0 = time.time()
        users_raw = self._read_table("users")
        restaurants_raw = self._read_table("restaurants")
        menu_items_raw = self._read_table("menu_items")
        sessions_raw = self._read_table("sessions")
        orders_raw = self._read_table("orders")
        order_items_raw = self._read_table("order_items")
        assignments_raw = self._read_table("experiment_assignments")

        # -------------------------------------------------------------
        # CATEGORY 1: Structural Integrity
        # -------------------------------------------------------------
        expected_cols = PROCESSED_REQUIRED_COLUMNS if self.layer == "processed" else RAW_REQUIRED_COLUMNS

        # STR-01: Required Columns
        tables_to_check = {
            "users": users_raw,
            "restaurants": restaurants_raw,
            "menu_items": menu_items_raw,
            "sessions": sessions_raw,
            "orders": orders_raw,
            "order_items": order_items_raw,
            "experiment_assignments": assignments_raw,
        }

        for tbl, data in tables_to_check.items():
            req = expected_cols[tbl]
            if not data:
                self._add_check(
                    f"STR-01-{tbl}", f"Required Columns: {tbl}",
                    CheckCategory.STRUCTURAL, tbl, 0, [f"Table {tbl} is empty or unreadable"]
                )
                continue
            actual_cols = set(data[0].keys())
            missing = [c for c in req if c not in actual_cols]
            failures = [f"Missing required column: '{c}'" for c in missing]
            self._add_check(
                f"STR-01-{tbl}", f"Required Columns: {tbl}",
                CheckCategory.STRUCTURAL, tbl, len(req), failures
            )

        # Check STR-01 for events table
        events_csv = self.data_dir / "events.csv"
        events_parquet = self.data_dir / "events.parquet"
        events_cols = None
        if self.use_parquet and events_parquet.exists():
            import pyarrow.parquet as pq
            events_cols = set(pq.ParquetFile(events_parquet).schema.names)
        elif events_csv.exists():
            with open(events_csv, "r", encoding="utf-8") as f:
                reader = csv.reader(f)
                try:
                    events_cols = set(next(reader))
                except StopIteration:
                    events_cols = set()

        if events_cols is not None:
            req_evt = expected_cols["events"]
            missing_evt = [c for c in req_evt if c not in events_cols]
            failures_evt = [f"Missing required column in events: '{c}'" for c in missing_evt]
            self._add_check(
                "STR-01-events", "Required Columns: events",
                CheckCategory.STRUCTURAL, "events", len(req_evt), failures_evt
            )

        # STR-01B: Non-Key Required Fields & Expected Data Types
        type_and_null_fails = []
        for r in restaurants_raw:
            rid = r.get("restaurant_id")
            if not r.get("restaurant_name") or str(r.get("restaurant_name")).strip() == "":
                type_and_null_fails.append(f"Restaurant {rid} missing restaurant_name")
            comm = _to_float(r.get("commission_rate"))
            if comm is None or not (0.10 <= comm <= 0.35):
                type_and_null_fails.append(f"Restaurant {rid} invalid commission_rate type/bounds: {r.get('commission_rate')}")
            rating = _to_float(r.get("average_rating"))
            if rating is None or not (1.0 <= rating <= 5.0):
                type_and_null_fails.append(f"Restaurant {rid} invalid average_rating type/bounds: {r.get('average_rating')}")
            if _to_bool(r.get("is_active")) is None:
                type_and_null_fails.append(f"Restaurant {rid} invalid is_active boolean type: {r.get('is_active')}")

        for r in menu_items_raw:
            iid = r.get("item_id")
            if not r.get("item_name") or str(r.get("item_name")).strip() == "":
                type_and_null_fails.append(f"Menu item {iid} missing item_name")
            if _to_bool(r.get("is_vegetarian")) is None:
                type_and_null_fails.append(f"Menu item {iid} invalid is_vegetarian boolean type: {r.get('is_vegetarian')}")

        for r in sessions_raw:
            sid = r.get("session_id")
            dur = _to_int(r.get("duration_seconds"))
            if dur is None or dur < 0:
                type_and_null_fails.append(f"Session {sid} invalid duration_seconds integer: {r.get('duration_seconds')}")
            if _to_bool(r.get("is_bounce")) is None:
                type_and_null_fails.append(f"Session {sid} invalid is_bounce boolean type: {r.get('is_bounce')}")

        for r in assignments_raw:
            aid = r.get("assignment_id")
            if not r.get("experiment_name") or str(r.get("experiment_name")).strip() == "":
                type_and_null_fails.append(f"Assignment {aid} missing experiment_name")

        self._add_check(
            "STR-01B-types-and-nulls", "Data Types & Non-Nullability: non-key required fields",
            CheckCategory.STRUCTURAL, "multiple", len(restaurants_raw) + len(menu_items_raw) + len(sessions_raw) + len(assignments_raw), type_and_null_fails
        )

        # STR-02: Primary Key Uniqueness & Non-Nullability
        pk_definitions = {
            "users": ("user_id", users_raw),
            "restaurants": ("restaurant_id", restaurants_raw),
            "menu_items": ("item_id", menu_items_raw),
            "sessions": ("session_id", sessions_raw),
            "orders": ("order_id", orders_raw),
            "order_items": ("order_item_id", order_items_raw),
            "experiment_assignments": ("assignment_id", assignments_raw),
        }

        user_ids: Set[str] = set()
        restaurant_ids: Set[str] = set()
        item_ids: Set[str] = set()
        session_ids: Set[str] = set()
        order_ids: Set[str] = set()

        for tbl, (pk_col, data) in pk_definitions.items():
            seen = set()
            failures = []
            for idx, r in enumerate(data):
                val = r.get(pk_col)
                if not val or str(val).strip() == "":
                    failures.append(f"Row {idx}: Primary key '{pk_col}' is null or blank")
                elif val in seen:
                    failures.append(f"Row {idx}: Duplicate primary key value '{val}'")
                else:
                    seen.add(val)

            if tbl == "users":
                user_ids = seen
            elif tbl == "restaurants":
                restaurant_ids = seen
            elif tbl == "menu_items":
                item_ids = seen
            elif tbl == "sessions":
                session_ids = seen
            elif tbl == "orders":
                order_ids = seen

            self._add_check(
                f"STR-02-{tbl}", f"Primary Key Uniqueness: {tbl}.{pk_col}",
                CheckCategory.STRUCTURAL, tbl, len(data), failures
            )

        # STR-03: Foreign Key Referential Integrity
        # 1. menu_items.restaurant_id -> restaurants
        item_fk_fails = []
        for r in menu_items_raw:
            rid = r.get("restaurant_id")
            if rid not in restaurant_ids:
                item_fk_fails.append(f"Item {r.get('item_id')} references missing restaurant '{rid}'")
        self._add_check(
            "STR-03-menu_items-restaurant", "Foreign Key Integrity: menu_items.restaurant_id",
            CheckCategory.STRUCTURAL, "menu_items", len(menu_items_raw), item_fk_fails
        )

        # 2. sessions.user_id -> users
        sess_fk_fails = []
        for r in sessions_raw:
            uid = r.get("user_id")
            if uid not in user_ids:
                sess_fk_fails.append(f"Session {r.get('session_id')} references missing user '{uid}'")
        self._add_check(
            "STR-03-sessions-user", "Foreign Key Integrity: sessions.user_id",
            CheckCategory.STRUCTURAL, "sessions", len(sessions_raw), sess_fk_fails
        )

        # 3. orders -> sessions, users, restaurants
        ord_fk_fails = []
        for r in orders_raw:
            oid = r.get("order_id")
            if r.get("session_id") not in session_ids:
                ord_fk_fails.append(f"Order {oid} references missing session '{r.get('session_id')}'")
            if r.get("user_id") not in user_ids:
                ord_fk_fails.append(f"Order {oid} references missing user '{r.get('user_id')}'")
            if r.get("restaurant_id") not in restaurant_ids:
                ord_fk_fails.append(f"Order {oid} references missing restaurant '{r.get('restaurant_id')}'")
        self._add_check(
            "STR-03-orders-fk", "Foreign Key Integrity: orders -> sessions, users, restaurants",
            CheckCategory.STRUCTURAL, "orders", len(orders_raw), ord_fk_fails
        )

        # 4. order_items -> orders, menu_items
        ori_fk_fails = []
        for r in order_items_raw:
            ori_id = r.get("order_item_id")
            if r.get("order_id") not in order_ids:
                ori_fk_fails.append(f"Order item {ori_id} references missing order '{r.get('order_id')}'")
            if r.get("item_id") not in item_ids:
                ori_fk_fails.append(f"Order item {ori_id} references missing item '{r.get('item_id')}'")
        self._add_check(
            "STR-03-order_items-fk", "Foreign Key Integrity: order_items -> orders, menu_items",
            CheckCategory.STRUCTURAL, "order_items", len(order_items_raw), ori_fk_fails
        )

        # 5. experiment_assignments.user_id -> users
        exp_fk_fails = []
        for r in assignments_raw:
            uid = r.get("user_id")
            if uid not in user_ids:
                exp_fk_fails.append(f"Assignment {r.get('assignment_id')} references missing user '{uid}'")
        self._add_check(
            "STR-03-experiment-user", "Foreign Key Integrity: experiment_assignments.user_id",
            CheckCategory.STRUCTURAL, "experiment_assignments", len(assignments_raw), exp_fk_fails
        )

        # STR-04: Categorical Domains
        cat_checks = [
            ("users", "city", users_raw, CITIES),
            ("users", "acquisition_channel", users_raw, CHANNELS),
            ("users", "device_family", users_raw, DEVICES),
            ("restaurants", "city", restaurants_raw, CITIES),
            ("restaurants", "cuisine_type", restaurants_raw, CUISINES),
            ("restaurants", "pricing_tier", restaurants_raw, PRICING_TIERS),
            ("menu_items", "item_category", menu_items_raw, ITEM_CATEGORIES),
            ("sessions", "platform", sessions_raw, PLATFORMS),
            ("sessions", "referrer_medium", sessions_raw, REFERRER_MEDIUMS),
            ("orders", "order_status", orders_raw, ORDER_STATUSES),
            ("orders", "payment_method", orders_raw, PAYMENT_METHODS),
            ("experiment_assignments", "experiment_id", assignments_raw, EXPERIMENT_IDS),
            ("experiment_assignments", "variant", assignments_raw, EXPERIMENT_VARIANTS),
        ]

        for tbl, col, dataset, valid_set in cat_checks:
            fails = []
            for r in dataset:
                val = r.get(col)
                if val not in valid_set:
                    fails.append(f"Invalid value '{val}' in {tbl}.{col} (row ID: {list(r.values())[0]})")
            self._add_check(
                f"STR-04-{tbl}-{col}", f"Categorical Domain: {tbl}.{col}",
                CheckCategory.STRUCTURAL, tbl, len(dataset), fails
            )

        # STR-05: Identifier Format Regex
        for tbl, (pk_col, data) in pk_definitions.items():
            pattern = ID_PATTERNS[tbl]
            fails = []
            for r in data:
                val = str(r.get(pk_col) or "")
                if not pattern.match(val):
                    fails.append(f"Identifier '{val}' in {tbl} does not match expected format {pattern.pattern}")
            self._add_check(
                f"STR-05-{tbl}-format", f"Identifier Format: {tbl}.{pk_col}",
                CheckCategory.STRUCTURAL, tbl, len(data), fails
            )

        # -------------------------------------------------------------
        # CATEGORY 2: Temporal Integrity
        # -------------------------------------------------------------
        # Pre-index dates for chronology validations
        user_signups: Dict[str, datetime] = {}
        for r in users_raw:
            ts = _parse_ts(r.get("signup_timestamp"))
            if ts:
                user_signups[r.get("user_id")] = ts

        # TMP-01: User Signup Timestamps & Bounds
        user_ts_fails = []
        for r in users_raw:
            uid = r.get("user_id")
            ts = user_signups.get(uid)
            if not ts:
                user_ts_fails.append(f"User {uid} has invalid signup_timestamp: '{r.get('signup_timestamp')}'")
            elif ts.year != 2025:
                user_ts_fails.append(f"User {uid} signup outside 2025: {ts}")
            elif ts > datetime(2025, 12, 31, 18, 0, 0):
                user_ts_fails.append(f"User {uid} signup exceeds year-end registration cap: {ts}")
        self._add_check(
            "TMP-01-users", "Timestamp Bounds: users.signup_timestamp (2025 <= 18:00:00)",
            CheckCategory.TEMPORAL, "users", len(users_raw), user_ts_fails
        )

        # TMP-02: Session Chronology & Bounds
        session_info: Dict[str, Tuple[str, datetime, datetime]] = {}
        sess_chrono_fails = []
        for r in sessions_raw:
            sid = r.get("session_id")
            uid = r.get("user_id")
            s_start = _parse_ts(r.get("session_start"))
            s_end = _parse_ts(r.get("session_end"))

            if not s_start or not s_end:
                sess_chrono_fails.append(f"Session {sid} has unparseable timestamps: start={r.get('session_start')}, end={r.get('session_end')}")
                continue

            if s_start.year != 2025 or s_end.year != 2025:
                sess_chrono_fails.append(f"Session {sid} falls outside 2025: [{s_start} - {s_end}]")
            if s_start > s_end:
                sess_chrono_fails.append(f"Session {sid} start exceeds end: [{s_start} > {s_end}]")

            u_signup = user_signups.get(uid)
            if u_signup and s_start < u_signup:
                sess_chrono_fails.append(f"Session {sid} starts ({s_start}) before user {uid} signup ({u_signup})")

            # Duration reconciliation
            dur = _to_int(r.get("duration_seconds"))
            calc_dur = int((s_end - s_start).total_seconds())
            if dur is not None and dur != calc_dur:
                sess_chrono_fails.append(f"Session {sid} duration_seconds mismatch: recorded {dur} != calculated {calc_dur}")

            session_info[sid] = (uid, s_start, s_end)

        self._add_check(
            "TMP-02-sessions", "Chronology: sessions (start <= end, >= signup, duration match)",
            CheckCategory.TEMPORAL, "sessions", len(sessions_raw), sess_chrono_fails
        )

        # TMP-03: Order Lifecycle Chronology & Rules
        order_info: Dict[str, Tuple[datetime, str, str]] = {}
        ord_chrono_fails = []
        for r in orders_raw:
            oid = r.get("order_id")
            sid = r.get("session_id")
            status = r.get("order_status")
            o_ts = _parse_ts(r.get("order_timestamp"))
            d_ts = _parse_ts(r.get("delivery_timestamp"))
            d_mins = _to_int(r.get("delivery_time_minutes"))

            if not o_ts:
                ord_chrono_fails.append(f"Order {oid} has invalid order_timestamp: '{r.get('order_timestamp')}'")
                continue

            order_info[oid] = (o_ts, status, sid)

            s_info = session_info.get(sid)
            if s_info:
                if o_ts < s_info[1] or o_ts > s_info[2]:
                    ord_chrono_fails.append(f"Order {oid} timestamp {o_ts} outside session {sid} [{s_info[1]} - {s_info[2]}]")

            if status == "delivered":
                if not d_ts:
                    ord_chrono_fails.append(f"Delivered order {oid} missing delivery_timestamp")
                elif d_ts <= o_ts:
                    ord_chrono_fails.append(f"Delivered order {oid} delivery_timestamp <= order_timestamp")
                if not d_mins or d_mins <= 0:
                    ord_chrono_fails.append(f"Delivered order {oid} delivery_time_minutes <= 0")
                elif d_ts and d_mins != round((d_ts - o_ts).total_seconds() / 60):
                    ord_chrono_fails.append(f"Delivered order {oid} delivery_time_minutes mismatch with timestamps")

            elif status in ("cancelled_by_user", "cancelled_by_restaurant"):
                if d_ts is not None or (r.get("delivery_timestamp") and str(r.get("delivery_timestamp")).strip() != ""):
                    ord_chrono_fails.append(f"Cancelled order {oid} has populated delivery_timestamp: {r.get('delivery_timestamp')}")
                if d_mins is not None or (r.get("delivery_time_minutes") and str(r.get("delivery_time_minutes")).strip() != ""):
                    ord_chrono_fails.append(f"Cancelled order {oid} has populated delivery_time_minutes: {r.get('delivery_time_minutes')}")

            elif status == "refunded":
                if not d_ts:
                    ord_chrono_fails.append(f"Refunded order {oid} missing delivery_timestamp")
                elif d_ts <= o_ts:
                    ord_chrono_fails.append(f"Refunded order {oid} delivery_timestamp <= order_timestamp")
                if not d_mins or d_mins <= 0:
                    ord_chrono_fails.append(f"Refunded order {oid} delivery_time_minutes <= 0")

        self._add_check(
            "TMP-03-orders", "Order Lifecycle Consistency & Delivery Status Rules",
            CheckCategory.TEMPORAL, "orders", len(orders_raw), ord_chrono_fails
        )

        # TMP-04: Processed Derived Date Fields (if processed layer)
        if self.layer == "processed":
            derived_fails = []
            for r in users_raw:
                ts_str = str(r.get("signup_timestamp"))
                if r.get("signup_date") != ts_str[:10]:
                    derived_fails.append(f"User {r.get('user_id')} signup_date mismatch")
                if r.get("signup_cohort_month") != ts_str[:7]:
                    derived_fails.append(f"User {r.get('user_id')} signup_cohort_month mismatch")

            for r in sessions_raw:
                ts_str = str(r.get("session_start"))
                if r.get("session_date") != ts_str[:10]:
                    derived_fails.append(f"Session {r.get('session_id')} session_date mismatch")
                if _to_int(r.get("session_hour")) != int(ts_str[11:13]):
                    derived_fails.append(f"Session {r.get('session_id')} session_hour mismatch")

            for r in orders_raw:
                ts_str = str(r.get("order_timestamp"))
                st = str(r.get("order_status"))
                if r.get("order_date") != ts_str[:10]:
                    derived_fails.append(f"Order {r.get('order_id')} order_date mismatch")
                if r.get("order_month") != ts_str[:7]:
                    derived_fails.append(f"Order {r.get('order_id')} order_month mismatch")
                if _to_int(r.get("order_hour")) != int(ts_str[11:13]):
                    derived_fails.append(f"Order {r.get('order_id')} order_hour mismatch")
                if _to_bool(r.get("is_delivered")) != (st == "delivered"):
                    derived_fails.append(f"Order {r.get('order_id')} is_delivered mismatch")
                if _to_bool(r.get("is_cancelled")) != (st in ("cancelled_by_user", "cancelled_by_restaurant")):
                    derived_fails.append(f"Order {r.get('order_id')} is_cancelled mismatch")
                if _to_bool(r.get("is_refunded")) != (st == "refunded"):
                    derived_fails.append(f"Order {r.get('order_id')} is_refunded mismatch")

            self._add_check(
                "TMP-04-derived-fields", "Derived Date, Hour, and Boolean Flags Accuracy",
                CheckCategory.TEMPORAL, "processed_layer", len(users_raw) + len(sessions_raw) + len(orders_raw), derived_fails
            )

        # -------------------------------------------------------------
        # CATEGORY 3: Financial Integrity
        # -------------------------------------------------------------
        # FIN-01: Order Total Formula Invariant: total = subtotal + fee - discount + tip
        order_totals_fails = []
        for r in orders_raw:
            oid = r.get("order_id")
            sub = _to_float(r.get("subtotal_amount"))
            fee = _to_float(r.get("delivery_fee"))
            disc = _to_float(r.get("discount_amount"))
            tip = _to_float(r.get("tip_amount"))
            tot = _to_float(r.get("total_amount"))

            if any(v is None for v in (sub, fee, disc, tip, tot)):
                order_totals_fails.append(f"Order {oid} has non-numeric financial fields")
                continue

            calc_tot = round(sub + fee - disc + tip, 2)
            if tot != calc_tot:
                order_totals_fails.append(f"Order {oid} balance mismatch: total {tot} != {calc_tot} (sub={sub}, fee={fee}, disc={disc}, tip={tip})")

        self._add_check(
            "FIN-01-order-total", "Formula Invariant: total_amount = subtotal + fee - discount + tip",
            CheckCategory.FINANCIAL, "orders", len(orders_raw), order_totals_fails
        )

        # FIN-02: Line Item Subtotal Formula: item_subtotal = quantity * unit_price
        item_subtotal_fails = []
        for r in order_items_raw:
            ori_id = r.get("order_item_id")
            qty = _to_int(r.get("quantity"))
            price = _to_float(r.get("unit_price"))
            sub = _to_float(r.get("item_subtotal"))

            if qty is None or price is None or sub is None:
                item_subtotal_fails.append(f"Order item {ori_id} has invalid numeric values")
                continue

            calc_sub = round(qty * price, 2)
            if sub != calc_sub:
                item_subtotal_fails.append(f"Order item {ori_id} calculation error: subtotal {sub} != {qty} * {price} ({calc_sub})")

        self._add_check(
            "FIN-02-line-item-subtotal", "Formula Invariant: item_subtotal = quantity * unit_price",
            CheckCategory.FINANCIAL, "order_items", len(order_items_raw), item_subtotal_fails
        )

        # FIN-03: Order Subtotal Rollup Reconciliation
        order_items_rollup: Dict[str, float] = {}
        for r in order_items_raw:
            oid = r.get("order_id")
            sub = _to_float(r.get("item_subtotal")) or 0.0
            order_items_rollup[oid] = round(order_items_rollup.get(oid, 0.0) + sub, 2)

        rollup_fails = []
        for r in orders_raw:
            oid = r.get("order_id")
            sub = _to_float(r.get("subtotal_amount")) or 0.0
            calc_rollup = order_items_rollup.get(oid, 0.0)
            if oid not in order_items_rollup:
                rollup_fails.append(f"Order {oid} has zero associated line items")
            elif sub != calc_rollup:
                rollup_fails.append(f"Order {oid} subtotal {sub} != line items rollup {calc_rollup}")

        self._add_check(
            "FIN-03-subtotal-rollup", "Rollup Reconciliation: orders.subtotal_amount = sum(line_item_subtotals)",
            CheckCategory.FINANCIAL, "orders", len(orders_raw), rollup_fails
        )

        # FIN-04: Monetary & Quantity Bounds
        monetary_bound_fails = []
        for r in orders_raw:
            oid = r.get("order_id")
            sub = _to_float(r.get("subtotal_amount")) or 0.0
            tot = _to_float(r.get("total_amount")) or 0.0
            disc = _to_float(r.get("discount_amount")) or 0.0
            fee = _to_float(r.get("delivery_fee")) or 0.0
            tip = _to_float(r.get("tip_amount")) or 0.0

            if tot <= 0:
                monetary_bound_fails.append(f"Order {oid} total_amount <= 0: {tot}")
            if sub <= 0:
                monetary_bound_fails.append(f"Order {oid} subtotal_amount <= 0: {sub}")
            if fee < 0 or fee not in (0.0, 29.0, 39.0, 49.0):
                monetary_bound_fails.append(f"Order {oid} invalid delivery_fee: {fee}")
            if disc < 0:
                monetary_bound_fails.append(f"Order {oid} negative discount: {disc}")
            if disc >= sub:
                monetary_bound_fails.append(f"Order {oid} discount {disc} >= subtotal {sub}")
            if tip < 0:
                monetary_bound_fails.append(f"Order {oid} negative tip: {tip}")

        for r in menu_items_raw:
            iid = r.get("item_id")
            price = _to_float(r.get("price")) or 0.0
            if price <= 0:
                monetary_bound_fails.append(f"Menu item {iid} price <= 0: {price}")

        for r in order_items_raw:
            ori_id = r.get("order_item_id")
            qty = _to_int(r.get("quantity")) or 0
            price = _to_float(r.get("unit_price")) or 0.0
            if qty < 1:
                monetary_bound_fails.append(f"Order item {ori_id} quantity < 1: {qty}")
            if price <= 0:
                monetary_bound_fails.append(f"Order item {ori_id} unit_price <= 0: {price}")

        self._add_check(
            "FIN-04-monetary-bounds", "Monetary and Quantity Bounds (price > 0, qty >= 1, discount < subtotal)",
            CheckCategory.FINANCIAL, "financial_entities", len(orders_raw) + len(menu_items_raw) + len(order_items_raw), monetary_bound_fails
        )

        # FIN-05: Revenue Invariant Definitions
        total_placed_revenue = round(sum(_to_float(r.get("subtotal_amount")) or 0.0 for r in orders_raw), 2)
        total_delivered_revenue = round(sum(_to_float(r.get("subtotal_amount")) or 0.0 for r in orders_raw if r.get("order_status") == "delivered"), 2)
        total_items_subtotal = round(sum(_to_float(r.get("item_subtotal")) or 0.0 for r in order_items_raw), 2)

        rev_fails = []
        if total_placed_revenue != total_items_subtotal:
            rev_fails.append(f"Total placed revenue ({total_placed_revenue}) does not match total items subtotal ({total_items_subtotal})")
        if total_delivered_revenue > total_placed_revenue:
            rev_fails.append(f"Delivered revenue ({total_delivered_revenue}) exceeds placed revenue ({total_placed_revenue})")

        self.metrics["total_placed_revenue"] = total_placed_revenue
        self.metrics["total_delivered_revenue"] = total_delivered_revenue
        self.metrics["sum_order_items_subtotal"] = total_items_subtotal

        # Commission calculation check in processed layer
        if self.layer == "processed":
            comm_lookup = {r.get("restaurant_id"): _to_float(r.get("commission_rate")) or 0.0 for r in restaurants_raw}
            for r in orders_raw:
                oid = r.get("order_id")
                rid = r.get("restaurant_id")
                sub = _to_float(r.get("subtotal_amount")) or 0.0
                rate = comm_lookup.get(rid, 0.0)
                comm = _to_float(r.get("platform_commission"))

                if r.get("order_status") == "delivered":
                    exp_comm = round(sub * rate, 2)
                    if comm != exp_comm:
                        rev_fails.append(f"Order {oid} platform_commission {comm} != expected {exp_comm}")
                else:
                    if comm != 0.0:
                        rev_fails.append(f"Non-delivered order {oid} platform_commission {comm} != 0.0")

        self._add_check(
            "FIN-05-revenue-reconciliation", "Revenue and Platform Commission Definitions",
            CheckCategory.FINANCIAL, "orders", len(orders_raw), rev_fails
        )

        # -------------------------------------------------------------
        # CATEGORY 4: Product Analytics Readiness
        # -------------------------------------------------------------
        # PRD-01: Restaurant Item Ownership
        # Line items must belong to the restaurant fulfilling the parent order
        item_to_rest = {r.get("item_id"): r.get("restaurant_id") for r in menu_items_raw}
        order_to_rest = {r.get("order_id"): r.get("restaurant_id") for r in orders_raw}

        ownership_fails = []
        for r in order_items_raw:
            ori_id = r.get("order_item_id")
            oid = r.get("order_id")
            iid = r.get("item_id")
            rest_of_item = item_to_rest.get(iid)
            rest_of_order = order_to_rest.get(oid)

            if rest_of_item and rest_of_order and rest_of_item != rest_of_order:
                ownership_fails.append(f"Line item {ori_id} dish {iid} (from {rest_of_item}) does not match order {oid} fulfilling restaurant ({rest_of_order})")

        self._add_check(
            "PRD-01-restaurant-item-ownership", "Restaurant Item Ownership: line items match fulfilling restaurant",
            CheckCategory.PRODUCT_ANALYTICS, "order_items", len(order_items_raw), ownership_fails
        )

        # PRD-02: Experiment Assignments Validity & Distribution
        exp_fails = []
        variant_counts: Dict[str, int] = {}
        for r in assignments_raw:
            aid = r.get("assignment_id")
            uid = r.get("user_id")
            var = r.get("variant")
            a_ts = _parse_ts(r.get("assigned_at"))
            u_signup = user_signups.get(uid)

            if not a_ts:
                exp_fails.append(f"Assignment {aid} has invalid assigned_at")
            elif u_signup and a_ts < u_signup:
                exp_fails.append(f"Assignment {aid} exposure {a_ts} precedes user signup {u_signup}")

            if var:
                variant_counts[var] = variant_counts.get(var, 0) + 1

        self._add_check(
            "PRD-02-experiment-assignments", "Experiment Assignments: temporal validity and user linkage",
            CheckCategory.PRODUCT_ANALYTICS, "experiment_assignments", len(assignments_raw), exp_fails
        )

        # PRD-03: Experiment Variant Split (Warning Level Check)
        split_warnings = []
        total_assignments = len(assignments_raw)
        if total_assignments > 0:
            ctrl_pct = (variant_counts.get("control", 0) / total_assignments) * 100
            if not (45.0 <= ctrl_pct <= 55.0):
                split_warnings.append(f"Experiment variant split skew: control={ctrl_pct:.2f}% (expected ~50%)")

        self._add_check(
            "PRD-03-variant-balance", "Experiment Variant Balance: ~50/50 split (45%-55%)",
            CheckCategory.PRODUCT_ANALYTICS, "experiment_assignments", total_assignments, split_warnings,
            severity=CheckSeverity.WARNING
        )

        # -------------------------------------------------------------
        # STREAMING EVENTS AUDIT: Events FKs, Session Bounds, Funnel Linkage
        # -------------------------------------------------------------
        # PRD-04, PRD-05, STR-01-events, STR-02-events, STR-03-events, TMP-05-events
        event_pks: Set[str] = set()
        event_count = 0
        event_pk_fails = []
        event_fk_fails = []
        event_bound_fails = []
        event_format_fails = []
        event_cat_fails = []
        order_confirmed_by_session: Dict[str, datetime] = {}
        duplicate_confirmed_fails: List[str] = []
        evt_pattern = ID_PATTERNS["events"]
        bounce_sessions = {r.get("session_id") for r in sessions_raw if _to_bool(r.get("is_bounce")) is True}

        for evt in self._stream_events():
            event_count += 1
            eid = evt.get("event_id")
            sid = evt.get("session_id")
            uid = evt.get("user_id")
            etype = evt.get("event_type")
            screen = evt.get("screen_name")
            rid = evt.get("restaurant_id")
            iid = evt.get("item_id")
            e_ts = _parse_ts(evt.get("event_timestamp"))

            # PK uniqueness
            if not eid or str(eid).strip() == "":
                event_pk_fails.append(f"Event row {event_count}: event_id is null/blank")
            elif eid in event_pks:
                event_pk_fails.append(f"Event row {event_count}: duplicate event_id '{eid}'")
            else:
                event_pks.add(eid)

            # ID format
            if eid and not evt_pattern.match(str(eid)):
                event_format_fails.append(f"Event ID '{eid}' format invalid")

            # Categorical domains
            if etype not in EVENT_TYPES:
                event_cat_fails.append(f"Event {eid} invalid event_type '{etype}'")
            if screen not in SCREEN_NAMES:
                event_cat_fails.append(f"Event {eid} invalid screen_name '{screen}'")

            # Contradictory lifecycle event: bounce session cannot have confirmed orders
            if sid in bounce_sessions and etype == "order_confirmed":
                duplicate_confirmed_fails.append(
                    f"Contradictory lifecycle event: session {sid} is marked is_bounce=True but has order_confirmed event {eid}"
                )

            # FK integrity
            s_info = session_info.get(sid)
            if not s_info:
                event_fk_fails.append(f"Event {eid} references missing session '{sid}'")
            else:
                # User ID must match session owner
                if uid != s_info[0]:
                    event_fk_fails.append(f"Event {eid} user '{uid}' does not match session {sid} owner '{s_info[0]}'")

                # Event timestamp within session bounds
                if not e_ts:
                    event_bound_fails.append(f"Event {eid} has invalid event_timestamp: '{evt.get('event_timestamp')}'")
                elif e_ts < s_info[1] or e_ts > s_info[2]:
                    event_bound_fails.append(f"Event {eid} timestamp {e_ts} outside session {sid} bounds [{s_info[1]} - {s_info[2]}]")

            if rid and str(rid).strip() and rid not in restaurant_ids:
                event_fk_fails.append(f"Event {eid} references missing restaurant '{rid}'")
            if iid and str(iid).strip() and iid not in item_ids:
                event_fk_fails.append(f"Event {eid} references missing item '{iid}'")

            # Funnel order_confirmed tracking
            if etype == "order_confirmed":
                if sid in order_confirmed_by_session:
                    duplicate_confirmed_fails.append(f"Session {sid} has multiple order_confirmed events")
                else:
                    if e_ts:
                        order_confirmed_by_session[sid] = e_ts

        # Event Checks Registration
        self._add_check(
            "STR-02-events", "Primary Key Uniqueness: events.event_id",
            CheckCategory.STRUCTURAL, "events", event_count, event_pk_fails
        )
        self._add_check(
            "STR-03-events-fk", "Foreign Key Integrity: events -> sessions, users, restaurants, items",
            CheckCategory.STRUCTURAL, "events", event_count, event_fk_fails
        )
        self._add_check(
            "STR-04-events-domain", "Categorical Domain: events.event_type and screen_name",
            CheckCategory.STRUCTURAL, "events", event_count, event_cat_fails
        )
        self._add_check(
            "STR-05-events-format", "Identifier Format: events.event_id",
            CheckCategory.STRUCTURAL, "events", event_count, event_format_fails
        )
        self._add_check(
            "TMP-03-events-bounds", "Session Bounds: event_timestamp within session duration",
            CheckCategory.TEMPORAL, "events", event_count, event_bound_fails
        )
        self._add_check(
            "PRD-04-event-uniqueness", "Lifecycle Uniqueness: at most 1 order_confirmed per session",
            CheckCategory.PRODUCT_ANALYTICS, "events", len(order_confirmed_by_session), duplicate_confirmed_fails
        )

        # PRD-05: Funnel Order Linkage Invariant: Every order matches an order_confirmed event
        funnel_linkage_fails = []
        for oid, (ord_ts, status, sid) in order_info.items():
            conf_ts = order_confirmed_by_session.get(sid)
            if not conf_ts:
                funnel_linkage_fails.append(f"Order {oid} in session {sid} has no corresponding 'order_confirmed' event")
            elif conf_ts != ord_ts:
                funnel_linkage_fails.append(f"Order {oid} timestamp {ord_ts} does not match order_confirmed event timestamp {conf_ts}")

        self._add_check(
            "PRD-05-funnel-order-linkage", "Funnel Linkage: every order links to session order_confirmed event",
            CheckCategory.PRODUCT_ANALYTICS, "funnel", len(orders_raw), funnel_linkage_fails
        )

        # STR-06: Cross-Layer Identifier Preservation (when raw_dir is provided)
        if self.layer == "processed" and self.raw_dir and self.raw_dir.exists():
            preservation_fails = []
            pk_cols = {
                "users": ("user_id", user_ids),
                "restaurants": ("restaurant_id", restaurant_ids),
                "menu_items": ("item_id", item_ids),
                "sessions": ("session_id", session_ids),
                "orders": ("order_id", order_ids),
            }
            checked_count = 0
            for tbl, (col_name, proc_pks) in pk_cols.items():
                raw_file = self.raw_dir / f"{tbl}.csv"
                if raw_file.exists():
                    with open(raw_file, "r", encoding="utf-8") as f:
                        for row in csv.DictReader(f):
                            checked_count += 1
                            raw_id = row.get(col_name)
                            if raw_id and raw_id not in proc_pks:
                                preservation_fails.append(f"Raw {tbl}.{col_name} '{raw_id}' missing in processed table")
                                if len(preservation_fails) >= 5:
                                    break

            self._add_check(
                "STR-06-identifier-preservation", "Cross-Layer Identifier Preservation: raw PKs preserved in processed",
                CheckCategory.STRUCTURAL, "cross_layer", checked_count, preservation_fails
            )

        # -------------------------------------------------------------
        # SUMMARY & REPORT GENERATION
        # -------------------------------------------------------------
        total_checks = len(self.checks)
        passed_checks = sum(1 for c in self.checks if c.status == CheckStatus.PASS.value)
        warning_checks = sum(1 for c in self.checks if c.status == CheckStatus.WARN.value)
        failed_checks = sum(1 for c in self.checks if c.status == CheckStatus.FAIL.value)
        total_duration = time.time() - start_time

        self.metrics.update({
            "total_users": len(users_raw),
            "total_restaurants": len(restaurants_raw),
            "total_menu_items": len(menu_items_raw),
            "total_sessions": len(sessions_raw),
            "total_orders": len(orders_raw),
            "total_order_items": len(order_items_raw),
            "total_events": event_count,
            "total_experiment_assignments": len(assignments_raw),
        })

        return QualityReport(
            layer=self.layer,
            timestamp=datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            data_dir=str(self.data_dir),
            total_checks=total_checks,
            passed_checks=passed_checks,
            warning_checks=warning_checks,
            failed_checks=failed_checks,
            duration_seconds=total_duration,
            checks=self.checks,
            metrics=self.metrics,
        )
