"""Event stream generator for BitePulse clickstream telemetry.

Generates realistic behavioral funnels with intentional drop-offs and streams
events directly to CSV in bounded batches.
"""

from __future__ import annotations

import random
from datetime import datetime, timedelta
from typing import Any, Dict, List, Optional, Tuple

EVENT_TYPES = [
    "app_open",
    "search_restaurant",
    "view_restaurant",
    "view_menu_item",
    "add_to_cart",
    "remove_from_cart",
    "initiate_checkout",
    "apply_coupon",
    "order_confirmed",
]


def generate_events_for_session(
    session: Dict[str, Any],
    order: Optional[Dict[str, Any]],
    order_items: Optional[List[Dict[str, Any]]],
    city_restaurants: List[Dict[str, Any]],
    restaurant_items_map: Dict[str, List[Dict[str, Any]]],
    event_start_id: int,
    rng: random.Random,
    exact_event_count: Optional[int] = None,
) -> Tuple[List[Dict[str, Any]], int]:
    """Generate chronologically ordered clickstream events for a single session.
    
    If order is present, guarantees a complete funnel journey leading up to order_confirmed:
    app_open -> search_restaurant -> view_restaurant -> view_menu_item -> add_to_cart -> 
    [apply_coupon] -> initiate_checkout -> order_confirmed.
    
    If order is None:
    - Bounce session: exactly 1 event (app_open).
    - Other non-ordering sessions: generates exact_event_count events (>= 2)
      with plausible actions (search, view, cart, checkout drop-off).
    
    Returns:
        (list_of_event_dicts, next_event_id)
    """
    session_id = session["session_id"]
    user_id = session["user_id"]
    start_dt = session["_start_dt"]
    end_dt = session["_end_dt"]
    duration = max(5, session["duration_seconds"])
    session_type = session.get("_session_type", "browse")

    events: List[Dict[str, Any]] = []
    current_evt_id = event_start_id

    # 1. ORDERING SESSION FUNNEL
    if order is not None and order_items:
        restaurant_id = order["restaurant_id"]
        order_dt = order["_order_dt"]
        has_discount = order.get("_has_discount", False)

        # Step 1: app_open at session start
        t_current = start_dt
        events.append({
            "event_id": f"EVT-{current_evt_id:08d}",
            "session_id": session_id,
            "user_id": user_id,
            "event_timestamp": t_current.strftime("%Y-%m-%d %H:%M:%S"),
            "event_type": "app_open",
            "screen_name": "Home",
            "restaurant_id": "",
            "item_id": "",
            "_dt": t_current,
        })
        current_evt_id += 1

        # Intermediary time span between start_dt and order_dt
        span_to_order = max(10, int((order_dt - start_dt).total_seconds()))

        # Step 2: search_restaurant (at ~15% of span)
        t_current = start_dt + timedelta(seconds=max(2, int(span_to_order * 0.15)))
        events.append({
            "event_id": f"EVT-{current_evt_id:08d}",
            "session_id": session_id,
            "user_id": user_id,
            "event_timestamp": t_current.strftime("%Y-%m-%d %H:%M:%S"),
            "event_type": "search_restaurant",
            "screen_name": "Search",
            "restaurant_id": "",
            "item_id": "",
            "_dt": t_current,
        })
        current_evt_id += 1

        # Step 3: view_restaurant (at ~30% of span)
        t_current = start_dt + timedelta(seconds=max(4, int(span_to_order * 0.30)))
        events.append({
            "event_id": f"EVT-{current_evt_id:08d}",
            "session_id": session_id,
            "user_id": user_id,
            "event_timestamp": t_current.strftime("%Y-%m-%d %H:%M:%S"),
            "event_type": "view_restaurant",
            "screen_name": "RestaurantPage",
            "restaurant_id": restaurant_id,
            "item_id": "",
            "_dt": t_current,
        })
        current_evt_id += 1

        # Step 4: For each ordered item, view_menu_item and add_to_cart
        num_items = len(order_items)
        for i, item in enumerate(order_items):
            pct_view = 0.35 + (0.30 * (2 * i) / (2 * num_items))
            pct_add = 0.35 + (0.30 * (2 * i + 1) / (2 * num_items))

            t_view = start_dt + timedelta(seconds=max(5, int(span_to_order * pct_view)))
            events.append({
                "event_id": f"EVT-{current_evt_id:08d}",
                "session_id": session_id,
                "user_id": user_id,
                "event_timestamp": t_view.strftime("%Y-%m-%d %H:%M:%S"),
                "event_type": "view_menu_item",
                "screen_name": "RestaurantPage",
                "restaurant_id": restaurant_id,
                "item_id": item["item_id"],
                "_dt": t_view,
            })
            current_evt_id += 1

            t_add = start_dt + timedelta(seconds=max(6, int(span_to_order * pct_add)))
            events.append({
                "event_id": f"EVT-{current_evt_id:08d}",
                "session_id": session_id,
                "user_id": user_id,
                "event_timestamp": t_add.strftime("%Y-%m-%d %H:%M:%S"),
                "event_type": "add_to_cart",
                "screen_name": "RestaurantPage",
                "restaurant_id": restaurant_id,
                "item_id": item["item_id"],
                "_dt": t_add,
            })
            current_evt_id += 1

        # Step 5: (Optional) apply_coupon
        if has_discount:
            t_coupon = start_dt + timedelta(seconds=max(7, int(span_to_order * 0.78)))
            events.append({
                "event_id": f"EVT-{current_evt_id:08d}",
                "session_id": session_id,
                "user_id": user_id,
                "event_timestamp": t_coupon.strftime("%Y-%m-%d %H:%M:%S"),
                "event_type": "apply_coupon",
                "screen_name": "Cart",
                "restaurant_id": restaurant_id,
                "item_id": "",
                "_dt": t_coupon,
            })
            current_evt_id += 1

        # Step 6: initiate_checkout (at ~88% of span)
        t_checkout = start_dt + timedelta(seconds=max(8, int(span_to_order * 0.88)))
        events.append({
            "event_id": f"EVT-{current_evt_id:08d}",
            "session_id": session_id,
            "user_id": user_id,
            "event_timestamp": t_checkout.strftime("%Y-%m-%d %H:%M:%S"),
            "event_type": "initiate_checkout",
            "screen_name": "Checkout",
            "restaurant_id": restaurant_id,
            "item_id": "",
            "_dt": t_checkout,
        })
        current_evt_id += 1

        # Step 7: order_confirmed exactly at order_dt
        events.append({
            "event_id": f"EVT-{current_evt_id:08d}",
            "session_id": session_id,
            "user_id": user_id,
            "event_timestamp": order_dt.strftime("%Y-%m-%d %H:%M:%S"),
            "event_type": "order_confirmed",
            "screen_name": "OrderTracking",
            "restaurant_id": restaurant_id,
            "item_id": "",
            "_dt": order_dt,
        })
        current_evt_id += 1

    # 2. BOUNCE SESSION (1 Event)
    elif session.get("is_bounce", False) or session_type == "bounce":
        events.append({
            "event_id": f"EVT-{current_evt_id:08d}",
            "session_id": session_id,
            "user_id": user_id,
            "event_timestamp": start_dt.strftime("%Y-%m-%d %H:%M:%S"),
            "event_type": "app_open",
            "screen_name": "Home",
            "restaurant_id": "",
            "item_id": "",
            "_dt": start_dt,
        })
        current_evt_id += 1

    # 3. NON-ORDERING SESSIONS (Browse, Search, Abandoned Cart)
    else:
        # Determine total events for this session
        n_events = exact_event_count if exact_event_count is not None else 5
        n_events = max(2, n_events)

        # app_open at start
        events.append({
            "event_id": f"EVT-{current_evt_id:08d}",
            "session_id": session_id,
            "user_id": user_id,
            "event_timestamp": start_dt.strftime("%Y-%m-%d %H:%M:%S"),
            "event_type": "app_open",
            "screen_name": "Home",
            "restaurant_id": "",
            "item_id": "",
            "_dt": start_dt,
        })
        current_evt_id += 1

        # Distribute remaining (n_events - 1) events across session duration
        span_secs = max(n_events, duration)
        offsets = sorted(
            int((span_secs * (k + 1)) / (n_events + 1)) for k in range(n_events - 1)
        )

        candidate_rst = rng.choice(city_restaurants) if city_restaurants else None
        rst_id = candidate_rst["restaurant_id"] if candidate_rst else ""
        menu_items = restaurant_items_map.get(rst_id, [])

        for idx, offset in enumerate(offsets):
            t_evt = start_dt + timedelta(seconds=min(offset, duration))
            if t_evt > end_dt:
                t_evt = end_dt

            # Progressively pick realistic event actions
            if session_type == "cart_abandon":
                pool = ["search_restaurant", "view_restaurant", "view_menu_item", "add_to_cart", "initiate_checkout"]
                wts = [0.15, 0.25, 0.30, 0.20, 0.10]
            elif session_type == "search_only":
                pool = ["search_restaurant", "view_restaurant"]
                wts = [0.65, 0.35]
            else:  # browse
                pool = ["search_restaurant", "view_restaurant", "view_menu_item"]
                wts = [0.25, 0.40, 0.35]

            etype = rng.choices(pool, weights=wts)[0]

            screen = "Home"
            item_id = ""
            r_id = ""

            if etype == "search_restaurant":
                screen = "Search"
            elif etype == "view_restaurant":
                screen = "RestaurantPage"
                r_id = rst_id
            elif etype in ("view_menu_item", "add_to_cart"):
                screen = "RestaurantPage"
                r_id = rst_id
                if menu_items:
                    item_id = rng.choice(menu_items)["item_id"]
            elif etype == "initiate_checkout":
                screen = "Checkout"
                r_id = rst_id

            events.append({
                "event_id": f"EVT-{current_evt_id:08d}",
                "session_id": session_id,
                "user_id": user_id,
                "event_timestamp": t_evt.strftime("%Y-%m-%d %H:%M:%S"),
                "event_type": etype,
                "screen_name": screen,
                "restaurant_id": r_id,
                "item_id": item_id,
                "_dt": t_evt,
            })
            current_evt_id += 1

    # Guarantee events are sorted chronologically within session
    events.sort(key=lambda e: e["_dt"])

    # Re-assign strictly sequential IDs
    for idx, e in enumerate(events):
        e["event_id"] = f"EVT-{event_start_id + idx:08d}"

    return events, event_start_id + len(events)
