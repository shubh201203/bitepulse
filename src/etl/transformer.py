"""Transformation logic, integrity validation, and analytical derived field generation for BitePulse."""

from __future__ import annotations

from datetime import datetime
from typing import Any, Dict, List, Optional, Set, Tuple

from src.etl.cleaner import (
    QuarantineCollector,
    clean_string,
    parse_bool,
    parse_datetime,
    parse_float,
    parse_int,
)
from src.etl.schema import (
    ACQUISITION_CHANNELS,
    CITIES,
    CUISINE_TYPES,
    DEVICE_FAMILIES,
    EVENT_TYPES,
    EXPERIMENT_VARIANTS,
    ITEM_CATEGORIES,
    ORDER_STATUSES,
    PAYMENT_METHODS,
    PRICING_TIERS,
    REFERRER_MEDIUMS,
    SCREEN_NAMES,
)


def transform_users(
    raw_rows: List[Dict[str, Any]],
    quarantine: QuarantineCollector,
) -> Tuple[List[Dict[str, Any]], Dict[str, datetime]]:
    """Clean and transform users, validating PK uniqueness, domains, and chronology."""
    transformed: List[Dict[str, Any]] = []
    user_lookup: Dict[str, datetime] = {}
    seen_ids: Set[str] = set()

    for row in raw_rows:
        uid = clean_string(row.get("user_id"))
        if not uid:
            quarantine.add("users", row, "Missing user_id")
            continue
        if uid in seen_ids:
            quarantine.add("users", row, f"Duplicate user_id: {uid}")
            continue

        raw_ts = clean_string(row.get("signup_timestamp"))
        try:
            signup_dt = parse_datetime(raw_ts)
            if signup_dt is None or signup_dt.year != 2025:
                quarantine.add("users", row, f"Invalid signup_timestamp (outside 2025): {raw_ts}")
                continue
        except Exception as e:
            quarantine.add("users", row, f"Cannot parse signup_timestamp: {raw_ts} ({e})")
            continue

        city = clean_string(row.get("city"))
        if city not in CITIES:
            quarantine.add("users", row, f"Unknown city: {city}")
            continue

        channel = clean_string(row.get("acquisition_channel"))
        if channel not in ACQUISITION_CHANNELS:
            quarantine.add("users", row, f"Unknown acquisition_channel: {channel}")
            continue

        device = clean_string(row.get("device_family"))
        if device not in DEVICE_FAMILIES:
            quarantine.add("users", row, f"Unknown device_family: {device}")
            continue

        seen_ids.add(uid)
        user_lookup[uid] = signup_dt

        transformed.append({
            "user_id": uid,
            "signup_timestamp": signup_dt.strftime("%Y-%m-%d %H:%M:%S"),
            "signup_date": signup_dt.strftime("%Y-%m-%d"),
            "signup_cohort_month": signup_dt.strftime("%Y-%m"),
            "acquisition_channel": channel,
            "city": city,
            "device_family": device,
        })

    return transformed, user_lookup


