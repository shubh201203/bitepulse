"""Session allocation and timing generator for BitePulse."""

from __future__ import annotations

import random
from datetime import date, datetime, time, timedelta
from typing import Any, Dict, List, Tuple

REFERRER_MEDIUMS = [
    "Direct",
    "Push Notification",
    "Organic Search",
    "Social Media Ad",
    "Promotional SMS",
    "Email",
]
REFERRER_WEIGHTS = [0.35, 0.25, 0.18, 0.12, 0.06, 0.04]

# Meal peak hour weights in Indian food delivery
HOURLY_WEIGHTS = [
    1, 1, 1, 1, 1, 1,       # 00:00 - 05:59: Late night / dead hours
    2, 4, 8, 12, 16, 25,    # 06:00 - 11:59: Morning to lunch prep
    38, 36, 18, 14, 16, 22, # 12:00 - 17:59: Lunch rush & evening tea/snacks
    32, 45, 48, 38, 20, 8   # 18:00 - 23:59: Dinner peak
]


def plan_user_sessions_and_orders(
    users: List[Dict[str, Any]],
    total_sessions: int,
    total_orders: int,
    end_date: date,
    seed: int = 42,
) -> List[Dict[str, Any]]:
    """Determine how many sessions and orders each user receives based on engagement tiers.
    
    Returns users list enriched with allocated session counts and order counts.
    """
    rng = random.Random(seed + 3)
    num_users = len(users)
    end_dt = datetime.combine(end_date, time(23, 59, 59))

    # Assign engagement tier to each user:
    # 0: Power User (10%), 1: Regular (30%), 2: Occasional (40%), 3: Dormant/Low (20%)
    tier_weights = [4.5, 2.2, 1.0, 0.35]
    user_scores = []

    for u in users:
        signup_dt = u["_signup_dt"]
        days_active = max(1, (end_dt - signup_dt).days)
        tier = rng.choices([0, 1, 2, 3], weights=[0.10, 0.30, 0.40, 0.20])[0]
        # Score combines tier engagement with tenure in 2025
        score = tier_weights[tier] * (days_active ** 0.6)
        user_scores.append((u, tier, score))

    total_score = sum(s[2] for s in user_scores)

    # Allocate sessions: ensure every user gets at least 1 session
    allocated_sessions = [1] * num_users
    remaining_sessions = total_sessions - num_users

    if remaining_sessions > 0 and total_score > 0:
        raw_allocations = [
            int((s[2] / total_score) * remaining_sessions) for s in user_scores
        ]
        diff = remaining_sessions - sum(raw_allocations)
        for i in range(num_users):
            allocated_sessions[i] += raw_allocations[i]
        # Distribute remainder
        for i in range(diff):
            allocated_sessions[i % num_users] += 1

    # Allocate orders across sessions:
    # Target total_orders cannot exceed total_sessions
    total_orders = min(total_orders, total_sessions)
    order_scores = []
    for i, (u, tier, _) in enumerate(user_scores):
        n_sess = allocated_sessions[i]
        # Conversion propensity depends on tier: higher tiers convert more often
        conversion_propensity = [0.45, 0.35, 0.22, 0.12][tier]
        order_scores.append(n_sess * conversion_propensity)

    total_order_score = sum(order_scores)
    allocated_orders = [0] * num_users

    if total_order_score > 0 and total_orders > 0:
        raw_orders = [
            int((score / total_order_score) * total_orders) for score in order_scores
        ]
        # Bound each user's orders to not exceed their sessions
        for i in range(num_users):
            allocated_orders[i] = min(raw_orders[i], allocated_sessions[i])

        diff_orders = total_orders - sum(allocated_orders)
        # Allocate any shortfall to users who have headroom (sessions > orders)
        idx_pool = [i for i in range(num_users) if allocated_sessions[i] > allocated_orders[i]]
        if idx_pool:
            rng.shuffle(idx_pool)
            for i in range(diff_orders):
                user_idx = idx_pool[i % len(idx_pool)]
                if allocated_orders[user_idx] < allocated_sessions[user_idx]:
                    allocated_orders[user_idx] += 1

    # Prepare user plans
    user_plans = []
    for i, (u, tier, _) in enumerate(user_scores):
        user_plans.append({
            "user": u,
            "tier": tier,
            "session_count": allocated_sessions[i],
            "order_count": allocated_orders[i],
        })

    return user_plans


