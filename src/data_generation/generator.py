"""Master synthetic data generation orchestrator for BitePulse.

Generates realistic, deterministic food delivery analytics data with exact
referential integrity, chronological validity, and financial reconciliation.
Streams large event and transaction files directly to CSV in bounded batches.
"""

from __future__ import annotations

import argparse
import csv
import os
import random
import sys
import time
from datetime import date, datetime
from pathlib import Path
from typing import Any, Dict, List, Optional

# Ensure project root is in sys.path
_PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
if str(_PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(_PROJECT_ROOT))

from config.settings import settings
from src.data_generation.catalog_generator import (
    generate_menu_items,
    generate_restaurants,
)
from src.data_generation.event_generator import generate_events_for_session
from src.data_generation.order_generator import generate_single_order
from src.data_generation.session_generator import (
    generate_session_records_for_user,
    plan_user_sessions_and_orders,
)
from src.data_generation.user_generator import (
    generate_experiment_assignments,
    generate_users,
)


class DataGenerator:
    """Orchestrates deterministic synthetic data generation for BitePulse."""

    def __init__(
        self,
        output_dir: Optional[Path] = None,
        seed: int = 42,
        start_date: Optional[date] = None,
        end_date: Optional[date] = None,
        num_users: Optional[int] = None,
        num_restaurants: Optional[int] = None,
        num_menu_items: Optional[int] = None,
        num_sessions: Optional[int] = None,
        num_events: Optional[int] = None,
        num_orders: Optional[int] = None,
        num_assignments: Optional[int] = None,
    ):
        self.output_dir = Path(output_dir or settings.DATA_RAW_DIR)
        self.output_dir.mkdir(parents=True, exist_ok=True)

        self.seed = seed if seed is not None else settings.RANDOM_SEED
        self.start_date = start_date or settings.START_DATE
        self.end_date = end_date or settings.END_DATE

        self.num_users = num_users if num_users is not None else settings.NUM_USERS
        self.num_restaurants = num_restaurants if num_restaurants is not None else settings.NUM_RESTAURANTS
        self.num_menu_items = num_menu_items if num_menu_items is not None else settings.NUM_MENU_ITEMS
        self.num_sessions = num_sessions if num_sessions is not None else settings.NUM_SESSIONS
        self.num_events = num_events if num_events is not None else settings.NUM_EVENTS
        self.num_orders = num_orders if num_orders is not None else settings.NUM_ORDERS
        self.num_assignments = num_assignments if num_assignments is not None else 10000

        # Adjust assignments if user count is smaller
        self.num_assignments = min(self.num_assignments, self.num_users)

    def run(self) -> Dict[str, Any]:
        """Execute full generation pipeline and stream outputs to CSV."""
        start_time = time.time()
        print(f"=== BitePulse Data Generator [Seed={self.seed}] ===")
        print(f"Output directory: {self.output_dir}")
        print(f"Analysis window:  {self.start_date} to {self.end_date}")
        print(f"Target scale:     {self.num_users:,} users | {self.num_restaurants:,} restaurants | "
              f"{self.num_menu_items:,} items | {self.num_sessions:,} sessions | "
              f"{self.num_events:,} events | {self.num_orders:,} orders")

        # 1. CATALOG GENERATION
        print("\n[1/4] Generating catalog (restaurants & menu items)...")
        restaurants = generate_restaurants(self.num_restaurants, seed=self.seed)
        menu_items = generate_menu_items(restaurants, self.num_menu_items, seed=self.seed)

        # Index restaurants by city for geographical matching
        restaurants_by_city: Dict[str, List[Dict[str, Any]]] = {}
        for r in restaurants:
            restaurants_by_city.setdefault(r["city"], []).append(r)

        # Index menu items by restaurant
        items_by_restaurant: Dict[str, List[Dict[str, Any]]] = {}
        for itm in menu_items:
            items_by_restaurant.setdefault(itm["restaurant_id"], []).append(itm)

        # Write restaurants.csv
        rst_file = self.output_dir / "restaurants.csv"
        with open(rst_file, "w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(
                f,
                fieldnames=[
                    "restaurant_id", "restaurant_name", "city", "cuisine_type",
                    "pricing_tier", "commission_rate", "average_rating", "is_active"
                ]
            )
            writer.writeheader()
            writer.writerows(restaurants)

        # Write menu_items.csv
        items_file = self.output_dir / "menu_items.csv"
        with open(items_file, "w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(
                f,
                fieldnames=["item_id", "restaurant_id", "item_name", "item_category", "price", "is_vegetarian"]
            )
            writer.writeheader()
            writer.writerows(menu_items)

        print(f"  -> Written {len(restaurants):,} restaurants and {len(menu_items):,} menu items.")

        # 2. USER GENERATION & EXPERIMENTS
        print("\n[2/4] Generating users and experiment assignments...")
        users = generate_users(self.num_users, self.start_date, self.end_date, seed=self.seed)
        assignments = generate_experiment_assignments(users, self.num_assignments, self.end_date, seed=self.seed)

        # Write users.csv
        users_file = self.output_dir / "users.csv"
        with open(users_file, "w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(
                f,
                fieldnames=["user_id", "signup_timestamp", "acquisition_channel", "city", "device_family"],
                extrasaction="ignore"
            )
            writer.writeheader()
            writer.writerows(users)

        # Write experiment_assignments.csv
        exp_file = self.output_dir / "experiment_assignments.csv"
        with open(exp_file, "w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(
                f,
                fieldnames=["assignment_id", "user_id", "experiment_id", "experiment_name", "variant", "assigned_at"]
            )
            writer.writeheader()
            writer.writerows(assignments)

        print(f"  -> Written {len(users):,} users and {len(assignments):,} experiment assignments.")

        # 3. PLAN SESSIONS & ORDERS
        print("\n[3/4] Planning user activity, sessions, and order allocations...")
        user_plans = plan_user_sessions_and_orders(
            users=users,
            total_sessions=self.num_sessions,
            total_orders=self.num_orders,
            end_date=self.end_date,
            seed=self.seed,
        )

        # 4. STREAM GENERATION: SESSIONS, ORDERS, ORDER ITEMS & EVENTS
        print("\n[4/4] Streaming sessions, orders, order items, and behavioral events...")
        sess_file = self.output_dir / "sessions.csv"
        ord_file = self.output_dir / "orders.csv"
        item_file = self.output_dir / "order_items.csv"
        evt_file = self.output_dir / "events.csv"

        sess_fields = [
            "session_id", "user_id", "session_start", "session_end",
            "duration_seconds", "platform", "referrer_medium", "is_bounce"
        ]
        ord_fields = [
            "order_id", "session_id", "user_id", "restaurant_id",
            "order_timestamp", "delivery_timestamp", "order_status",
            "subtotal_amount", "delivery_fee", "discount_amount",
            "tip_amount", "total_amount", "payment_method", "delivery_time_minutes"
        ]
        item_fields = [
            "order_item_id", "order_id", "item_id", "quantity", "unit_price", "item_subtotal"
        ]
        evt_fields = [
            "event_id", "session_id", "user_id", "event_timestamp",
            "event_type", "screen_name", "restaurant_id", "item_id"
        ]

        f_sess = open(sess_file, "w", newline="", encoding="utf-8", buffering=1024*1024)
        f_ord = open(ord_file, "w", newline="", encoding="utf-8", buffering=1024*1024)
        f_item = open(item_file, "w", newline="", encoding="utf-8", buffering=1024*1024)
        f_evt = open(evt_file, "w", newline="", encoding="utf-8", buffering=1024*1024)

        w_sess = csv.DictWriter(f_sess, fieldnames=sess_fields, extrasaction="ignore")
        w_ord = csv.DictWriter(f_ord, fieldnames=ord_fields, extrasaction="ignore")
        w_item = csv.DictWriter(f_item, fieldnames=item_fields, extrasaction="ignore")
        w_evt = csv.DictWriter(f_evt, fieldnames=evt_fields, extrasaction="ignore")

        w_sess.writeheader()
        w_ord.writeheader()
        w_item.writeheader()
        w_evt.writeheader()

        rng_stream = random.Random(self.seed + 4)
        session_counter = 1
        order_counter = 1
        order_item_counter = 1
        event_counter = 1

        total_orders_generated = 0
        total_items_generated = 0

        # Calculate exact baseline event count for all non-bounce, non-order sessions
        # First, pre-calculate how many non-order, non-bounce sessions exist
        total_non_order_browse_sessions = 0
        for plan in user_plans:
            n_s = plan["session_count"]
            n_o = plan["order_count"]
            # approx 20% of non-orders are bounce
            n_non_order = n_s - n_o
            n_bounce = int(n_non_order * 0.20)
            total_non_order_browse_sessions += (n_non_order - n_bounce)

        # Baseline estimate of events
        # Ordering session: ~8.8 events
        # Bounce: 1 event
        # Browse: will absorb the difference to hit self.num_events exactly
        remaining_events_target = self.num_events
        remaining_browse_sessions = max(1, total_non_order_browse_sessions)

        # Process user plans
        for u_idx, plan in enumerate(user_plans):
            if plan["session_count"] == 0:
                continue

            user_sessions = generate_session_records_for_user(
                user_plan=plan,
                start_session_idx=session_counter,
                end_date=self.end_date,
                rng=rng_stream,
            )
            session_counter += len(user_sessions)

            user_city = plan["user"]["city"]
            city_rsts = restaurants_by_city.get(user_city, restaurants)

            for sess in user_sessions:
                order_dict = None
                order_items_list = None

                if sess["_is_order"] and total_orders_generated < self.num_orders:
                    chosen_rst = rng_stream.choice(city_rsts)
                    rst_id = chosen_rst["restaurant_id"]
                    rst_items = items_by_restaurant.get(rst_id, [])

                    order_dict, order_items_list, next_item_id = generate_single_order(
                        order_index=order_counter,
                        session_id=sess["session_id"],
                        user_id=sess["user_id"],
                        restaurant_id=rst_id,
                        session_start_dt=sess["_start_dt"],
                        session_duration_seconds=sess["duration_seconds"],
                        restaurant_menu_items=rst_items,
                        rng=rng_stream,
                        order_item_start_id=order_item_counter,
                    )
                    order_counter += 1
                    total_orders_generated += 1
                    total_items_generated += len(order_items_list)
                    order_item_counter = next_item_id

                    w_ord.writerow(order_dict)
                    w_item.writerows(order_items_list)

                # Determine exact budget for this session
                if order_dict is not None:
                    # Funnel size is determined by items + coupon
                    exact_budget = None
                elif sess.get("is_bounce", False):
                    exact_budget = 1
                else:
                    # Non-order browse session: dynamic exact budget
                    if remaining_browse_sessions > 1:
                        avg_budget = remaining_events_target // remaining_browse_sessions
                        exact_budget = max(2, min(14, avg_budget))
                        remaining_browse_sessions -= 1
                    else:
                        exact_budget = max(2, remaining_events_target)
                        remaining_browse_sessions = 0

                events_list, next_event_id = generate_events_for_session(
                    session=sess,
                    order=order_dict,
                    order_items=order_items_list,
                    city_restaurants=city_rsts,
                    restaurant_items_map=items_by_restaurant,
                    event_start_id=event_counter,
                    rng=rng_stream,
                    exact_event_count=exact_budget,
                )
                event_counter = next_event_id
                remaining_events_target -= len(events_list)

                w_sess.writerow(sess)
                w_evt.writerows(events_list)

            # Periodic progress update
            if (u_idx + 1) % 2500 == 0 or (u_idx + 1) == len(user_plans):
                elapsed = time.time() - start_time
                print(f"  Processed {u_idx + 1:,} / {len(user_plans):,} users "
                      f"({session_counter - 1:,} sessions, {total_orders_generated:,} orders, "
                      f"{event_counter - 1:,} events) [{elapsed:.1f}s]")

        f_sess.close()
        f_ord.close()
        f_item.close()
        f_evt.close()

        total_runtime = time.time() - start_time
        actual_sessions = session_counter - 1
        actual_orders = total_orders_generated
        actual_order_items = total_items_generated
        actual_events = event_counter - 1

        print(f"\nGeneration complete in {total_runtime:.2f} seconds.")
        print(f"Summary of Generated Raw Files:")
        files_info = {}
        for p in [users_file, rst_file, items_file, exp_file, sess_file, ord_file, item_file, evt_file]:
            size_mb = p.stat().st_size / (1024 * 1024)
            print(f"  {p.name:<28} : {size_mb:8.2f} MB")
            files_info[p.name] = {
                "path": str(p),
                "size_mb": round(size_mb, 2),
            }

        return {
            "runtime_seconds": round(total_runtime, 2),
            "users": len(users),
            "restaurants": len(restaurants),
            "menu_items": len(menu_items),
            "experiment_assignments": len(assignments),
            "sessions": actual_sessions,
            "orders": actual_orders,
            "order_items": actual_order_items,
            "events": actual_events,
            "files": files_info,
        }


