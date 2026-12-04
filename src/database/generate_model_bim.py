"""Generator for Power BI Tabular Model definition (model.bim)."""

import json
from pathlib import Path


def build_model_bim() -> dict:
    # Read Power Query M queries
    all_m = Path("powerbi/power_query_m/all_queries.m").read_text(encoding="utf-8")

    # Tables schema definitions
    tables = [
        {
            "name": "_Measures",
            "lineageTag": "measures-table-lineage",
            "columns": [
                {
                    "name": "RowId",
                    "dataType": "int64",
                    "isHidden": True,
                    "sourceColumn": "RowId"
                }
            ],
            "partitions": [
                {
                    "name": "_Measures-Partition",
                    "mode": "import",
                    "source": {
                        "type": "m",
                        "expression": [
                            "let",
                            "    Source = Table.FromRows(Json.Document(Binary.Decompress(Binary.FromText(\"i45WMlSKjQUA\", BinaryEncoding.Base64), Compression.Deflate)), let _t = ((type nullable text) meta [Serialized.Text = true]) in type table [RowId = _t]),",
                            "    #\"Changed Type\" = Table.TransformColumnTypes(Source,{{\"RowId\", Int64.Type}})",
                            "in",
                            "    #\"Changed Type\""
                        ]
                    }
                }
            ],
            "measures": [
                # Executive KPIs
                {
                    "name": "Placed Orders",
                    "expression": "COUNTROWS('fct_orders')",
                    "formatString": "#,##0",
                    "displayFolder": "_Executive KPIs"
                },
                {
                    "name": "Delivered Orders",
                    "expression": "CALCULATE(COUNTROWS('fct_orders'), 'fct_orders'[order_status] = \"delivered\")",
                    "formatString": "#,##0",
                    "displayFolder": "_Executive KPIs"
                },
                {
                    "name": "User Cancelled Orders",
                    "expression": "CALCULATE(COUNTROWS('fct_orders'), 'fct_orders'[order_status] = \"cancelled_by_user\")",
                    "formatString": "#,##0",
                    "displayFolder": "_Executive KPIs"
                },
                {
                    "name": "Restaurant Cancelled Orders",
                    "expression": "CALCULATE(COUNTROWS('fct_orders'), 'fct_orders'[order_status] = \"cancelled_by_restaurant\")",
                    "formatString": "#,##0",
                    "displayFolder": "_Executive KPIs"
                },
                {
                    "name": "Refunded Orders",
                    "expression": "CALCULATE(COUNTROWS('fct_orders'), 'fct_orders'[order_status] = \"refunded\")",
                    "formatString": "#,##0",
                    "displayFolder": "_Executive KPIs"
                },
                {
                    "name": "Fulfillment Rate %",
                    "expression": "DIVIDE([Delivered Orders], [Placed Orders], 0)",
                    "formatString": "0.00%",
                    "displayFolder": "_Executive KPIs"
                },
                {
                    "name": "User Cancellation Rate %",
                    "expression": "DIVIDE([User Cancelled Orders], [Placed Orders], 0)",
                    "formatString": "0.00%",
                    "displayFolder": "_Executive KPIs"
                },
                {
                    "name": "Restaurant Cancellation Rate %",
                    "expression": "DIVIDE([Restaurant Cancelled Orders], [Placed Orders], 0)",
                    "formatString": "0.00%",
                    "displayFolder": "_Executive KPIs"
                },
                {
                    "name": "Refund Rate %",
                    "expression": "DIVIDE([Refunded Orders], [Placed Orders], 0)",
                    "formatString": "0.00%",
                    "displayFolder": "_Executive KPIs"
                },
                {
                    "name": "Placed Gross Subtotal",
                    "expression": "SUM('fct_orders'[subtotal_amount])",
                    "formatString": "\"₹\"#,##0.00",
                    "displayFolder": "_Executive KPIs"
                },
                {
                    "name": "Delivered Revenue (GMV)",
                    "expression": "CALCULATE(SUM('fct_orders'[subtotal_amount]), 'fct_orders'[order_status] = \"delivered\")",
                    "formatString": "\"₹\"#,##0.00",
                    "displayFolder": "_Executive KPIs"
                },
                {
                    "name": "Customer Billed Total",
                    "expression": "SUM('fct_orders'[total_amount])",
                    "formatString": "\"₹\"#,##0.00",
                    "displayFolder": "_Executive KPIs"
                },
                {
                    "name": "Delivery Fees",
                    "expression": "SUM('fct_orders'[delivery_fee])",
                    "formatString": "\"₹\"#,##0.00",
                    "displayFolder": "_Executive KPIs"
                },
                {
                    "name": "Discounts Deducted",
                    "expression": "SUM('fct_orders'[discount_amount])",
                    "formatString": "\"₹\"#,##0.00",
                    "displayFolder": "_Executive KPIs"
                },
                {
                    "name": "Courier Tips",
                    "expression": "SUM('fct_orders'[tip_amount])",
                    "formatString": "\"₹\"#,##0.00",
                    "displayFolder": "_Executive KPIs"
                },
                {
                    "name": "Platform Commission",
                    "expression": "SUM('fct_orders'[platform_commission])",
                    "formatString": "\"₹\"#,##0.00",
                    "displayFolder": "_Executive KPIs"
                },
                {
                    "name": "Effective Take Rate %",
                    "expression": "DIVIDE([Platform Commission], [Delivered Revenue (GMV)], 0)",
                    "formatString": "0.00%",
                    "displayFolder": "_Executive KPIs"
                },
                {
                    "name": "Average Order Value (AOV)",
                    "expression": "DIVIDE([Delivered Revenue (GMV)], [Delivered Orders], 0)",
                    "formatString": "\"₹\"#,##0.00",
                    "displayFolder": "_Executive KPIs"
                },
                {
                    "name": "Avg Customer Spend per Order",
                    "expression": "DIVIDE([Customer Billed Total], [Placed Orders], 0)",
                    "formatString": "\"₹\"#,##0.00",
                    "displayFolder": "_Executive KPIs"
                },

                # Customer Analytics
                {
                    "name": "Registered Customers",
                    "expression": "DISTINCTCOUNT('dim_users'[user_id])",
                    "formatString": "#,##0",
                    "displayFolder": "_Customer Analytics"
                },
                {
                    "name": "Ordering Customers",
                    "expression": "CALCULATE(DISTINCTCOUNT('fct_orders'[user_id]), NOT(ISBLANK('fct_orders'[user_id])))",
                    "formatString": "#,##0",
                    "displayFolder": "_Customer Analytics"
                },
                {
                    "name": "Customer Activation Rate %",
                    "expression": "DIVIDE([Ordering Customers], [Registered Customers], 0)",
                    "formatString": "0.00%",
                    "displayFolder": "_Customer Analytics"
                },
                {
                    "name": "Single-Order Customers",
                    "expression": "COUNTROWS(FILTER(VALUES('dim_users'[user_id]), CALCULATE(COUNTROWS('fct_orders')) = 1))",
                    "formatString": "#,##0",
                    "displayFolder": "_Customer Analytics"
                },
                {
                    "name": "Repeat Customers",
                    "expression": "COUNTROWS(FILTER(VALUES('dim_users'[user_id]), CALCULATE(COUNTROWS('fct_orders')) > 1))",
                    "formatString": "#,##0",
                    "displayFolder": "_Customer Analytics"
                },
                {
                    "name": "Repeat Customer Rate %",
                    "expression": "DIVIDE([Repeat Customers], [Ordering Customers], 0)",
                    "formatString": "0.00%",
                    "displayFolder": "_Customer Analytics"
                },
                {
                    "name": "Monthly Repeat Customers",
                    "expression": "VAR MaxPeriodDate = MAX('dim_date'[Date]) VAR ActiveDeliveredUsers = CALCULATETABLE(VALUES('fct_orders'[user_id]), 'fct_orders'[order_status] = \"delivered\") RETURN COUNTROWS(FILTER(ActiveDeliveredUsers, CALCULATE(COUNTROWS('fct_orders'), FILTER(ALL('dim_date'), 'dim_date'[Date] <= MaxPeriodDate), 'fct_orders'[order_status] = \"delivered\") >= 2))",
                    "formatString": "#,##0",
                    "displayFolder": "_Customer Analytics"
                },
                {
                    "name": "Orders per Customer",
                    "expression": "DIVIDE([Placed Orders], [Ordering Customers], 0)",
                    "formatString": "0.00",
                    "displayFolder": "_Customer Analytics"
                },
                {
                    "name": "Delivered Revenue per Ordering Customer",
                    "expression": "DIVIDE([Delivered Revenue (GMV)], [Ordering Customers], 0)",
                    "formatString": "\"₹\"#,##0.00",
                    "displayFolder": "_Customer Analytics"
                },

                # Restaurant & Menu
                {
                    "name": "Active Restaurants",
                    "expression": "CALCULATE(DISTINCTCOUNT('dim_restaurants'[restaurant_id]), 'dim_restaurants'[is_active] = TRUE())",
                    "formatString": "#,##0",
                    "displayFolder": "_Restaurant & Menu"
                },
                {
                    "name": "Total Menu Items",
                    "expression": "CALCULATE(DISTINCTCOUNT('dim_menu_items'[item_id]), TREATAS(VALUES('dim_restaurants'[restaurant_id]), 'dim_menu_items'[restaurant_id]))",
                    "formatString": "#,##0",
                    "displayFolder": "_Restaurant & Menu"
                },
                {
                    "name": "Units Ordered",
                    "expression": "SUM('fct_order_items'[quantity])",
                    "formatString": "#,##0",
                    "displayFolder": "_Restaurant & Menu"
                },
                {
                    "name": "Units Delivered",
                    "expression": "CALCULATE(SUM('fct_order_items'[quantity]), 'fct_orders'[order_status] = \"delivered\")",
                    "formatString": "#,##0",
                    "displayFolder": "_Restaurant & Menu"
                },
                {
                    "name": "Delivered Item Revenue",
                    "expression": "CALCULATE(SUM('fct_order_items'[item_subtotal]), 'fct_orders'[order_status] = \"delivered\")",
                    "formatString": "\"₹\"#,##0.00",
                    "displayFolder": "_Restaurant & Menu"
                },
                {
                    "name": "Restaurant Commission Contribution %",
                    "expression": "DIVIDE([Platform Commission], CALCULATE([Platform Commission], ALLSELECTED('dim_restaurants')), 0)",
                    "formatString": "0.00%",
                    "displayFolder": "_Restaurant & Menu"
                },
                {
                    "name": "Restaurant Rank by GMV",
                    "expression": "IF(HASONEVALUE('dim_restaurants'[restaurant_name]), RANKX(ALLSELECTED('dim_restaurants'), [Delivered Revenue (GMV)], , DESC, Dense))",
                    "formatString": "#,##0",
                    "displayFolder": "_Restaurant & Menu"
                },

                # Funnel & Engagement
                {
                    "name": "Total Sessions",
                    "expression": "COUNTROWS('fct_sessions')",
                    "formatString": "#,##0",
                    "displayFolder": "_Funnel & Engagement"
                },
                {
                    "name": "Bounce Sessions",
                    "expression": "CALCULATE(COUNTROWS('fct_sessions'), 'fct_sessions'[is_bounce] = TRUE())",
                    "formatString": "#,##0",
                    "displayFolder": "_Funnel & Engagement"
                },
                {
                    "name": "Bounce Rate %",
                    "expression": "DIVIDE([Bounce Sessions], [Total Sessions], 0)",
                    "formatString": "0.00%",
                    "displayFolder": "_Funnel & Engagement"
                },
                {
                    "name": "Avg Session Duration (sec)",
                    "expression": "AVERAGE('fct_sessions'[duration_seconds])",
                    "formatString": "#,##0.0",
                    "displayFolder": "_Funnel & Engagement"
                },
                {
                    "name": "Funnel Stage 1 (App Open)",
                    "expression": "CALCULATE(DISTINCTCOUNT('fct_events'[session_id]), 'fct_events'[event_type] = \"app_open\")",
                    "formatString": "#,##0",
                    "displayFolder": "_Funnel & Engagement"
                },
                {
                    "name": "Funnel Stage 2 (View Restaurant)",
                    "expression": "CALCULATE(DISTINCTCOUNT('fct_events'[session_id]), 'fct_events'[event_type] = \"view_restaurant\")",
                    "formatString": "#,##0",
                    "displayFolder": "_Funnel & Engagement"
                },
                {
                    "name": "Funnel Stage 3 (View Menu Item)",
                    "expression": "CALCULATE(DISTINCTCOUNT('fct_events'[session_id]), 'fct_events'[event_type] = \"view_menu_item\")",
                    "formatString": "#,##0",
                    "displayFolder": "_Funnel & Engagement"
                },
                {
                    "name": "Funnel Stage 4 (Add to Cart)",
                    "expression": "CALCULATE(DISTINCTCOUNT('fct_events'[session_id]), 'fct_events'[event_type] = \"add_to_cart\")",
                    "formatString": "#,##0",
                    "displayFolder": "_Funnel & Engagement"
                },
                {
                    "name": "Funnel Stage 5 (Initiate Checkout)",
                    "expression": "CALCULATE(DISTINCTCOUNT('fct_events'[session_id]), 'fct_events'[event_type] = \"initiate_checkout\")",
                    "formatString": "#,##0",
                    "displayFolder": "_Funnel & Engagement"
                },
                {
                    "name": "Funnel Stage 6 (Order Confirmed)",
                    "expression": "CALCULATE(DISTINCTCOUNT('fct_events'[session_id]), 'fct_events'[event_type] = \"order_confirmed\")",
                    "formatString": "#,##0",
                    "displayFolder": "_Funnel & Engagement"
                },
                {
                    "name": "Session Conversion Rate %",
                    "expression": "DIVIDE([Funnel Stage 6 (Order Confirmed)], [Total Sessions], 0)",
                    "formatString": "0.00%",
                    "displayFolder": "_Funnel & Engagement"
                },
                {
                    "name": "Cart to Checkout Conversion %",
                    "expression": "DIVIDE([Funnel Stage 5 (Initiate Checkout)], [Funnel Stage 4 (Add to Cart)], 0)",
                    "formatString": "0.00%",
                    "displayFolder": "_Funnel & Engagement"
                },
                {
                    "name": "Checkout Abandonment Rate %",
                    "expression": "DIVIDE([Funnel Stage 5 (Initiate Checkout)] - [Funnel Stage 6 (Order Confirmed)], [Funnel Stage 5 (Initiate Checkout)], 0)",
                    "formatString": "0.00%",
                    "displayFolder": "_Funnel & Engagement"
                },
                {
                    "name": "GMV per Session",
                    "expression": "DIVIDE([Delivered Revenue (GMV)], [Total Sessions], 0)",
                    "formatString": "\"₹\"#,##0.00",
                    "displayFolder": "_Funnel & Engagement"
                },

                # Delivery Operations
                {
                    "name": "Avg Delivery Time (mins)",
                    "expression": "CALCULATE(AVERAGE('fct_orders'[delivery_time_minutes]), NOT(ISBLANK('fct_orders'[delivery_time_minutes])))",
                    "formatString": "0.0",
                    "displayFolder": "_Delivery Operations"
                },
                {
                    "name": "Median Delivery Time (mins)",
                    "expression": "CALCULATE(MEDIAN('fct_orders'[delivery_time_minutes]), NOT(ISBLANK('fct_orders'[delivery_time_minutes])))",
                    "formatString": "0.0",
                    "displayFolder": "_Delivery Operations"
                },
                {
                    "name": "SLA Delivery Under 45m %",
                    "expression": "VAR Fulfilled = CALCULATE(COUNTROWS('fct_orders'), NOT(ISBLANK('fct_orders'[delivery_time_minutes]))) VAR Under45 = CALCULATE(COUNTROWS('fct_orders'), 'fct_orders'[delivery_time_minutes] <= 45) RETURN DIVIDE(Under45, Fulfilled, 0)",
                    "formatString": "0.00%",
                    "displayFolder": "_Delivery Operations"
                },
                {
                    "name": "Extreme Delivery Delay Over 60m %",
                    "expression": "VAR Fulfilled = CALCULATE(COUNTROWS('fct_orders'), NOT(ISBLANK('fct_orders'[delivery_time_minutes]))) VAR Over60 = CALCULATE(COUNTROWS('fct_orders'), 'fct_orders'[delivery_time_minutes] > 60) RETURN DIVIDE(Over60, Fulfilled, 0)",
                    "formatString": "0.00%",
                    "displayFolder": "_Delivery Operations"
                },

                # Experimentation
                {
                    "name": "Assigned Users",
                    "expression": "SUM('agg_experiment_results'[assigned_users])",
                    "formatString": "#,##0",
                    "displayFolder": "_Experimentation"
                },
                {
                    "name": "Converted Experiment Users",
                    "expression": "SUM('agg_experiment_results'[converted_users])",
                    "formatString": "#,##0",
                    "displayFolder": "_Experimentation"
                },
                {
                    "name": "Experiment Conversion Rate %",
                    "expression": "DIVIDE([Converted Experiment Users], [Assigned Users], 0)",
                    "formatString": "0.00%",
                    "displayFolder": "_Experimentation"
                },
                {
                    "name": "Control Conversion Rate %",
                    "expression": "CALCULATE([Experiment Conversion Rate %], 'agg_experiment_results'[variant] = \"control\")",
                    "formatString": "0.00%",
                    "displayFolder": "_Experimentation"
                },
                {
                    "name": "Treatment Conversion Rate %",
                    "expression": "CALCULATE([Experiment Conversion Rate %], 'agg_experiment_results'[variant] = \"treatment\")",
                    "formatString": "0.00%",
                    "displayFolder": "_Experimentation"
                },
                {
                    "name": "Absolute Conversion Difference %",
                    "expression": "[Treatment Conversion Rate %] - [Control Conversion Rate %]",
                    "formatString": "+0.00%;-0.00%;0.00%",
                    "displayFolder": "_Experimentation"
                },
                {
                    "name": "Relative Uplift %",
                    "expression": "DIVIDE([Absolute Conversion Difference %], [Control Conversion Rate %], 0)",
                    "formatString": "+0.00%;-0.00%;0.00%",
                    "displayFolder": "_Experimentation"
                },

                # Time Intelligence
                {
                    "name": "Delivered GMV MTD",
                    "expression": "TOTALMTD([Delivered Revenue (GMV)], 'dim_date'[Date])",
                    "formatString": "\"₹\"#,##0.00",
                    "displayFolder": "_Time Intelligence"
                },
                {
                    "name": "Delivered GMV YTD",
                    "expression": "TOTALYTD([Delivered Revenue (GMV)], 'dim_date'[Date])",
                    "formatString": "\"₹\"#,##0.00",
                    "displayFolder": "_Time Intelligence"
                },
                {
                    "name": "Delivered GMV Prior Month",
                    "expression": "CALCULATE([Delivered Revenue (GMV)], PREVIOUSMONTH('dim_date'[Date]))",
                    "formatString": "\"₹\"#,##0.00",
                    "displayFolder": "_Time Intelligence"
                },
                {
                    "name": "Delivered GMV MoM Growth %",
                    "expression": "VAR Cur = [Delivered Revenue (GMV)] VAR Pri = [Delivered GMV Prior Month] RETURN DIVIDE(Cur - Pri, Pri, 0)",
                    "formatString": "+0.00%;-0.00%;0.00%",
                    "displayFolder": "_Time Intelligence"
                },
                {
                    "name": "Placed Orders Prior Month",
                    "expression": "CALCULATE([Placed Orders], PREVIOUSMONTH('dim_date'[Date]))",
                    "formatString": "#,##0",
                    "displayFolder": "_Time Intelligence"
                },
                {
                    "name": "Placed Orders MoM Growth %",
                    "expression": "VAR Cur = [Placed Orders] VAR Pri = [Placed Orders Prior Month] RETURN DIVIDE(Cur - Pri, Pri, 0)",
                    "formatString": "+0.00%;-0.00%;0.00%",
                    "displayFolder": "_Time Intelligence"
                }
            ]
        },
        # dim_date
        {
            "name": "dim_date",
            "dataCategory": "Time",
            "columns": [
                {"name": "Date", "dataType": "dateTime", "isKey": True, "sourceColumn": "Date"},
                {"name": "DateKey", "dataType": "int64", "sourceColumn": "DateKey"},
                {"name": "Year", "dataType": "int64", "sourceColumn": "Year"},
                {"name": "QuarterNumber", "dataType": "int64", "sourceColumn": "QuarterNumber"},
                {"name": "Quarter", "dataType": "string", "sourceColumn": "Quarter"},
                {"name": "YearQuarter", "dataType": "string", "sourceColumn": "YearQuarter"},
                {"name": "MonthNumber", "dataType": "int64", "sourceColumn": "MonthNumber"},
                {"name": "MonthName", "dataType": "string", "sortByColumn": "MonthNumber", "sourceColumn": "MonthName"},
                {"name": "MonthShort", "dataType": "string", "sortByColumn": "MonthNumber", "sourceColumn": "MonthShort"},
                {"name": "YearMonth", "dataType": "string", "sortByColumn": "YearMonthSort", "sourceColumn": "YearMonth"},
                {"name": "YearMonthSort", "dataType": "int64", "sourceColumn": "YearMonthSort"},
                {"name": "DayOfMonth", "dataType": "int64", "sourceColumn": "DayOfMonth"},
                {"name": "DayOfWeekNumber", "dataType": "int64", "sourceColumn": "DayOfWeekNumber"},
                {"name": "DayOfWeekName", "dataType": "string", "sortByColumn": "DayOfWeekNumber", "sourceColumn": "DayOfWeekName"},
                {"name": "DayOfWeekShort", "dataType": "string", "sortByColumn": "DayOfWeekNumber", "sourceColumn": "DayOfWeekShort"},
                {"name": "IsWeekend", "dataType": "boolean", "sourceColumn": "IsWeekend"},
                {"name": "IsWeekday", "dataType": "boolean", "sourceColumn": "IsWeekday"}
            ],
            "partitions": [{
                "name": "dim_date-Partition",
                "mode": "import",
                "source": {
                    "type": "m",
                    "expression": [
                        "let",
                        "    StartDate = #date(2025, 1, 1),",
                        "    EndDate = #date(2025, 12, 31),",
                        "    DayCount = Duration.Days(Duration.From(EndDate - StartDate)) + 1,",
                        "    Source = List.Dates(StartDate, DayCount, #duration(1, 0, 0, 0)),",
                        "    #\"Converted to Table\" = Table.FromList(Source, Splitter.SplitByNothing(), {\"Date\"}, null, ExtraValues.Error),",
                        "    #\"Changed Type\" = Table.TransformColumnTypes(#\"Converted to Table\", {{\"Date\", type date}}),",
                        "    #\"Added DateKey\" = Table.AddColumn(#\"Changed Type\", \"DateKey\", each Date.Year([Date]) * 10000 + Date.Month([Date]) * 100 + Date.Day([Date]), Int64.Type),",
                        "    #\"Added Year\" = Table.AddColumn(#\"Added DateKey\", \"Year\", each Date.Year([Date]), Int64.Type),",
                        "    #\"Added QuarterNumber\" = Table.AddColumn(#\"Added Year\", \"QuarterNumber\", each Date.QuarterOfYear([Date]), Int64.Type),",
                        "    #\"Added Quarter\" = Table.AddColumn(#\"Added QuarterNumber\", \"Quarter\", each \"Q\" & Text.From([QuarterNumber]), type text),",
                        "    #\"Added YearQuarter\" = Table.AddColumn(#\"Added Quarter\", \"YearQuarter\", each Text.From([Year]) & \"-Q\" & Text.From([QuarterNumber]), type text),",
                        "    #\"Added MonthNumber\" = Table.AddColumn(#\"Added YearQuarter\", \"MonthNumber\", each Date.Month([Date]), Int64.Type),",
                        "    #\"Added MonthName\" = Table.AddColumn(#\"Added MonthNumber\", \"MonthName\", each Date.MonthName([Date]), type text),",
                        "    #\"Added MonthShort\" = Table.AddColumn(#\"Added MonthName\", \"MonthShort\", each Date.ToText([Date], \"MMM\"), type text),",
                        "    #\"Added YearMonth\" = Table.AddColumn(#\"Added MonthShort\", \"YearMonth\", each Text.From([Year]) & \"-\" & Text.PadStart(Text.From([MonthNumber]), 2, \"0\"), type text),",
                        "    #\"Added YearMonthSort\" = Table.AddColumn(#\"Added YearMonth\", \"YearMonthSort\", each [Year] * 100 + [MonthNumber], Int64.Type),",
                        "    #\"Added DayOfMonth\" = Table.AddColumn(#\"Added YearMonthSort\", \"DayOfMonth\", each Date.Day([Date]), Int64.Type),",
                        "    #\"Added DayOfWeekNumber\" = Table.AddColumn(#\"Added DayOfMonth\", \"DayOfWeekNumber\", each Date.DayOfWeek([Date], Day.Monday) + 1, Int64.Type),",
                        "    #\"Added DayOfWeekName\" = Table.AddColumn(#\"Added DayOfWeekNumber\", \"DayOfWeekName\", each Date.DayOfWeekName([Date]), type text),",
                        "    #\"Added DayOfWeekShort\" = Table.AddColumn(#\"Added DayOfWeekName\", \"DayOfWeekShort\", each Date.ToText([Date], \"ddd\"), type text),",
                        "    #\"Added IsWeekend\" = Table.AddColumn(#\"Added DayOfWeekShort\", \"IsWeekend\", each if [DayOfWeekNumber] >= 6 then true else false, type logical),",
                        "    #\"Added IsWeekday\" = Table.AddColumn(#\"Added IsWeekend\", \"IsWeekday\", each if [DayOfWeekNumber] <= 5 then true else false, type logical)",
                        "in",
                        "    #\"Added IsWeekday\""
                    ]
                }
            }]
        },
        # dim_users
        {
            "name": "dim_users",
            "columns": [
                {"name": "user_id", "dataType": "string", "isKey": True, "sourceColumn": "user_id"},
                {"name": "signup_timestamp", "dataType": "dateTime", "sourceColumn": "signup_timestamp"},
                {"name": "signup_date", "dataType": "dateTime", "sourceColumn": "signup_date"},
                {"name": "signup_cohort_month", "dataType": "string", "sourceColumn": "signup_cohort_month"},
                {"name": "acquisition_channel", "dataType": "string", "sourceColumn": "acquisition_channel"},
                {"name": "city", "dataType": "string", "sourceColumn": "city"},
                {"name": "device_family", "dataType": "string", "sourceColumn": "device_family"}
            ],
            "partitions": [{
                "name": "dim_users-Partition",
                "mode": "import",
                "source": {
                    "type": "m",
                    "expression": [
                        "let",
                        "    Source = PostgreSQL.Database(\"localhost:5432\", \"bitepulse_db\"),",
                        "    table = Source{[Schema=\"analytics\",Item=\"dim_users\"]}[Data],",
                        "    #\"Changed Type\" = Table.TransformColumnTypes(table,{",
                        "        {\"user_id\", type text}, {\"signup_timestamp\", type datetime}, {\"signup_date\", type date},",
                        "        {\"signup_cohort_month\", type text}, {\"acquisition_channel\", type text}, {\"city\", type text}, {\"device_family\", type text}",
                        "    })",
                        "in",
                        "    #\"Changed Type\""
                    ]
                }
            }]
        },
        # dim_restaurants
        {
            "name": "dim_restaurants",
            "columns": [
                {"name": "restaurant_id", "dataType": "string", "isKey": True, "sourceColumn": "restaurant_id"},
                {"name": "restaurant_name", "dataType": "string", "sourceColumn": "restaurant_name"},
                {"name": "city", "dataType": "string", "sourceColumn": "city"},
                {"name": "cuisine_type", "dataType": "string", "sourceColumn": "cuisine_type"},
                {"name": "pricing_tier", "dataType": "string", "sourceColumn": "pricing_tier"},
                {"name": "commission_rate", "dataType": "double", "sourceColumn": "commission_rate"},
                {"name": "average_rating", "dataType": "double", "sourceColumn": "average_rating"},
                {"name": "is_active", "dataType": "boolean", "sourceColumn": "is_active"}
            ],
            "partitions": [{
                "name": "dim_restaurants-Partition",
                "mode": "import",
                "source": {
                    "type": "m",
                    "expression": [
                        "let",
                        "    Source = PostgreSQL.Database(\"localhost:5432\", \"bitepulse_db\"),",
                        "    table = Source{[Schema=\"analytics\",Item=\"dim_restaurants\"]}[Data],",
                        "    #\"Changed Type\" = Table.TransformColumnTypes(table,{",
                        "        {\"restaurant_id\", type text}, {\"restaurant_name\", type text}, {\"city\", type text},",
                        "        {\"cuisine_type\", type text}, {\"pricing_tier\", type text}, {\"commission_rate\", type number},",
                        "        {\"average_rating\", type number}, {\"is_active\", type logical}",
                        "    })",
                        "in",
                        "    #\"Changed Type\""
                    ]
                }
            }]
        },
        # dim_menu_items
        {
            "name": "dim_menu_items",
            "columns": [
                {"name": "item_id", "dataType": "string", "isKey": True, "sourceColumn": "item_id"},
                {"name": "restaurant_id", "dataType": "string", "sourceColumn": "restaurant_id"},
                {"name": "item_name", "dataType": "string", "sourceColumn": "item_name"},
                {"name": "item_category", "dataType": "string", "sourceColumn": "item_category"},
                {"name": "price", "dataType": "decimal", "sourceColumn": "price"},
                {"name": "is_vegetarian", "dataType": "boolean", "sourceColumn": "is_vegetarian"}
            ],
            "partitions": [{
                "name": "dim_menu_items-Partition",
                "mode": "import",
                "source": {
                    "type": "m",
                    "expression": [
                        "let",
                        "    Source = PostgreSQL.Database(\"localhost:5432\", \"bitepulse_db\"),",
                        "    table = Source{[Schema=\"analytics\",Item=\"dim_menu_items\"]}[Data],",
                        "    #\"Changed Type\" = Table.TransformColumnTypes(table,{",
                        "        {\"item_id\", type text}, {\"restaurant_id\", type text}, {\"item_name\", type text},",
                        "        {\"item_category\", type text}, {\"price\", Currency.Type}, {\"is_vegetarian\", type logical}",
                        "    })",
                        "in",
                        "    #\"Changed Type\""
                    ]
                }
            }]
        },
        # fct_sessions
        {
            "name": "fct_sessions",
            "columns": [
                {"name": "session_id", "dataType": "string", "isKey": True, "sourceColumn": "session_id"},
                {"name": "user_id", "dataType": "string", "sourceColumn": "user_id"},
                {"name": "session_start", "dataType": "dateTime", "sourceColumn": "session_start"},
                {"name": "session_end", "dataType": "dateTime", "sourceColumn": "session_end"},
                {"name": "session_date", "dataType": "dateTime", "sourceColumn": "session_date"},
                {"name": "session_hour", "dataType": "int64", "sourceColumn": "session_hour"},
                {"name": "duration_seconds", "dataType": "int64", "sourceColumn": "duration_seconds"},
                {"name": "platform", "dataType": "string", "sourceColumn": "platform"},
                {"name": "referrer_medium", "dataType": "string", "sourceColumn": "referrer_medium"},
                {"name": "is_bounce", "dataType": "boolean", "sourceColumn": "is_bounce"}
            ],
            "partitions": [{
                "name": "fct_sessions-Partition",
                "mode": "import",
                "source": {
                    "type": "m",
                    "expression": [
                        "let",
                        "    Source = PostgreSQL.Database(\"localhost:5432\", \"bitepulse_db\"),",
                        "    table = Source{[Schema=\"analytics\",Item=\"fct_sessions\"]}[Data],",
                        "    #\"Changed Type\" = Table.TransformColumnTypes(table,{",
                        "        {\"session_id\", type text}, {\"user_id\", type text}, {\"session_start\", type datetime},",
                        "        {\"session_end\", type datetime}, {\"session_date\", type date}, {\"session_hour\", Int64.Type},",
                        "        {\"duration_seconds\", Int64.Type}, {\"platform\", type text}, {\"referrer_medium\", type text}, {\"is_bounce\", type logical}",
                        "    })",
                        "in",
                        "    #\"Changed Type\""
                    ]
                }
            }]
        },
        # fct_orders
        {
            "name": "fct_orders",
            "columns": [
                {"name": "order_id", "dataType": "string", "isKey": True, "sourceColumn": "order_id"},
                {"name": "session_id", "dataType": "string", "sourceColumn": "session_id"},
                {"name": "user_id", "dataType": "string", "sourceColumn": "user_id"},
                {"name": "restaurant_id", "dataType": "string", "sourceColumn": "restaurant_id"},
                {"name": "order_timestamp", "dataType": "dateTime", "sourceColumn": "order_timestamp"},
                {"name": "delivery_timestamp", "dataType": "dateTime", "sourceColumn": "delivery_timestamp"},
                {"name": "order_date", "dataType": "dateTime", "sourceColumn": "order_date"},
                {"name": "delivery_date", "dataType": "dateTime", "sourceColumn": "delivery_date"},
                {"name": "order_month", "dataType": "string", "sourceColumn": "order_month"},
                {"name": "order_hour", "dataType": "int64", "sourceColumn": "order_hour"},
                {"name": "order_status", "dataType": "string", "sourceColumn": "order_status"},
                {"name": "is_delivered", "dataType": "boolean", "sourceColumn": "is_delivered"},
                {"name": "is_cancelled", "dataType": "boolean", "sourceColumn": "is_cancelled"},
                {"name": "is_refunded", "dataType": "boolean", "sourceColumn": "is_refunded"},
                {"name": "subtotal_amount", "dataType": "decimal", "sourceColumn": "subtotal_amount"},
                {"name": "delivery_fee", "dataType": "decimal", "sourceColumn": "delivery_fee"},
                {"name": "discount_amount", "dataType": "decimal", "sourceColumn": "discount_amount"},
                {"name": "tip_amount", "dataType": "decimal", "sourceColumn": "tip_amount"},
                {"name": "total_amount", "dataType": "decimal", "sourceColumn": "total_amount"},
                {"name": "platform_commission", "dataType": "decimal", "sourceColumn": "platform_commission"},
                {"name": "payment_method", "dataType": "string", "sourceColumn": "payment_method"},
                {"name": "delivery_time_minutes", "dataType": "int64", "sourceColumn": "delivery_time_minutes"}
            ],
            "partitions": [{
                "name": "fct_orders-Partition",
                "mode": "import",
                "source": {
                    "type": "m",
                    "expression": [
                        "let",
                        "    Source = PostgreSQL.Database(\"localhost:5432\", \"bitepulse_db\"),",
                        "    table = Source{[Schema=\"analytics\",Item=\"fct_orders\"]}[Data],",
                        "    #\"Changed Type\" = Table.TransformColumnTypes(table,{",
                        "        {\"order_id\", type text}, {\"session_id\", type text}, {\"user_id\", type text}, {\"restaurant_id\", type text},",
                        "        {\"order_timestamp\", type datetime}, {\"delivery_timestamp\", type datetime}, {\"order_date\", type date},",
                        "        {\"order_month\", type text}, {\"order_hour\", Int64.Type}, {\"order_status\", type text},",
                        "        {\"is_delivered\", type logical}, {\"is_cancelled\", type logical}, {\"is_refunded\", type logical},",
                        "        {\"subtotal_amount\", Currency.Type}, {\"delivery_fee\", Currency.Type}, {\"discount_amount\", Currency.Type},",
                        "        {\"tip_amount\", Currency.Type}, {\"total_amount\", Currency.Type}, {\"platform_commission\", Currency.Type},",
                        "        {\"payment_method\", type text}, {\"delivery_time_minutes\", Int64.Type}",
                        "    }),",
                        "    #\"Added Delivery Date\" = Table.AddColumn(#\"Changed Type\", \"delivery_date\", each if [delivery_timestamp] <> null then DateTime.Date([delivery_timestamp]) else null, type date)",
                        "in",
                        "    #\"Added Delivery Date\""
                    ]
                }
            }]
        },
        # fct_order_items
        {
            "name": "fct_order_items",
            "columns": [
                {"name": "order_item_id", "dataType": "string", "isKey": True, "sourceColumn": "order_item_id"},
                {"name": "order_id", "dataType": "string", "sourceColumn": "order_id"},
                {"name": "item_id", "dataType": "string", "sourceColumn": "item_id"},
                {"name": "quantity", "dataType": "int64", "sourceColumn": "quantity"},
                {"name": "unit_price", "dataType": "decimal", "sourceColumn": "unit_price"},
                {"name": "item_subtotal", "dataType": "decimal", "sourceColumn": "item_subtotal"}
            ],
            "partitions": [{
                "name": "fct_order_items-Partition",
                "mode": "import",
                "source": {
                    "type": "m",
                    "expression": [
                        "let",
                        "    Source = PostgreSQL.Database(\"localhost:5432\", \"bitepulse_db\"),",
                        "    table = Source{[Schema=\"analytics\",Item=\"fct_order_items\"]}[Data],",
                        "    #\"Changed Type\" = Table.TransformColumnTypes(table,{",
                        "        {\"order_item_id\", type text}, {\"order_id\", type text}, {\"item_id\", type text},",
                        "        {\"quantity\", Int64.Type}, {\"unit_price\", Currency.Type}, {\"item_subtotal\", Currency.Type}",
                        "    })",
                        "in",
                        "    #\"Changed Type\""
                    ]
                }
            }]
        },
        # fct_events
        {
            "name": "fct_events",
            "columns": [
                {"name": "event_id", "dataType": "string", "isKey": True, "sourceColumn": "event_id"},
                {"name": "session_id", "dataType": "string", "sourceColumn": "session_id"},
                {"name": "user_id", "dataType": "string", "sourceColumn": "user_id"},
                {"name": "event_timestamp", "dataType": "dateTime", "sourceColumn": "event_timestamp"},
                {"name": "event_date", "dataType": "dateTime", "sourceColumn": "event_date"},
                {"name": "event_type", "dataType": "string", "sourceColumn": "event_type"},
                {"name": "screen_name", "dataType": "string", "sourceColumn": "screen_name"},
                {"name": "restaurant_id", "dataType": "string", "sourceColumn": "restaurant_id"},
                {"name": "item_id", "dataType": "string", "sourceColumn": "item_id"}
            ],
            "partitions": [{
                "name": "fct_events-Partition",
                "mode": "import",
                "source": {
                    "type": "m",
                    "expression": [
                        "let",
                        "    Source = PostgreSQL.Database(\"localhost:5432\", \"bitepulse_db\"),",
                        "    table = Source{[Schema=\"analytics\",Item=\"fct_events\"]}[Data],",
                        "    #\"Changed Type\" = Table.TransformColumnTypes(table,{",
                        "        {\"event_id\", type text}, {\"session_id\", type text}, {\"user_id\", type text},",
                        "        {\"event_timestamp\", type datetime}, {\"event_date\", type date}, {\"event_type\", type text},",
                        "        {\"screen_name\", type text}, {\"restaurant_id\", type text}, {\"item_id\", type text}",
                        "    })",
                        "in",
                        "    #\"Changed Type\""
                    ]
                }
            }]
        },
        # fct_experiment_assignments
        {
            "name": "fct_experiment_assignments",
            "columns": [
                {"name": "assignment_id", "dataType": "string", "isKey": True, "sourceColumn": "assignment_id"},
                {"name": "user_id", "dataType": "string", "sourceColumn": "user_id"},
                {"name": "experiment_id", "dataType": "string", "sourceColumn": "experiment_id"},
                {"name": "experiment_name", "dataType": "string", "sourceColumn": "experiment_name"},
                {"name": "variant", "dataType": "string", "sourceColumn": "variant"},
                {"name": "assigned_at", "dataType": "dateTime", "sourceColumn": "assigned_at"},
                {"name": "assigned_date", "dataType": "dateTime", "sourceColumn": "assigned_date"}
            ],
            "partitions": [{
                "name": "fct_experiment_assignments-Partition",
                "mode": "import",
                "source": {
                    "type": "m",
                    "expression": [
                        "let",
                        "    Source = PostgreSQL.Database(\"localhost:5432\", \"bitepulse_db\"),",
                        "    table = Source{[Schema=\"analytics\",Item=\"fct_experiment_assignments\"]}[Data],",
                        "    #\"Changed Type\" = Table.TransformColumnTypes(table,{",
                        "        {\"assignment_id\", type text}, {\"user_id\", type text}, {\"experiment_id\", type text},",
                        "        {\"experiment_name\", type text}, {\"variant\", type text}, {\"assigned_at\", type datetime}, {\"assigned_date\", type date}",
                        "    })",
                        "in",
                        "    #\"Changed Type\""
                    ]
                }
            }]
        }
    ]

    # Relationships definition
    relationships = [
        # dim_date relationships
        {
            "name": "rel_date_orders_order_date",
            "fromTable": "fct_orders",
            "fromColumn": "order_date",
            "toTable": "dim_date",
            "toColumn": "Date",
            "isActive": True
        },
        {
            "name": "rel_date_orders_delivery_date",
            "fromTable": "fct_orders",
            "fromColumn": "delivery_date",
            "toTable": "dim_date",
            "toColumn": "Date",
            "isActive": False
        },
        {
            "name": "rel_date_users_signup_date",
            "fromTable": "dim_users",
            "fromColumn": "signup_date",
            "toTable": "dim_date",
            "toColumn": "Date",
            "isActive": False
        },
        {
            "name": "rel_date_sessions_session_date",
            "fromTable": "fct_sessions",
            "fromColumn": "session_date",
            "toTable": "dim_date",
            "toColumn": "Date",
            "isActive": True
        },
        {
            "name": "rel_date_events_event_date",
            "fromTable": "fct_events",
            "fromColumn": "event_date",
            "toTable": "dim_date",
            "toColumn": "Date",
            "isActive": False
        },
        {
            "name": "rel_date_exp_assigned_date",
            "fromTable": "fct_experiment_assignments",
            "fromColumn": "assigned_date",
            "toTable": "dim_date",
            "toColumn": "Date",
            "isActive": True
        },
        # Entity relationships
        {
            "name": "rel_users_orders",
            "fromTable": "fct_orders",
            "fromColumn": "user_id",
            "toTable": "dim_users",
            "toColumn": "user_id"
        },
        {
            "name": "rel_users_sessions",
            "fromTable": "fct_sessions",
            "fromColumn": "user_id",
            "toTable": "dim_users",
            "toColumn": "user_id"
        },
        {
            "name": "rel_users_exp_assignments",
            "fromTable": "fct_experiment_assignments",
            "fromColumn": "user_id",
            "toTable": "dim_users",
            "toColumn": "user_id"
        },
        {
            "name": "rel_restaurants_orders",
            "fromTable": "fct_orders",
            "fromColumn": "restaurant_id",
            "toTable": "dim_restaurants",
            "toColumn": "restaurant_id"
        },
        {
            "name": "rel_sessions_events",
            "fromTable": "fct_events",
            "fromColumn": "session_id",
            "toTable": "fct_sessions",
            "toColumn": "session_id"
        },
        {
            "name": "rel_orders_order_items",
            "fromTable": "fct_order_items",
            "fromColumn": "order_id",
            "toTable": "fct_orders",
            "toColumn": "order_id"
        },
        {
            "name": "rel_menu_items_order_items",
            "fromTable": "fct_order_items",
            "fromColumn": "item_id",
            "toTable": "dim_menu_items",
            "toColumn": "item_id"
        }
    ]

    model_bim = {
        "name": "BitePulse_Analytics",
        "compatibilityLevel": 1550,
        "model": {
            "culture": "en-US",
            "dataAccessOptions": {
                "legacyRedirects": True,
                "returnErrorValuesAsNull": True
            },
            "defaultPowerBIDataSourceVersion": "powerBI_V3",
            "sourceQueryCulture": "en-US",
            "tables": tables,
            "relationships": relationships
        }
    }

    return model_bim


def main():
    bim = build_model_bim()
    out_path = Path("powerbi/BitePulse_Analytics.Dataset/model.bim")
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(bim, f, indent=2)
    print(f"model.bim generated successfully at {out_path} ({len(bim['model']['tables'])} tables, {len(bim['model']['relationships'])} relationships).")


if __name__ == "__main__":
    main()
