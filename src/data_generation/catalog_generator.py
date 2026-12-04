"""Catalog generator for BitePulse: Partner restaurants and menu items."""

from __future__ import annotations

import random
from typing import Any, Dict, List, Tuple

# Indian Metro markets for BitePulse
CITIES = [
    "Bengaluru",
    "Mumbai",
    "Delhi NCR",
    "Hyderabad",
    "Chennai",
    "Kolkata",
    "Pune",
]

# Cuisine categories with representative realistic dish templates
CUISINES = [
    "North Indian",
    "Biryani",
    "South Indian",
    "Chinese",
    "Fast Food & Burgers",
    "Pizza & Italian",
    "Desserts & Bakery",
    "Healthy & Salads",
    "Mughlai",
]

# Sample realistic restaurant name components
RESTAURANT_PREFIXES = [
    "The Royal", "Grand", "Bawarchi", "Tandoori", "Flavors of", "Spice",
    "Urban", "Green", "Golden", "Delhi", "Punjab", "Bombay", "Madras",
    "Hyderabadi", "Bengal", "Empire", "Paradise", "Dakshin", "Chai &",
    "Curry", "Saffron", "Craving", "Street", "Rolls &", "Signature",
    "Little", "Amber", "Kabab", "Zaika", "Dawat"
]

RESTAURANT_BASES = [
    "Kitchen", "Dhaba", "Bistro", "Corner", "Express", "Darbar", "Bowl",
    "Plaza", "Point", "Treats", "Grill", "Hub", "Junction", "Box",
    "Stories", "Cafe", "Shack", "House", "Tavern", "Garden"
]

