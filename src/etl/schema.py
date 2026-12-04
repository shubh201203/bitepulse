"""Schema definitions, allowed categorical domains, and validation constraints for BitePulse."""

from __future__ import annotations

from typing import Dict, List, Set

# Allowed Categorical Values
CITIES: Set[str] = {
    "Bengaluru", "Mumbai", "Delhi NCR", "Hyderabad",
    "Chennai", "Kolkata", "Pune"
}

ACQUISITION_CHANNELS: Set[str] = {
    "Organic", "Google Search", "Instagram Ads",
    "Referral", "YouTube Promo", "Partner Affiliate"
}

DEVICE_FAMILIES: Set[str] = {"Android", "iOS", "Web"}

CUISINE_TYPES: Set[str] = {
    "North Indian", "Biryani", "South Indian", "Chinese",
    "Fast Food & Burgers", "Pizza & Italian", "Desserts & Bakery",
    "Healthy & Salads", "Mughlai"
}

PRICING_TIERS: Set[str] = {"$", "$$", "$$$"}

ITEM_CATEGORIES: Set[str] = {"Mains", "Appetizers", "Beverages", "Desserts"}

REFERRER_MEDIUMS: Set[str] = {
    "Direct", "Push Notification", "Organic Search",
    "Social Media Ad", "Promotional SMS", "Email"
}

ORDER_STATUSES: Set[str] = {
    "delivered", "cancelled_by_user", "cancelled_by_restaurant", "refunded"
}

PAYMENT_METHODS: Set[str] = {
    "UPI", "Credit Card", "Debit Card", "Digital Wallet", "Cash on Delivery"
}

EVENT_TYPES: Set[str] = {
    "app_open", "search_restaurant", "view_restaurant",
    "view_menu_item", "add_to_cart", "remove_from_cart",
    "initiate_checkout", "apply_coupon", "order_confirmed"
}

SCREEN_NAMES: Set[str] = {
    "Home", "Search", "RestaurantPage", "Cart", "Checkout", "OrderTracking"
}

EXPERIMENT_VARIANTS: Set[str] = {"control", "treatment"}

# Table Primary Keys and Expected Columns
TABLE_SCHEMAS: Dict[str, Dict[str, Any]] = {
    "users": {
        "pk": "user_id",
        "required_columns": [
            "user_id", "signup_timestamp", "acquisition_channel", "city", "device_family"
        ],
    },
    "restaurants": {
        "pk": "restaurant_id",
        "required_columns": [
            "restaurant_id", "restaurant_name", "city", "cuisine_type",
            "pricing_tier", "commission_rate", "average_rating", "is_active"
        ],
    },
    "menu_items": {
        "pk": "item_id",
        "required_columns": [
            "item_id", "restaurant_id", "item_name", "item_category", "price", "is_vegetarian"
        ],
    },
    "sessions": {
        "pk": "session_id",
        "required_columns": [
            "session_id", "user_id", "session_start", "session_end",
            "duration_seconds", "platform", "referrer_medium", "is_bounce"
        ],
    },
    "orders": {
        "pk": "order_id",
        "required_columns": [
            "order_id", "session_id", "user_id", "restaurant_id",
            "order_timestamp", "delivery_timestamp", "order_status",
            "subtotal_amount", "delivery_fee", "discount_amount",
            "tip_amount", "total_amount", "payment_method", "delivery_time_minutes"
        ],
    },
    "order_items": {
        "pk": "order_item_id",
        "required_columns": [
            "order_item_id", "order_id", "item_id", "quantity", "unit_price", "item_subtotal"
        ],
    },
    "events": {
        "pk": "event_id",
        "required_columns": [
            "event_id", "session_id", "user_id", "event_timestamp",
            "event_type", "screen_name", "restaurant_id", "item_id"
        ],
    },
    "experiment_assignments": {
        "pk": "assignment_id",
        "required_columns": [
            "assignment_id", "user_id", "experiment_id", "experiment_name", "variant", "assigned_at"
        ],
    },
}
