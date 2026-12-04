"""User and experiment assignment generator for BitePulse."""

from __future__ import annotations

import random
from datetime import date, datetime, time, timedelta
from typing import Any, Dict, List, Tuple

from src.data_generation.catalog_generator import CITIES

# Acquisition channels distribution in food delivery
ACQUISITION_CHANNELS = [
    "Organic",
    "Google Search",
    "Instagram Ads",
    "Referral",
    "YouTube Promo",
    "Partner Affiliate",
]
ACQUISITION_WEIGHTS = [0.30, 0.25, 0.20, 0.12, 0.08, 0.05]

# Device families in Indian consumer market
DEVICE_FAMILIES = ["Android", "iOS", "Web"]
DEVICE_WEIGHTS = [0.68, 0.27, 0.05]

# City population weightings for food delivery app
CITY_WEIGHTS = [0.28, 0.24, 0.22, 0.12, 0.06, 0.04, 0.04]

# A/B Experiment campaigns
EXPERIMENT_CONFIGS = [
    ("EXP_CHECKOUT_ONE_CLICK", "One-Click Instant Checkout Flow"),
    ("EXP_DYNAMIC_DELIVERY_FEE", "Dynamic Delivery Fee Display"),
]


def generate_users(
    num_users: int,
    start_date: date,
    end_date: date,
    seed: int = 42,
) -> List[Dict[str, Any]]:
    """Generate deterministic synthetic users for BitePulse.
    
    Signup timestamps are distributed across the calendar year with slight organic
    growth towards later months. Registrations near the end of the year are capped
    at 2025-12-31 18:00:00 to guarantee that downstream sessions and events occur
    strictly before the hard analytical cutoff 2025-12-31 23:59:59.
    """
    rng = random.Random(seed)
    users: List[Dict[str, Any]] = []

    start_dt = datetime.combine(start_date, time(0, 0, 0))
    # Cap latest signup at 18:00 on the last day of the window
    end_dt = datetime.combine(end_date, time(18, 0, 0))
    total_seconds = int((end_dt - start_dt).total_seconds())

    for idx in range(1, num_users + 1):
        user_id = f"USR-{idx:06d}"

        # Distribution with slight progressive growth curve
        # r ** 0.85 skews slightly towards later months (positive cohort growth)
        u_factor = rng.random() ** 0.85
        offset_seconds = int(u_factor * total_seconds)
        signup_dt = start_dt + timedelta(seconds=offset_seconds)

        # Realistic hour-of-day weighting (more signups 10 AM - 11 PM)
        hour = rng.choices(
            population=list(range(24)),
            weights=[
                1, 1, 1, 1, 1, 1, 2, 4, 6, 8, 10, 12, 14, 12, 10, 9, 10, 12, 14, 15, 14, 12, 8, 4
            ],
        )[0]
        minute = rng.randint(0, 59)
        second = rng.randint(0, 59)
        signup_timestamp = signup_dt.replace(hour=hour, minute=minute, second=second)

        # Guarantee signup_timestamp does not exceed the capped end_dt
        if signup_timestamp > end_dt:
            signup_timestamp = end_dt - timedelta(minutes=rng.randint(5, 120))

        city = rng.choices(CITIES, weights=CITY_WEIGHTS)[0]
        channel = rng.choices(ACQUISITION_CHANNELS, weights=ACQUISITION_WEIGHTS)[0]
        device = rng.choices(DEVICE_FAMILIES, weights=DEVICE_WEIGHTS)[0]

        users.append({
            "user_id": user_id,
            "signup_timestamp": signup_timestamp.strftime("%Y-%m-%d %H:%M:%S"),
            "acquisition_channel": channel,
            "city": city,
            "device_family": device,
            "_signup_dt": signup_timestamp,  # Internal datetime object for downstream linkage
        })

    return users


def generate_experiment_assignments(
    users: List[Dict[str, Any]],
    num_assignments: int,
    end_date: date,
    seed: int = 42,
) -> List[Dict[str, Any]]:
    """Generate deterministic A/B experiment assignments for eligible users.
    
    Assignments are allocated 50/50 (control vs treatment). The assignment timestamp
    is chronologically bounded between the user's signup and the study cutoff.
    """
    rng = random.Random(seed + 2)
    assignments: List[Dict[str, Any]] = []

    # Filter eligible users who signed up before December 15 to allow experiment window
    cutoff_assignment = datetime.combine(end_date, time(23, 59, 59))

    # Eligible user indices
    eligible_users = [u for u in users if u["_signup_dt"] <= cutoff_assignment]
    if len(eligible_users) < num_assignments:
        sample_pool = eligible_users
        total_to_generate = len(eligible_users)
    else:
        sample_pool = rng.sample(eligible_users, num_assignments)
        total_to_generate = num_assignments

    for idx, u in enumerate(sample_pool, start=1):
        assignment_id = f"EXP-{idx:06d}"
        exp_id, exp_name = rng.choice(EXPERIMENT_CONFIGS)
        variant = "treatment" if (idx % 2 == 0) else "control"

        # Assigned between signup and end of period
        signup_dt = u["_signup_dt"]
        available_secs = max(60, int((cutoff_assignment - signup_dt).total_seconds()))
        offset = rng.randint(0, min(available_secs, 86400 * 30))  # within 30 days of signup
        assigned_at = signup_dt + timedelta(seconds=offset)
        if assigned_at > cutoff_assignment:
            assigned_at = cutoff_assignment - timedelta(minutes=rng.randint(10, 180))

        assignments.append({
            "assignment_id": assignment_id,
            "user_id": u["user_id"],
            "experiment_id": exp_id,
            "experiment_name": exp_name,
            "variant": variant,
            "assigned_at": assigned_at.strftime("%Y-%m-%d %H:%M:%S"),
        })

    return assignments