DISH_TEMPLATES: Dict[str, List[Tuple[str, str, float, bool]]] = {
    "North Indian": [
        ("Butter Chicken", "Mains", 349.0, False),
        ("Paneer Butter Masala", "Mains", 299.0, True),
        ("Dal Makhani", "Mains", 249.0, True),
        ("Garlic Naan (2 pcs)", "Mains", 99.0, True),
        ("Tandoori Roti (3 pcs)", "Mains", 79.0, True),
        ("Chicken Tikka (6 pcs)", "Appetizers", 319.0, False),
        ("Paneer Tikka (6 pcs)", "Appetizers", 279.0, True),
        ("Kadhai Paneer", "Mains", 289.0, True),
        ("Jeera Rice", "Mains", 159.0, True),
        ("Gulab Jamun (2 pcs)", "Desserts", 89.0, True),
        ("Sweet Lassi", "Beverages", 79.0, True),
        ("Masala Chaas", "Beverages", 59.0, True),
        ("Palak Paneer", "Mains", 279.0, True),
        ("Murg Malai Tikka", "Appetizers", 339.0, False),
        ("Tandoori Chicken (Half)", "Appetizers", 329.0, False),
    ],
    "Biryani": [
        ("Hyderabadi Chicken Dum Biryani", "Mains", 329.0, False),
        ("Special Mutton Biryani", "Mains", 449.0, False),
        ("Paneer Dum Biryani", "Mains", 269.0, True),
        ("Veg Biryani with Salan", "Mains", 239.0, True),
        ("Chicken 65 (Boneless)", "Appetizers", 289.0, False),
        ("Mirchi Ka Salan", "Mains", 119.0, True),
        ("Boondi Raita", "Appetizers", 69.0, True),
        ("Double Ka Meetha", "Desserts", 99.0, True),
        ("Kolkata Chicken Biryani", "Mains", 339.0, False),
        ("Egg Biryani", "Mains", 249.0, False),
        ("Kebab Platter", "Appetizers", 399.0, False),
        ("Thums Up (500ml)", "Beverages", 45.0, True),
        ("Mint Lime Soda", "Beverages", 69.0, True),
        ("Shahi Tukda", "Desserts", 109.0, True),
        ("Mutton Pepper Fry", "Appetizers", 389.0, False),
    ],
    "South Indian": [
        ("Masala Dosa", "Mains", 129.0, True),
        ("Ghee Roast Masala Dosa", "Mains", 159.0, True),
        ("Idli Sambar (3 pcs)", "Mains", 89.0, True),
        ("Medu Vada (2 pcs)", "Appetizers", 99.0, True),
        ("Onion Rava Dosa", "Mains", 149.0, True),
        ("Curd Rice with Pomegranate", "Mains", 119.0, True),
        ("Filter Coffee (Traditional)", "Beverages", 59.0, True),
        ("Poori Masala (3 pcs)", "Mains", 119.0, True),
        ("Rava Kesari", "Desserts", 79.0, True),
        ("Chettinad Chicken Curry", "Mains", 329.0, False),
        ("Fish Fry (Seer Fish)", "Appetizers", 349.0, False),
        ("Chicken Sukka", "Appetizers", 299.0, False),
        ("Buttermilk", "Beverages", 49.0, True),
        ("Appam with Stew (2 pcs)", "Mains", 169.0, True),
        ("Mysore Pak", "Desserts", 89.0, True),
    ],
    "Chinese": [
        ("Veg Hakka Noodles", "Mains", 219.0, True),
        ("Chicken Fried Rice", "Mains", 269.0, False),
        ("Chilli Chicken Gravy", "Mains", 309.0, False),
        ("Veg Manchurian Dry", "Appetizers", 229.0, True),
        ("Crispy Corn Pepper Salt", "Appetizers", 209.0, True),
        ("Schezwan Chicken Noodles", "Mains", 279.0, False),
        ("Steam Chicken Momos (6 pcs)", "Appetizers", 179.0, False),
        ("Fried Veg Momos (6 pcs)", "Appetizers", 159.0, True),
        ("Hot & Sour Chicken Soup", "Appetizers", 149.0, False),
        ("Manchow Soup Veg", "Appetizers", 129.0, True),
        ("Spring Rolls (4 pcs)", "Appetizers", 189.0, True),
        ("Darsaan with Ice Cream", "Desserts", 129.0, True),
        ("Ice Tea Peach", "Beverages", 89.0, True),
        ("Kung Pao Chicken", "Mains", 329.0, False),
        ("Chilli Garlic Fried Rice", "Mains", 249.0, True),
    ],
    "Fast Food & Burgers": [
        ("Crispy Chicken Burger", "Mains", 189.0, False),
        ("Classic Veg Burger", "Mains", 139.0, True),
        ("Peri Peri French Fries", "Appetizers", 119.0, True),
        ("Chicken Popcorn Large", "Appetizers", 219.0, False),
        ("Cheesy Jalapeno Nuggets", "Appetizers", 149.0, True),
        ("Smoky BBQ Bacon Burger", "Mains", 249.0, False),
        ("Crispy Fried Chicken (2 pcs)", "Mains", 229.0, False),
        ("Thick Chocolate Milkshake", "Beverages", 139.0, True),
        ("Classic Cold Coffee", "Beverages", 119.0, True),
        ("Onion Rings (8 pcs)", "Appetizers", 129.0, True),
        ("Veg Supreme Wrap", "Mains", 169.0, True),
        ("Grilled Chicken Wrap", "Mains", 209.0, False),
        ("Soft Serve Sundae", "Desserts", 89.0, True),
        ("Hot Wings (4 pcs)", "Appetizers", 199.0, False),
        ("Choco Lava Cake", "Desserts", 99.0, True),
    ],
    "Pizza & Italian": [
        ("Margherita Pizza (10 inch)", "Mains", 299.0, True),
        ("Farmhouse Veg Pizza (10 inch)", "Mains", 379.0, True),
        ("BBQ Chicken Pizza (10 inch)", "Mains", 449.0, False),
        ("Pepperoni Pizza (10 inch)", "Mains", 499.0, False),
        ("Garlic Bread with Cheese", "Appetizers", 159.0, True),
        ("Creamy Alfredo Pasta Veg", "Mains", 289.0, True),
        ("Spicy Arrabbiata Pasta Chicken", "Mains", 339.0, False),
        ("Cheesy Stuffed Garlic Bread", "Appetizers", 189.0, True),
        ("Tiramisu Slice", "Desserts", 189.0, True),
        ("Red Velvet Pastry", "Desserts", 149.0, True),
        ("Classic Lemonade", "Beverages", 79.0, True),
        ("Coke Zero (300ml can)", "Beverages", 50.0, True),
        ("Pesto Pasta", "Mains", 319.0, True),
        ("Chicken Bruschetta", "Appetizers", 229.0, False),
        ("Four Cheese Pizza", "Mains", 469.0, True),
    ],
    "Desserts & Bakery": [
        ("Belgian Chocolate Waffle", "Desserts", 189.0, True),
        ("Nutella Brownie with Fudge", "Desserts", 169.0, True),
        ("Gulab Jamun with Ice Cream", "Desserts", 119.0, True),
        ("Rasmalai (2 pcs)", "Desserts", 109.0, True),
        ("Classic New York Cheesecake", "Desserts", 229.0, True),
        ("Choco Lava Cup", "Desserts", 99.0, True),
        ("Mango Kulfi Falooda", "Desserts", 149.0, True),
        ("Red Velvet Jar Cake", "Desserts", 159.0, True),
        ("Blueberry Muffin", "Desserts", 99.0, True),
        ("Cold Brew Coffee", "Beverages", 129.0, True),
        ("Hot Chocolate", "Beverages", 149.0, True),
        ("Churros with Chocolate Dip", "Desserts", 179.0, True),
        ("Carrot Walnut Cake", "Desserts", 139.0, True),
        ("Pista Kulfi Stick", "Desserts", 69.0, True),
        ("Oreo Thickshake", "Beverages", 159.0, True),
    ],
    "Healthy & Salads": [
        ("Grilled Chicken Protein Bowl", "Mains", 349.0, False),
        ("Paneer Tikka Quinoa Bowl", "Mains", 299.0, True),
        ("Mediterranean Greek Salad", "Appetizers", 249.0, True),
        ("Avocado & Roasted Chickpea Salad", "Mains", 289.0, True),
        ("Sprouted Moong & Corn Salad", "Appetizers", 159.0, True),
        ("Cold Pressed Orange Juice", "Beverages", 129.0, True),
        ("Green Detox Smoothie", "Beverages", 149.0, True),
        ("Grilled Tofu Brown Rice Bowl", "Mains", 289.0, True),
        ("Almond Milk Berry Shake", "Beverages", 169.0, True),
        ("Hummus with Pita & Olives", "Appetizers", 219.0, True),
        ("Steamed Edamame with Sea Salt", "Appetizers", 199.0, True),
        ("Fruit Nut Parfait", "Desserts", 169.0, True),
        ("Grilled Chicken Caesar Salad", "Mains", 329.0, False),
        ("Beetroot Carrot Cold Juice", "Beverages", 119.0, True),
        ("Granola Yogurt Bowl", "Desserts", 179.0, True),
    ],
    "Mughlai": [
        ("Murg Musallam (Half)", "Mains", 449.0, False),
        ("Mutton Rogan Josh", "Mains", 479.0, False),
        ("Chicken Korma Shahi", "Mains", 389.0, False),
        ("Galouti Kebab (4 pcs)", "Appetizers", 369.0, False),
        ("Kakori Kebab (4 pcs)", "Appetizers", 389.0, False),
        ("Paneer Pasanda", "Mains", 319.0, True),
        ("Khamiri Roti (2 pcs)", "Mains", 89.0, True),
        ("Roomali Roti (2 pcs)", "Mains", 79.0, True),
        ("Shahi Tukda Special", "Desserts", 129.0, True),
        ("Phirni in Clay Pot", "Desserts", 99.0, True),
        ("Mughlai Paratha Chicken", "Mains", 269.0, False),
        ("Kesar Badam Milk", "Beverages", 119.0, True),
        ("Reshmi Kebab (6 pcs)", "Appetizers", 349.0, False),
        ("Subz Handi Biryani", "Mains", 279.0, True),
        ("Mutton Boti Kebab", "Appetizers", 429.0, False),
    ],
}