def transform_restaurants(
    raw_rows: List[Dict[str, Any]],
    quarantine: QuarantineCollector,
) -> Tuple[List[Dict[str, Any]], Dict[str, Dict[str, Any]]]:
    """Clean and transform restaurants, validating ratings, commission rates, and cuisines."""
    transformed: List[Dict[str, Any]] = []
    restaurant_lookup: Dict[str, Dict[str, Any]] = {}
    seen_ids: Set[str] = set()

    for row in raw_rows:
        rid = clean_string(row.get("restaurant_id"))
        if not rid:
            quarantine.add("restaurants", row, "Missing restaurant_id")
            continue
        if rid in seen_ids:
            quarantine.add("restaurants", row, f"Duplicate restaurant_id: {rid}")
            continue

        name = clean_string(row.get("restaurant_name"))
        city = clean_string(row.get("city"))
        if city not in CITIES:
            quarantine.add("restaurants", row, f"Unknown city: {city}")
            continue

        cuisine = clean_string(row.get("cuisine_type"))
        if cuisine not in CUISINE_TYPES:
            quarantine.add("restaurants", row, f"Unknown cuisine_type: {cuisine}")
            continue

        tier = clean_string(row.get("pricing_tier"))
        if tier not in PRICING_TIERS:
            quarantine.add("restaurants", row, f"Unknown pricing_tier: {tier}")
            continue

        try:
            comm = parse_float(row.get("commission_rate"), decimals=3)
            if not (0.10 <= comm <= 0.35):
                quarantine.add("restaurants", row, f"Commission rate out of valid bounds: {comm}")
                continue
        except Exception:
            quarantine.add("restaurants", row, "Cannot parse commission_rate")
            continue

        try:
            rating = parse_float(row.get("average_rating"), decimals=2)
            if not (1.0 <= rating <= 5.0):
                quarantine.add("restaurants", row, f"Rating out of bounds: {rating}")
                continue
        except Exception:
            quarantine.add("restaurants", row, "Cannot parse average_rating")
            continue

        try:
            active = parse_bool(row.get("is_active"))
        except Exception:
            quarantine.add("restaurants", row, "Cannot parse is_active")
            continue

        seen_ids.add(rid)
        rst_data = {
            "restaurant_id": rid,
            "restaurant_name": name,
            "city": city,
            "cuisine_type": cuisine,
            "pricing_tier": tier,
            "commission_rate": comm,
            "average_rating": rating,
            "is_active": active,
        }
        restaurant_lookup[rid] = rst_data
        transformed.append(rst_data)

    return transformed, restaurant_lookup


def transform_menu_items(
    raw_rows: List[Dict[str, Any]],
    restaurant_lookup: Dict[str, Dict[str, Any]],
    quarantine: QuarantineCollector,
) -> Tuple[List[Dict[str, Any]], Dict[str, Dict[str, Any]]]:
    """Clean and transform menu items, enforcing foreign keys to restaurants and positive pricing."""
    transformed: List[Dict[str, Any]] = []
    item_lookup: Dict[str, Dict[str, Any]] = {}
    seen_ids: Set[str] = set()

    for row in raw_rows:
        iid = clean_string(row.get("item_id"))
        if not iid:
            quarantine.add("menu_items", row, "Missing item_id")
            continue
        if iid in seen_ids:
            quarantine.add("menu_items", row, f"Duplicate item_id: {iid}")
            continue

        rid = clean_string(row.get("restaurant_id"))
        if rid not in restaurant_lookup:
            quarantine.add("menu_items", row, f"Orphaned restaurant_id: {rid}")
            continue

        name = clean_string(row.get("item_name"))
        cat = clean_string(row.get("item_category"))
        if cat not in ITEM_CATEGORIES:
            quarantine.add("menu_items", row, f"Unknown item_category: {cat}")
            continue

        try:
            price = parse_float(row.get("price"), decimals=2)
            if price <= 0:
                quarantine.add("menu_items", row, f"Non-positive price: {price}")
                continue
        except Exception:
            quarantine.add("menu_items", row, "Cannot parse price")
            continue

        try:
            veg = parse_bool(row.get("is_vegetarian"))
        except Exception:
            quarantine.add("menu_items", row, "Cannot parse is_vegetarian")
            continue

        seen_ids.add(iid)
        item_data = {
            "item_id": iid,
            "restaurant_id": rid,
            "item_name": name,
            "item_category": cat,
            "price": price,
            "is_vegetarian": veg,
        }
        item_lookup[iid] = item_data
        transformed.append(item_data)

    return transformed, item_lookup


