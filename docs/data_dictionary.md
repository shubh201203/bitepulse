# BitePulse — Data Dictionary & Entity Catalog

This document specifies the technical schema, field types, constraints, and business definitions for all entities in the BitePulse platform.

---

## 1. `dim_users`
- **Description:** Registered customer accounts and acquisition demographics.
- **Table Grain:** 1 row per unique user account.

| Column Name | Data Type | Constraint | Description |
| :--- | :--- | :--- | :--- |
| `user_id` | VARCHAR(36) / UUID | PRIMARY KEY | Unique customer identifier. |
| `signup_timestamp` | TIMESTAMP | NOT NULL | Date and time the account was registered. |
| `acquisition_channel` | VARCHAR(50) | NOT NULL | Marketing source (`Organic`, `Paid Search`, `Social Media`, `Referral`, `Influencer`). |
| `city` | VARCHAR(50) | NOT NULL | User primary operating city (e.g., `New York`, `Los Angeles`, `Chicago`, `Houston`, `Phoenix`). |
| `device_family` | VARCHAR(20) | NOT NULL | Primary hardware platform (`iOS`, `Android`, `Web`). |
| `user_status` | VARCHAR(20) | NOT NULL | Current account standing (`Active`, `At-Risk`, `Dormant`, `Churned`). |

---

## 2. `dim_restaurants`
- **Description:** Onboarded restaurant merchant partners.
- **Table Grain:** 1 row per partner restaurant location.

| Column Name | Data Type | Constraint | Description |
| :--- | :--- | :--- | :--- |
| `restaurant_id` | VARCHAR(36) / UUID | PRIMARY KEY | Unique restaurant merchant identifier. |
| `restaurant_name` | VARCHAR(100) | NOT NULL | Trading commercial name of the restaurant. |
| `cuisine_type` | VARCHAR(50) | NOT NULL | Primary culinary vertical (e.g., `Italian`, `Burgers`, `Asian`, `Mexican`, `Indian`, `Healthy`). |
| `pricing_tier` | VARCHAR(5) | NOT NULL | Price point classification (`$`, `$$`, `$$$`). |
| `city` | VARCHAR(50) | NOT NULL | City of physical kitchen location. |
| `commission_rate` | NUMERIC(4,3) | NOT NULL | BitePulse platform revenue cut (e.g., `0.150` to `0.250`). |
| `average_rating` | NUMERIC(3,2) | NOT NULL | Aggregate customer review score (1.00 to 5.00). |
| `is_active` | BOOLEAN | NOT NULL | Whether restaurant is actively accepting orders. |

---

## 3. `dim_menu_items`
- **Description:** Dishes and items available on restaurant menus.
- **Table Grain:** 1 row per menu item per restaurant.

| Column Name | Data Type | Constraint | Description |
| :--- | :--- | :--- | :--- |
| `item_id` | VARCHAR(36) / UUID | PRIMARY KEY | Unique menu dish identifier. |
| `restaurant_id` | VARCHAR(36) | FOREIGN KEY | Associated restaurant identifier (`dim_restaurants.restaurant_id`). |
| `item_name` | VARCHAR(100) | NOT NULL | Title of the menu item. |
| `item_category` | VARCHAR(50) | NOT NULL | Menu section (`Mains`, `Appetizers`, `Beverages`, `Desserts`). |
| `price` | NUMERIC(8,2) | NOT NULL | Retail item price before discounts. |
| `is_vegetarian` | BOOLEAN | NOT NULL | Dietary tag indicating vegetarian preparation. |

---

## 4. `fct_sessions`
- **Description:** User interaction and browsing sessions on the app or web portal.
- **Table Grain:** 1 row per continuous browsing session.

| Column Name | Data Type | Constraint | Description |
| :--- | :--- | :--- | :--- |
| `session_id` | VARCHAR(36) / UUID | PRIMARY KEY | Unique session identifier. |
| `user_id` | VARCHAR(36) | FOREIGN KEY | Associated user identifier (`dim_users.user_id`). |
| `session_start` | TIMESTAMP | NOT NULL | Timestamp when app was opened or page loaded. |
| `session_end` | TIMESTAMP | NOT NULL | Timestamp of last recorded event or session timeout. |
| `duration_seconds` | INTEGER | NOT NULL | Elapsed duration in seconds. |
| `platform` | VARCHAR(20) | NOT NULL | Client runtime platform (`iOS`, `Android`, `Web`). |
| `referrer_medium` | VARCHAR(50) | NOT NULL | Inbound traffic source (`Direct`, `Push Notification`, `Email`, `Search`). |
| `is_bounce` | BOOLEAN | NOT NULL | True if session had only 1 interaction event. |

---

## 5. `fct_events`
- **Description:** Granular behavioral clickstream events within sessions.
- **Table Grain:** 1 row per individual telemetry event.

| Column Name | Data Type | Constraint | Description |
| :--- | :--- | :--- | :--- |
| `event_id` | VARCHAR(36) / UUID | PRIMARY KEY | Unique telemetry event identifier. |
| `session_id` | VARCHAR(36) | FOREIGN KEY | Session during which event occurred. |
| `user_id` | VARCHAR(36) | FOREIGN KEY | User initiating the action. |
| `event_timestamp` | TIMESTAMP | NOT NULL | Precise timestamp of the event. |
| `event_type` | VARCHAR(50) | NOT NULL | Action type (`app_open`, `search_restaurant`, `view_restaurant`, `view_menu_item`, `add_to_cart`, `remove_from_cart`, `initiate_checkout`, `apply_coupon`, `order_confirmed`). |
| `screen_name` | VARCHAR(50) | NOT NULL | App screen location (`Home`, `Search`, `RestaurantPage`, `Cart`, `Checkout`, `OrderTracking`). |
| `restaurant_id` | VARCHAR(36) | NULLABLE FK | Contextual restaurant if applicable. |
| `item_id` | VARCHAR(36) | NULLABLE FK | Contextual menu item if applicable. |