def generate_restaurants(num_restaurants: int, seed: int = 42) -> List[Dict[str, Any]]:
    """Generate deterministic partner restaurants across Indian metro markets."""
    rng = random.Random(seed)
    restaurants: List[Dict[str, Any]] = []
    generated_names = set()

    for idx in range(1, num_restaurants + 1):
        restaurant_id = f"RST-{idx:05d}"
        city = rng.choice(CITIES)
        cuisine = rng.choice(CUISINES)

        # Generate unique realistic restaurant name
        attempts = 0
        while attempts < 1000:
            prefix = rng.choice(RESTAURANT_PREFIXES)
            base = rng.choice(RESTAURANT_BASES)
            name_candidate = f"{prefix} {base}"
            if name_candidate not in generated_names:
                generated_names.add(name_candidate)
                restaurant_name = name_candidate
                break
            # Fallback with city or vertical
            name_candidate = f"{prefix} {cuisine} {base}"
            if name_candidate not in generated_names:
                generated_names.add(name_candidate)
                restaurant_name = name_candidate
                break
            attempts += 1
        else:
            restaurant_name = f"{cuisine} Delight {city} #{idx}"

        # Pricing tier: 30% Budget ($/₹), 50% Mid-Range ($$/₹₹), 20% Premium ($$$/₹₹₹)
        pricing_tier = rng.choices(["$", "$$", "$$$"], weights=[0.30, 0.50, 0.20])[0]

        # Commission rate between 15.0% and 25.0%
        commission_rate = round(rng.uniform(0.150, 0.250), 3)

        # Rating between 3.20 and 4.90
        average_rating = round(rng.uniform(3.20, 4.90), 2)

        # Active flag: 95% active, 5% inactive/churned partner
        is_active = rng.random() < 0.95

        restaurants.append({
            "restaurant_id": restaurant_id,
            "restaurant_name": restaurant_name,
            "city": city,
            "cuisine_type": cuisine,
            "pricing_tier": pricing_tier,
            "commission_rate": commission_rate,
            "average_rating": average_rating,
            "is_active": is_active,
        })

    return restaurants


