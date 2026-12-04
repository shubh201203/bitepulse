"""Order and order-item generation logic for BitePulse.

Uses integer paise internally to guarantee exact, zero-drift financial reconciliation:
total_amount = subtotal_amount + delivery_fee - discount_amount + tip_amount
subtotal_amount = sum(item_subtotal)
"""

from __future__ import annotations

import random
from datetime import datetime, timedelta
from typing import Any, Dict, List, Optional, Tuple

PAYMENT_METHODS = ["UPI", "Credit Card", "Debit Card", "Digital Wallet", "Cash on Delivery"]
PAYMENT_WEIGHTS = [0.55, 0.22, 0.12, 0.08, 0.03]

ORDER_STATUSES = ["delivered", "cancelled_by_user", "cancelled_by_restaurant", "refunded"]
ORDER_STATUS_WEIGHTS = [0.910, 0.045, 0.025, 0.020]


def generate_single_order(
    order_index: int,
    session_id: str,
    user_id: str,
    restaurant_id: str,
    session_start_dt: datetime,
    session_duration_seconds: int,
    restaurant_menu_items: List[Dict[str, Any]],
    rng: random.Random,
    order_item_start_id: int,
) -> Tuple[Dict[str, Any], List[Dict[str, Any]], int]:
    """Generate a single order and its constituent line items with exact financial reconciliation.
    
    Returns:
        (order_dict, list_of_order_item_dicts, next_order_item_id)
    """
    order_id = f"ORD-{order_index:06d}"

    # Order timestamp occurs near the end of the ordering session
    # (between 60% and 90% of duration, or at least 15 seconds after start)
    if session_duration_seconds > 30:
        offset_secs = int(session_duration_seconds * rng.uniform(0.65, 0.90))
    else:
        offset_secs = max(5, session_duration_seconds - 5)
    order_dt = session_start_dt + timedelta(seconds=offset_secs)

    # Pick 1 to 4 items from the restaurant's menu
    available_items = restaurant_menu_items
    if not available_items:
        raise ValueError(f"No menu items available for restaurant {restaurant_id}")

    num_items = rng.choices([1, 2, 3, 4, 5], weights=[0.25, 0.38, 0.22, 0.10, 0.05])[0]
    num_items = min(num_items, len(available_items))
    selected_items = rng.sample(available_items, num_items)

    order_items: List[Dict[str, Any]] = []
    subtotal_paise = 0
    current_item_id = order_item_start_id

    for item in selected_items:
        order_item_id = f"ORI-{current_item_id:07d}"
        qty = rng.choices([1, 2, 3, 4], weights=[0.72, 0.20, 0.06, 0.02])[0]
        # Price in paise
        unit_price_paise = int(round(float(item["price"]) * 100))
        item_subtotal_paise = qty * unit_price_paise
        subtotal_paise += item_subtotal_paise

        order_items.append({
            "order_item_id": order_item_id,
            "order_id": order_id,
            "item_id": item["item_id"],
            "quantity": qty,
            "unit_price": f"{unit_price_paise / 100:.2f}",
            "item_subtotal": f"{item_subtotal_paise / 100:.2f}",
            "_item_name": item["item_name"],  # For event generator context
        })
        current_item_id += 1

    # Financial logic in paise
    # Delivery fee: free if subtotal > ₹500, else ₹29/₹39/₹49
    if subtotal_paise >= 50000 and rng.random() < 0.60:
        delivery_fee_paise = 0
    else:
        delivery_fee_paise = rng.choice([2900, 3900, 4900])

    # Discount: 45% apply coupon, discount strictly < subtotal
    has_discount = rng.random() < 0.45
    discount_paise = 0
    if has_discount:
        discount_choice = rng.choice(["flat_50", "flat_100", "pct_15", "pct_20"])
        if discount_choice == "flat_50" and subtotal_paise >= 25000:
            discount_paise = 5000
        elif discount_choice == "flat_100" and subtotal_paise >= 40000:
            discount_paise = 10000
        elif discount_choice == "pct_15":
            discount_paise = min(int(subtotal_paise * 0.15), 7500)
        elif discount_choice == "pct_20":
            discount_paise = min(int(subtotal_paise * 0.20), 12000)

        # Invariant: discount cannot exceed 60% of subtotal
        if discount_paise >= subtotal_paise:
            discount_paise = int(subtotal_paise * 0.50)

    # Tip: 30% of orders leave a tip
    tip_paise = 0
    if rng.random() < 0.30:
        tip_paise = rng.choice([1000, 2000, 3000, 5000])

    total_paise = subtotal_paise + delivery_fee_paise - discount_paise + tip_paise
    if total_paise <= 0:
        total_paise = subtotal_paise

    # Status distribution
    status = rng.choices(ORDER_STATUSES, weights=ORDER_STATUS_WEIGHTS)[0]

    delivery_timestamp_str = ""
    delivery_time_mins: Optional[int] = None

    if status == "delivered":
        delivery_time_mins = rng.randint(18, 65)
        delivery_dt = order_dt + timedelta(minutes=delivery_time_mins)
        delivery_timestamp_str = delivery_dt.strftime("%Y-%m-%d %H:%M:%S")
    elif status == "refunded":
        # Delivered but post-delivery refund occurred
        delivery_time_mins = rng.randint(35, 75)
        delivery_dt = order_dt + timedelta(minutes=delivery_time_mins)
        delivery_timestamp_str = delivery_dt.strftime("%Y-%m-%d %H:%M:%S")
    else:  # cancelled_by_user or cancelled_by_restaurant
        delivery_timestamp_str = ""
        delivery_time_mins = None

    payment_method = rng.choices(PAYMENT_METHODS, weights=PAYMENT_WEIGHTS)[0]

    order_dict = {
        "order_id": order_id,
        "session_id": session_id,
        "user_id": user_id,
        "restaurant_id": restaurant_id,
        "order_timestamp": order_dt.strftime("%Y-%m-%d %H:%M:%S"),
        "delivery_timestamp": delivery_timestamp_str,
        "order_status": status,
        "subtotal_amount": f"{subtotal_paise / 100:.2f}",
        "delivery_fee": f"{delivery_fee_paise / 100:.2f}",
        "discount_amount": f"{discount_paise / 100:.2f}",
        "tip_amount": f"{tip_paise / 100:.2f}",
        "total_amount": f"{total_paise / 100:.2f}",
        "payment_method": payment_method,
        "delivery_time_minutes": str(delivery_time_mins) if delivery_time_mins is not None else "",
        "_order_dt": order_dt,
        "_has_discount": has_discount and discount_paise > 0,
    }

    return order_dict, order_items, current_item_id