def transform_sessions(
    raw_rows: List[Dict[str, Any]],
    user_lookup: Dict[str, datetime],
    quarantine: QuarantineCollector,
) -> Tuple[List[Dict[str, Any]], Dict[str, Tuple[str, datetime, datetime]]]:
    """Clean and transform sessions, validating chronology and deriving session date and hour."""
    transformed: List[Dict[str, Any]] = []
    session_lookup: Dict[str, Tuple[str, datetime, datetime]] = {}
    seen_ids: Set[str] = set()

    for row in raw_rows:
        sid = clean_string(row.get("session_id"))
        if not sid:
            quarantine.add("sessions", row, "Missing session_id")
            continue
        if sid in seen_ids:
            quarantine.add("sessions", row, f"Duplicate session_id: {sid}")
            continue

        uid = clean_string(row.get("user_id"))
        if uid not in user_lookup:
            quarantine.add("sessions", row, f"Orphaned user_id in session: {uid}")
            continue

        try:
            s_start = parse_datetime(row.get("session_start"))
            s_end = parse_datetime(row.get("session_end"))
            if s_start is None or s_end is None:
                quarantine.add("sessions", row, "Missing session start/end timestamps")
                continue
        except Exception as e:
            quarantine.add("sessions", row, f"Error parsing session timestamps: {e}")
            continue

        # Chronology validation
        user_signup_dt = user_lookup[uid]
        if s_start < user_signup_dt:
            quarantine.add("sessions", row, f"Session starts before user signup: {s_start} < {user_signup_dt}")
            continue
        if s_start > s_end:
            quarantine.add("sessions", row, f"Session start > end: {s_start} > {s_end}")
            continue
        if s_end.year != 2025:
            quarantine.add("sessions", row, f"Session end outside 2025: {s_end}")
            continue

        platform = clean_string(row.get("platform"))
        if platform not in DEVICE_FAMILIES:
            quarantine.add("sessions", row, f"Unknown platform: {platform}")
            continue

        referrer = clean_string(row.get("referrer_medium"))
        if referrer not in REFERRER_MEDIUMS:
            quarantine.add("sessions", row, f"Unknown referrer_medium: {referrer}")
            continue

        try:
            bounce = parse_bool(row.get("is_bounce"))
            duration = parse_int(row.get("duration_seconds"))
            if duration is None or duration < 0:
                duration = int((s_end - s_start).total_seconds())
        except Exception:
            quarantine.add("sessions", row, "Error parsing duration/bounce")
            continue

        seen_ids.add(sid)
        session_lookup[sid] = (uid, s_start, s_end)

        transformed.append({
            "session_id": sid,
            "user_id": uid,
            "session_start": s_start.strftime("%Y-%m-%d %H:%M:%S"),
            "session_end": s_end.strftime("%Y-%m-%d %H:%M:%S"),
            "session_date": s_start.strftime("%Y-%m-%d"),
            "session_hour": s_start.hour,
            "duration_seconds": duration,
            "platform": platform,
            "referrer_medium": referrer,
            "is_bounce": bounce,
        })

    return transformed, session_lookup