def generate_session_records_for_user(
    user_plan: Dict[str, Any],
    start_session_idx: int,
    end_date: date,
    rng: random.Random,
) -> List[Dict[str, Any]]:
    """Generate chronologically ordered sessions for a single user."""
    user = user_plan["user"]
    n_sessions = user_plan["session_count"]
    n_orders = user_plan["order_count"]
    signup_dt = user["_signup_dt"]
    end_dt = datetime.combine(end_date, time(23, 59, 59))

    available_span_seconds = max(300, int((end_dt - signup_dt).total_seconds()))

    # Sample random timestamps for sessions and sort chronologically
    time_offsets = sorted(
        rng.randint(60, available_span_seconds) for _ in range(n_sessions)
    )

    # Randomly select which sessions are ordering sessions
    # (e.g. n_orders out of n_sessions)
    order_flags = [False] * n_sessions
    if n_orders > 0:
        chosen_indices = rng.sample(range(n_sessions), n_orders)
        for c in chosen_indices:
            order_flags[c] = True

    sessions: List[Dict[str, Any]] = []

    for i in range(n_sessions):
        sess_id = f"SES-{start_session_idx + i:06d}"
        raw_start_dt = signup_dt + timedelta(seconds=time_offsets[i])

        # Adjust hour according to peak food-delivery hours
        hour = rng.choices(population=list(range(24)), weights=HOURLY_WEIGHTS)[0]
        minute = rng.randint(0, 59)
        second = rng.randint(0, 59)
        # Apply hour while keeping strictly >= signup_dt and <= end_dt
        start_candidate = raw_start_dt.replace(hour=hour, minute=minute, second=second)
        if start_candidate < signup_dt:
            start_candidate = signup_dt + timedelta(minutes=rng.randint(5, 60))
        if start_candidate > end_dt:
            start_candidate = end_dt - timedelta(minutes=rng.randint(10, 180))

        is_order = order_flags[i]

        # Determine session journey type if not order:
        # 18% bounce, 50% browse, 17% cart abandon, 15% search-only
        if is_order:
            session_type = "order"
            is_bounce = False
            duration = rng.randint(320, 1800)  # 5 to 30 mins
        else:
            dice = rng.random()
            if dice < 0.20:
                session_type = "bounce"
                is_bounce = True
                duration = rng.randint(8, 28)  # Under 30 seconds
            elif dice < 0.35:
                session_type = "cart_abandon"
                is_bounce = False
                duration = rng.randint(240, 900)
            elif dice < 0.70:
                session_type = "browse"
                is_bounce = False
                duration = rng.randint(120, 600)
            else:
                session_type = "search_only"
                is_bounce = False
                duration = rng.randint(45, 300)

        # Check that session_end does not exceed end_dt
        if start_candidate + timedelta(seconds=duration) > end_dt:
            duration = max(5, int((end_dt - start_candidate).total_seconds()))

        end_candidate = start_candidate + timedelta(seconds=duration)

        # Platform (matches device family in ~92% of cases)
        platform = user["device_family"] if rng.random() < 0.92 else rng.choice(["Android", "iOS", "Web"])
        referrer = rng.choices(REFERRER_MEDIUMS, weights=REFERRER_WEIGHTS)[0]

        sessions.append({
            "session_id": sess_id,
            "user_id": user["user_id"],
            "session_start": start_candidate.strftime("%Y-%m-%d %H:%M:%S"),
            "session_end": end_candidate.strftime("%Y-%m-%d %H:%M:%S"),
            "duration_seconds": duration,
            "platform": platform,
            "referrer_medium": referrer,
            "is_bounce": is_bounce,
            "_start_dt": start_candidate,
            "_end_dt": end_candidate,
            "_session_type": session_type,
            "_is_order": is_order,
            "_user_city": user["city"],
        })

    # Sort this user's sessions strictly chronologically
    sessions.sort(key=lambda s: s["_start_dt"])
    # Re-assign session IDs in sorted order for clean monotonicity
    for idx, s in enumerate(sessions):
        s["session_id"] = f"SES-{start_session_idx + idx:06d}"

    return sessions