def main():
    parser = argparse.ArgumentParser(description="BitePulse Synthetic Data Generation Engine")
    parser.add_argument(
        "--scale",
        choices=["full", "small"],
        default="full",
        help="Scale preset: 'full' (15k users, 1.2M events) or 'small' (100 users, 6.5k events)",
    )
    parser.add_argument("--seed", type=int, default=42, help="Deterministic random seed (default: 42)")
    parser.add_argument("--output-dir", type=str, default=None, help="Directory to output raw CSV files")
    parser.add_argument("--users", type=int, default=None, help="Custom override: number of users")
    parser.add_argument("--restaurants", type=int, default=None, help="Custom override: number of restaurants")
    parser.add_argument("--menu-items", type=int, default=None, help="Custom override: number of menu items")
    parser.add_argument("--sessions", type=int, default=None, help="Custom override: number of sessions")
    parser.add_argument("--events", type=int, default=None, help="Custom override: number of events")
    parser.add_argument("--orders", type=int, default=None, help="Custom override: number of orders")

    args = parser.parse_args()

    if args.scale == "small":
        generator = DataGenerator(
            output_dir=Path(args.output_dir) if args.output_dir else settings.DATA_RAW_DIR,
            seed=args.seed,
            num_users=args.users or 100,
            num_restaurants=args.restaurants or 15,
            num_menu_items=args.menu_items or 150,
            num_sessions=args.sessions or 1000,
            num_events=args.events or 6500,
            num_orders=args.orders or 300,
            num_assignments=100,
        )
    else:
        generator = DataGenerator(
            output_dir=Path(args.output_dir) if args.output_dir else settings.DATA_RAW_DIR,
            seed=args.seed,
            num_users=args.users,
            num_restaurants=args.restaurants,
            num_menu_items=args.menu_items,
            num_sessions=args.sessions,
            num_events=args.events,
            num_orders=args.orders,
        )

    generator.run()


if __name__ == "__main__":
    main()