---

## 6. `fct_orders`
- **Description:** Completed, cancelled, and refunded customer purchase transactions.
- **Table Grain:** 1 row per order placed.

| Column Name | Data Type | Constraint | Description |
| :--- | :--- | :--- | :--- |
| `order_id` | VARCHAR(36) / UUID | PRIMARY KEY | Unique order transaction identifier. |
| `session_id` | VARCHAR(36) | FOREIGN KEY | Browsing session in which order was submitted. |
| `user_id` | VARCHAR(36) | FOREIGN KEY | Customer placing the order. |
| `restaurant_id` | VARCHAR(36) | FOREIGN KEY | Fulfilling partner restaurant. |
| `order_timestamp` | TIMESTAMP | NOT NULL | Date and time order was submitted. |
| `delivery_timestamp` | TIMESTAMP | NULLABLE | Date and time order was delivered (null if cancelled). |
| `order_status` | VARCHAR(30) | NOT NULL | Final status (`delivered`, `cancelled_by_user`, `cancelled_by_restaurant`, `refunded`). |
| `subtotal_amount` | NUMERIC(10,2) | NOT NULL | Sum of menu items ordered. |
| `delivery_fee` | NUMERIC(6,2) | NOT NULL | Logistics charge applied. |
| `discount_amount` | NUMERIC(6,2) | NOT NULL | Promotion or coupon deduction. |
| `tip_amount` | NUMERIC(6,2) | NOT NULL | Courier gratuity. |
| `total_amount` | NUMERIC(10,2) | NOT NULL | Final charged amount: $\text{subtotal} + \text{fee} - \text{discount} + \text{tip}$. |
| `payment_method` | VARCHAR(30) | NOT NULL | Payment instrument (`Credit Card`, `UPI`, `Debit Card`, `Digital Wallet`). |
| `delivery_time_minutes`| INTEGER | NULLABLE | Duration from order submission to doorstep delivery. |

---

## 7. `fct_order_items`
- **Description:** Individual items that comprise an order.
- **Table Grain:** 1 row per item line inside an order.

| Column Name | Data Type | Constraint | Description |
| :--- | :--- | :--- | :--- |
| `order_item_id` | VARCHAR(36) / UUID | PRIMARY KEY | Unique line-item identifier. |
| `order_id` | VARCHAR(36) | FOREIGN KEY | Parent order identifier (`fct_orders.order_id`). |
| `item_id` | VARCHAR(36) | FOREIGN KEY | Catalog item identifier (`dim_menu_items.item_id`). |
| `quantity` | INTEGER | NOT NULL | Units of this item ordered ($\ge 1$). |
| `unit_price` | NUMERIC(8,2) | NOT NULL | Price per single unit at time of purchase. |
| `item_subtotal` | NUMERIC(10,2) | NOT NULL | Total for line item: $\text{quantity} \times \text{unit\_price}$. |

---

## 8. `fct_experiment_assignments`
- **Description:** User-level A/B experiment exposures.
- **Table Grain:** 1 row per user per experiment campaign.

| Column Name | Data Type | Constraint | Description |
| :--- | :--- | :--- | :--- |
| `assignment_id` | VARCHAR(36) / UUID | PRIMARY KEY | Unique assignment record identifier. |
| `user_id` | VARCHAR(36) | FOREIGN KEY | Target user identifier (`dim_users.user_id`). |
| `experiment_id` | VARCHAR(50) | NOT NULL | Experiment tracking key (e.g., `EXP_CHECKOUT_V2`). |
| `experiment_name` | VARCHAR(100) | NOT NULL | Human-readable title of the test campaign. |
| `variant` | VARCHAR(20) | NOT NULL | Allocated test branch (`control` vs. `treatment`). |
| `assigned_at` | TIMESTAMP | NOT NULL | Timestamp when user was exposed to the experiment. |

---

## 9. `dim_date`
- **Description:** Date dimension covering the operational analytics window.
- **Table Grain:** 1 row per calendar day.

| Column Name | Data Type | Constraint | Description |
| :--- | :--- | :--- | :--- |
| `date_key` | DATE | PRIMARY KEY | Date in `YYYY-MM-DD` format. |
| `year` | INTEGER | NOT NULL | Calendar year (e.g., `2025`). |
| `quarter` | INTEGER | NOT NULL | Quarter of the year (`1` to `4`). |
| `month` | INTEGER | NOT NULL | Month index (`1` to `12`). |
| `month_name` | VARCHAR(20) | NOT NULL | Full month string (`January`, `February`, etc.). |
| `day_of_month` | INTEGER | NOT NULL | Day index (`1` to `31`). |
| `day_name` | VARCHAR(20) | NOT NULL | Day of week (`Monday`, `Tuesday`, etc.). |
| `is_weekend` | BOOLEAN | NOT NULL | True if Saturday or Sunday. |