def transform_orders(
    raw_rows: List[Dict[str, Any]],
    session_lookup: Dict[str, Tuple[str, datetime, datetime]],
    user_lookup: Dict[str, datetime],
    restaurant_lookup: Dict[str, Dict[str, Any]],
    quarantine: QuarantineCollector,
) -> Tuple[List[Dict[str, Any]], Dict[str, Tuple[str, float, datetime, str]]]:
    """Clean and transform orders, enforcing exact financial reconciliation and lifecycle rules."""
    transformed: List[Dict[str, Any]] = []
    order_lookup: Dict[str, Tuple[str, float, datetime, str]] = {}
    seen_ids: Set[str] = set()

    for row in raw_rows:
        oid = clean_string(row.get("order_id"))
        if not oid:
            quarantine.add("orders", row, "Missing order_id")
            continue
        if oid in seen_ids:
            quarantine.add("orders", row, f"Duplicate order_id: {oid}")
            continue

        sid = clean_string(row.get("session_id"))
        if sid not in session_lookup:
            quarantine.add("orders", row, f"Orphaned session_id in order: {sid}")
            continue

        uid = clean_string(row.get("user_id"))
        if uid not in user_lookup:
            quarantine.add("orders", row, f"Orphaned user_id in order: {uid}")
            continue

        sess_uid, sess_start, sess_end = session_lookup[sid]
        if sess_uid != uid:
            quarantine.add("orders", row, f"Session user mismatch: {sess_uid} != {uid}")
            continue

        rid = clean_string(row.get("restaurant_id"))
        if rid not in restaurant_lookup:
            quarantine.add("orders", row, f"Orphaned restaurant_id in order: {rid}")
            continue

        try:
            ord_ts = parse_datetime(row.get("order_timestamp"))
            if ord_ts is None:
                quarantine.add("orders", row, "Missing order_timestamp")
                continue
            if not (sess_start <= ord_ts <= sess_end):
                quarantine.add("orders", row, f"Order timestamp outside session bounds: {ord_ts}")
                continue
        except Exception as e:
            quarantine.add("orders", row, f"Error parsing order_timestamp: {e}")
            continue

        status = clean_string(row.get("order_status"))
        if status not in ORDER_STATUSES:
            quarantine.add("orders", row, f"Unknown order_status: {status}")
            continue

        # Financial reconciliation
        try:
            subtotal = parse_float(row.get("subtotal_amount"))
            fee = parse_float(row.get("delivery_fee"))
            disc = parse_float(row.get("discount_amount"))
            tip = parse_float(row.get("tip_amount"))
            total = parse_float(row.get("total_amount"))

            expected_total = round(subtotal + fee - disc + tip, 2)
            if total != expected_total:
                quarantine.add("orders", row, f"Financial imbalance: {total} != {expected_total}")
                continue
            if total <= 0:
                quarantine.add("orders", row, f"Non-positive total: {total}")
                continue
        except Exception as e:
            quarantine.add("orders", row, f"Error parsing monetary values: {e}")
            continue

        # Lifecycle validation
        deliv_raw = clean_string(row.get("delivery_timestamp"))
        deliv_time_raw = clean_string(row.get("delivery_time_minutes"))
        deliv_ts = None
        deliv_mins = None

        if status == "delivered":
            if not deliv_raw or not deliv_time_raw:
                quarantine.add("orders", row, "Delivered order missing delivery metrics")
                continue
            deliv_ts = parse_datetime(deliv_raw)
            deliv_mins = parse_int(deliv_time_raw)
            if deliv_ts <= ord_ts or deliv_mins <= 0:
                quarantine.add("orders", row, f"Invalid delivery timing for order: {deliv_ts} <= {ord_ts}")
                continue
        elif status in ("cancelled_by_user", "cancelled_by_restaurant"):
            if deliv_raw or deliv_time_raw:
                quarantine.add("orders", row, "Cancelled order has populated delivery metrics")
                continue
        elif status == "refunded":
            if not deliv_raw or not deliv_time_raw:
                quarantine.add("orders", row, "Refunded order missing delivery metrics")
                continue
            deliv_ts = parse_datetime(deliv_raw)
            deliv_mins = parse_int(deliv_time_raw)

        payment = clean_string(row.get("payment_method"))
        if payment not in PAYMENT_METHODS:
            quarantine.add("orders", row, f"Unknown payment_method: {payment}")
            continue

        # Derived metrics
        comm_rate = restaurant_lookup[rid]["commission_rate"]
        platform_commission = round(subtotal * comm_rate, 2) if status == "delivered" else 0.0

        seen_ids.add(oid)
        order_lookup[oid] = (rid, subtotal, ord_ts, sid)

        transformed.append({
            "order_id": oid,
            "session_id": sid,
            "user_id": uid,
            "restaurant_id": rid,
            "order_timestamp": ord_ts.strftime("%Y-%m-%d %H:%M:%S"),
            "delivery_timestamp": deliv_ts.strftime("%Y-%m-%d %H:%M:%S") if deliv_ts else None,
            "order_date": ord_ts.strftime("%Y-%m-%d"),
            "order_month": ord_ts.strftime("%Y-%m"),
            "order_hour": ord_ts.hour,
            "order_status": status,
            "is_delivered": (status == "delivered"),
            "is_cancelled": (status in ("cancelled_by_user", "cancelled_by_restaurant")),
            "is_refunded": (status == "refunded"),
            "subtotal_amount": subtotal,
            "delivery_fee": fee,
            "discount_amount": disc,
            "tip_amount": tip,
            "total_amount": total,
            "platform_commission": platform_commission,
            "payment_method": payment,
            "delivery_time_minutes": deliv_mins if deliv_mins is not None else None,
        })

    return transformed, order_lookup