def generate_menu_items(
    restaurants: List[Dict[str, Any]],
    target_item_count: int,
    seed: int = 42,
) -> List[Dict[str, Any]]:
    """Generate catalog menu items partitioned strictly by restaurant and cuisine."""
    rng = random.Random(seed + 1)
    menu_items: List[Dict[str, Any]] = []
    num_restaurants = len(restaurants)

    if num_restaurants == 0:
        return []

    # Calculate base items per restaurant to reach target_item_count
    base_per_rst = target_item_count // num_restaurants
    remainder = target_item_count % num_restaurants

    item_counter = 1
    for r_idx, rst in enumerate(restaurants):
        rst_id = rst["restaurant_id"]
        cuisine = rst["cuisine_type"]
        tier = rst["pricing_tier"]

        # Tier price multipliers: $ = 0.85x, $$ = 1.0x, $$$ = 1.35x
        tier_mult = 0.85 if tier == "$" else (1.35 if tier == "$$$" else 1.0)

        templates = DISH_TEMPLATES.get(cuisine, DISH_TEMPLATES["North Indian"])
        items_for_this = base_per_rst + (1 if r_idx < remainder else 0)

        # Pick items from templates with slight price variations
        for i in range(items_for_this):
            template = templates[i % len(templates)]
            dish_name, category, base_price, is_veg = template

            # Add prefix if repeated in a large menu
            cycle = i // len(templates)
            name_prefix = ""
            if cycle == 1:
                name_prefix = "Special "
            elif cycle >= 2:
                name_prefix = f"Chef's Choice #{cycle} "
            item_name = f"{name_prefix}{dish_name}"

            # Calculate price in positive INR with realistic rounding to whole or .50 rupees
            varied_price = base_price * tier_mult * rng.uniform(0.92, 1.10)
            final_price = round(round(varied_price * 2) / 2, 2)
            if final_price < 20.0:
                final_price = 20.0

            menu_items.append({
                "item_id": f"ITM-{item_counter:06d}",
                "restaurant_id": rst_id,
                "item_name": item_name,
                "item_category": category,
                "price": final_price,
                "is_vegetarian": is_veg,
            })
            item_counter += 1

    return menu_items