def transform_order_items(
    raw_rows: List[Dict[str, Any]],
    order_lookup: Dict[str, Tuple[str, float, datetime, str]],
    item_lookup: Dict[str, Dict[str, Any]],
    quarantine: QuarantineCollector,
) -> Tuple[List[Dict[str, Any]], Dict[str, float]]:
    """Clean and transform order items, ensuring restaurant ownership and line-item accuracy."""
    transformed: List[Dict[str, Any]] = []
    order_subtotals: Dict[str, float] = {}
    seen_ids: Set[str] = set()

    for row in raw_rows:
        oi_id = clean_string(row.get("order_item_id"))
        if not oi_id:
            quarantine.add("order_items", row, "Missing order_item_id")
            continue
        if oi_id in seen_ids:
            quarantine.add("order_items", row, f"Duplicate order_item_id: {oi_id}")
            continue

        oid = clean_string(row.get("order_id"))
        if oid not in order_lookup:
            quarantine.add("order_items", row, f"Orphaned order_id: {oid}")
            continue

        iid = clean_string(row.get("item_id"))
        if iid not in item_lookup:
            quarantine.add("order_items", row, f"Orphaned item_id: {iid}")
            continue

        # Restaurant ownership check: item must belong to order's fulfilling restaurant
        ord_rid = order_lookup[oid][0]
        item_rid = item_lookup[iid]["restaurant_id"]
        if ord_rid != item_rid:
            quarantine.add(
                "order_items", row,
                f"Restaurant mismatch: item belongs to {item_rid}, order from {ord_rid}"
            )
            continue

        try:
            qty = parse_int(row.get("quantity"))
            if qty is None or qty < 1:
                quarantine.add("order_items", row, f"Invalid quantity: {qty}")
                continue
            unit_price = parse_float(row.get("unit_price"))
            subtotal = parse_float(row.get("item_subtotal"))

            expected_subtotal = round(qty * unit_price, 2)
            if subtotal != expected_subtotal:
                quarantine.add(
                    "order_items", row,
                    f"Line subtotal mismatch: {subtotal} != {expected_subtotal}"
                )
                continue
        except Exception as e:
            quarantine.add("order_items", row, f"Error parsing item price/subtotal: {e}")
            continue

        seen_ids.add(oi_id)
        order_subtotals[oid] = round(order_subtotals.get(oid, 0.0) + subtotal, 2)

        transformed.append({
            "order_item_id": oi_id,
            "order_id": oid,
            "item_id": iid,
            "quantity": qty,
            "unit_price": unit_price,
            "item_subtotal": subtotal,
        })

    # Validate that every order's items sum matches order subtotal
    for oid, ord_info in order_lookup.items():
        calc_sub = order_subtotals.get(oid, 0.0)
        expected_sub = ord_info[1]
        if calc_sub != expected_sub:
            quarantine.add(
                "order_items", {"order_id": oid},
                f"Order items rollup mismatch: {calc_sub} != {expected_sub}"
            )

    return transformed, order_subtotals


def transform_events_chunk(
    raw_chunk: List[Dict[str, Any]],
    session_lookup: Dict[str, Tuple[str, datetime, datetime]],
    user_lookup: Dict[str, datetime],
    restaurant_lookup: Dict[str, Dict[str, Any]],
    item_lookup: Dict[str, Dict[str, Any]],
    quarantine: QuarantineCollector,
    seen_event_ids: Set[str],
) -> List[Dict[str, Any]]:
    """Clean and transform a chunk of clickstream events efficiently."""
    transformed: List[Dict[str, Any]] = []

    for row in raw_chunk:
        eid = clean_string(row.get("event_id"))
        if not eid:
            quarantine.add("events", row, "Missing event_id")
            continue
        if eid in seen_event_ids:
            quarantine.add("events", row, f"Duplicate event_id: {eid}")
            continue

        sid = clean_string(row.get("session_id"))
        if sid not in session_lookup:
            quarantine.add("events", row, f"Orphaned session_id in event: {sid}")
            continue

        uid = clean_string(row.get("user_id"))
        if uid not in user_lookup:
            quarantine.add("events", row, f"Orphaned user_id in event: {uid}")
            continue

        sess_uid, sess_start, sess_end = session_lookup[sid]
        if sess_uid != uid:
            quarantine.add("events", row, f"User mismatch in event: {uid} != {sess_uid}")
            continue

        try:
            evt_ts = parse_datetime(row.get("event_timestamp"))
            if evt_ts is None:
                quarantine.add("events", row, "Missing event_timestamp")
                continue
            if not (sess_start <= evt_ts <= sess_end):
                quarantine.add("events", row, f"Event timestamp outside session bounds: {evt_ts}")
                continue
        except Exception as e:
            quarantine.add("events", row, f"Error parsing event_timestamp: {e}")
            continue

        etype = clean_string(row.get("event_type"))
        if etype not in EVENT_TYPES:
            quarantine.add("events", row, f"Unknown event_type: {etype}")
            continue

        screen = clean_string(row.get("screen_name"))
        if screen not in SCREEN_NAMES:
            quarantine.add("events", row, f"Unknown screen_name: {screen}")
            continue

        rid = clean_string(row.get("restaurant_id"))
        if rid and rid not in restaurant_lookup:
            quarantine.add("events", row, f"Orphaned restaurant_id in event: {rid}")
            continue

        iid = clean_string(row.get("item_id"))
        if iid and iid not in item_lookup:
            quarantine.add("events", row, f"Orphaned item_id in event: {iid}")
            continue

        seen_event_ids.add(eid)

        transformed.append({
            "event_id": eid,
            "session_id": sid,
            "user_id": uid,
            "event_timestamp": evt_ts.strftime("%Y-%m-%d %H:%M:%S"),
            "event_date": evt_ts.strftime("%Y-%m-%d"),
            "event_type": etype,
            "screen_name": screen,
            "restaurant_id": rid if rid else None,
            "item_id": iid if iid else None,
        })

    return transformed


def transform_experiment_assignments(
    raw_rows: List[Dict[str, Any]],
    user_lookup: Dict[str, datetime],
    quarantine: QuarantineCollector,
) -> List[Dict[str, Any]]:
    """Clean and transform A/B testing experiment assignments."""
    transformed: List[Dict[str, Any]] = []
    seen_ids: Set[str] = set()

    for row in raw_rows:
        aid = clean_string(row.get("assignment_id"))
        if not aid:
            quarantine.add("experiment_assignments", row, "Missing assignment_id")
            continue
        if aid in seen_ids:
            quarantine.add("experiment_assignments", row, f"Duplicate assignment_id: {aid}")
            continue

        uid = clean_string(row.get("user_id"))
        if uid not in user_lookup:
            quarantine.add("experiment_assignments", row, f"Orphaned user_id in assignment: {uid}")
            continue

        exp_id = clean_string(row.get("experiment_id"))
        exp_name = clean_string(row.get("experiment_name"))
        variant = clean_string(row.get("variant"))
        if variant not in EXPERIMENT_VARIANTS:
            quarantine.add("experiment_assignments", row, f"Unknown variant: {variant}")
            continue

        try:
            assigned_dt = parse_datetime(row.get("assigned_at"))
            if assigned_dt is None:
                quarantine.add("experiment_assignments", row, "Missing assigned_at")
                continue
            if assigned_dt < user_lookup[uid]:
                quarantine.add("experiment_assignments", row, "Assigned before user signup")
                continue
        except Exception as e:
            quarantine.add("experiment_assignments", row, f"Error parsing assigned_at: {e}")
            continue

        seen_ids.add(aid)

        transformed.append({
            "assignment_id": aid,
            "user_id": uid,
            "experiment_id": exp_id,
            "experiment_name": exp_name,
            "variant": variant,
            "assigned_at": assigned_dt.strftime("%Y-%m-%d %H:%M:%S"),
            "assigned_date": assigned_dt.strftime("%Y-%m-%d"),
        })

    return transformed
