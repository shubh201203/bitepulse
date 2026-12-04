// Authoritative static snapshot exported directly from PostgreSQL (bitepulse_db, analytics schema)
// Analytical Window: January 1, 2025 – December 31, 2025 (Synthetic deterministic seed=42)

export interface KpiMetric {
  id: string;
  label: string;
  targetValue: number;
  decimals: number;
  prefix?: string;
  suffix?: string;
  sublabel: string;
  accent?: 'teal' | 'emerald' | 'amber' | 'slate';
}

export const KEY_METRICS: KpiMetric[] = [
  {
    id: 'placed-orders',
    label: 'Placed Orders',
    targetValue: 50000,
    decimals: 0,
    sublabel: 'All inbound 2025 transactions',
    accent: 'slate',
  },
  {
    id: 'delivered-orders',
    label: 'Delivered Orders',
    targetValue: 45516,
    decimals: 0,
    sublabel: 'Successfully fulfilled door-to-door',
    accent: 'emerald',
  },
  {
    id: 'registered-customers',
    label: 'Registered Customers',
    targetValue: 15000,
    decimals: 0,
    sublabel: '83.29% activated into buyers',
    accent: 'teal',
  },
  {
    id: 'total-sessions',
    label: 'App & Web Sessions',
    targetValue: 180000,
    decimals: 0,
    sublabel: '27.78% session-to-order conversion',
    accent: 'slate',
  },
  {
    id: 'total-events',
    label: 'Clickstream Events',
    targetValue: 1236485,
    decimals: 0,
    sublabel: 'Tracked across 9 telemetry actions',
    accent: 'slate',
  },
  {
    id: 'delivered-gmv',
    label: 'Delivered GMV',
    targetValue: 30.52,
    decimals: 2,
    prefix: '₹',
    suffix: 'M',
    sublabel: '₹30,522,897 exact realized GMV',
    accent: 'teal',
  },
  {
    id: 'fulfillment-rate',
    label: 'Fulfillment Rate',
    targetValue: 91.03,
    decimals: 2,
    suffix: '%',
    sublabel: '8.97% combined cancellations & refunds',
    accent: 'emerald',
  },
  {
    id: 'take-rate',
    label: 'Effective Take Rate',
    targetValue: 19.91,
    decimals: 2,
    suffix: '%',
    sublabel: '₹6,077,750.46 platform commission',
    accent: 'amber',
  },
];

export interface DashboardPageItem {
  id: string;
  pageNumber: number;
  title: string;
  subtitle: string;
  image: string;
  summary: string;
  highlights: string[];
  visuals: string[];
}

export const DASHBOARD_PAGES: DashboardPageItem[] = [
  {
    id: 'executive-overview',
    pageNumber: 1,
    title: 'Executive Overview',
    subtitle: 'Order Volume • Realized GMV • Fulfillment Health',
    image: '/screenshots/page-1-executive-overview.jpg',
    summary:
      'Leadership command center reconciling inbound demand (50,000 orders) with delivered GMV (₹30.52M), merchant leaderboard rankings, and exception rates.',
    highlights: ['₹30.52M Delivered GMV', '91.03% Fulfillment', '₹670.60 AOV'],
    visuals: [
      '5 Executive KPI Cards + 6 Exception Cards',
      'Monthly Delivered Revenue & Orders Combo Chart',
      'Order Status Distribution Donut',
      'Top Restaurants by Delivered Revenue Leaderboard',
    ],
  },
  {
    id: 'sales-profitability',
    pageNumber: 2,
    title: 'Sales & Profitability',
    subtitle: 'Monetization • Cuisine Mix • Pricing Tiers',
    image: '/screenshots/page-2-sales-profitability.jpg',
    summary:
      'Breaks down platform monetization (19.91% effective take rate), monthly revenue acceleration, culinary category contribution, and $ / $$ / $$$ pricing tier matrix.',
    highlights: ['19.91% Take Rate', '₹16.04M Mid-Tier ($$)', 'Pizza & Biryani Leaders'],
    visuals: [
      'Monthly Delivered Revenue Trend',
      'Delivered GMV by Cuisine Bar Chart',
      'Cuisine × Pricing Tier Heatmap Matrix',
      'Delivered GMV by Day of Week Seasonality',
    ],
  },
  {
    id: 'customer-intelligence',
    pageNumber: 3,
    title: 'Customer Intelligence & Lifecycle',
    subtitle: 'Acquisition Channels • Cohort Matrix • RFM Tiers',
    image: '/screenshots/page-3-customer-intelligence.jpg',
    summary:
      'Maps user acquisition across Organic, Google Search, and social ads alongside Android/iOS footprints, 12-month cohort retention, and 10 RFM customer segments.',
    highlights: ['83.29% Activation', '8,608 Repeat Buyers', '78 Retention Cells'],
    visuals: [
      'Customers by Acquisition Channel & Device Family',
      'Customer Distribution Across 7 Cities',
      'M0–M11 Customer Cohort Retention Heatmap',
      'Customer Count by RFM Segment',
    ],
  },
  {
    id: 'restaurant-menu',
    pageNumber: 4,
    title: 'Restaurant & Menu Performance',
    subtitle: 'Partner Reliability • Menu Leaders • TREATAS Filtering',
    image: '/screenshots/page-4-restaurant-menu-performance.jpg',
    summary:
      'Surfaces partner-level rankings across 350 restaurants and 5,000 dishes using anti-fan-out line-item revenue measures and unambiguous TREATAS star-schema filtering.',
    highlights: ['350 Restaurants (332 Active)', '₹600K Top Dish', 'Zero Relationship Loops'],
    visuals: [
      'Restaurant Revenue & Fulfillment Leaderboard',
      'Cuisine Performance Horizontal Bars',
      'Top Menu Items by Delivered Item Revenue',
      'Delivered Orders vs. Fulfillment Rate Scatter Plot',
    ],
  },
  {
    id: 'funnel-delivery',
    pageNumber: 5,
    title: 'Funnel & Delivery Operations',
    subtitle: 'Sequential Clickstream • 45-Min SLA • Cancellation Attribution',
    image: '/screenshots/page-5-funnel-delivery-operations.jpg',
    summary:
      'Combines the validated 7-stage sequential session funnel (180K to 50K) with courier delivery transit buckets, responsible-party cancellations, and 45-minute SLA compliance.',
    highlights: ['27.78% Funnel Conversion', '58.34% Under 45m SLA', '41.46m Avg Transit'],
    visuals: [
      '7-Stage Sequential Customer Conversion Funnel',
      'Delivery Time Bucket Distribution (Delivered Only)',
      'Orders Delivered Within 45 Minutes SLA Gauge',
      'Order Cancellation Accountability & City Transit Bars',
    ],
  },
  {
    id: 'retention-experimentation',
    pageNumber: 6,
    title: 'Retention & Experimentation',
    subtitle: 'Repeat Trends • RFM Share • Two-Proportion A/B Tests',
    image: '/screenshots/page-6-retention-experimentation.jpg',
    summary:
      'Tracks prior-history monthly repeat buyers scaling from 25 to 4,750 alongside cohort retention durability and statistically rigorous post-exposure A/B experiment outcomes.',
    highlights: ['68.90% Repeat Rate', '12,126 Scored RFM', '2 SRM-Validated Tests'],
    visuals: [
      'Customer Cohort Retention Matrix (M0–M11)',
      'Monthly Repeat Purchase Trend (Delivered History)',
      'Control vs. Treatment Conversion Rate Comparison',
      'Customer Distribution by RFM Segment Donut',
    ],
  },
];

export const MONTHLY_PERFORMANCE = [
  { month: 'Jan', ym: '2025-01', placedOrders: 183, deliveredOrders: 169, deliveredGmvM: 0.12, deliveredGmv: 116723.0, repeatUsers: 25 },
  { month: 'Feb', ym: '2025-02', placedOrders: 552, deliveredOrders: 492, deliveredGmvM: 0.32, deliveredGmv: 320063.5, repeatUsers: 127 },
  { month: 'Mar', ym: '2025-03', placedOrders: 1177, deliveredOrders: 1060, deliveredGmvM: 0.71, deliveredGmv: 708638.5, repeatUsers: 325 },
  { month: 'Apr', ym: '2025-04', placedOrders: 1769, deliveredOrders: 1624, deliveredGmvM: 1.12, deliveredGmv: 1116281.0, repeatUsers: 594 },
  { month: 'May', ym: '2025-05', placedOrders: 2454, deliveredOrders: 2210, deliveredGmvM: 1.45, deliveredGmv: 1452955.5, repeatUsers: 952 },
  { month: 'Jun', ym: '2025-06', placedOrders: 3071, deliveredOrders: 2826, deliveredGmvM: 1.93, deliveredGmv: 1925857.0, repeatUsers: 1285 },
  { month: 'Jul', ym: '2025-07', placedOrders: 4111, deliveredOrders: 3754, deliveredGmvM: 2.56, deliveredGmv: 2556880.5, repeatUsers: 1725 },
  { month: 'Aug', ym: '2025-08', placedOrders: 4851, deliveredOrders: 4432, deliveredGmvM: 2.91, deliveredGmv: 2907056.5, repeatUsers: 2115 },
  { month: 'Sep', ym: '2025-09', placedOrders: 5743, deliveredOrders: 5222, deliveredGmvM: 3.48, deliveredGmv: 3475376.5, repeatUsers: 2589 },
  { month: 'Oct', ym: '2025-10', placedOrders: 7111, deliveredOrders: 6441, deliveredGmvM: 4.31, deliveredGmv: 4307142.0, repeatUsers: 3189 },
  { month: 'Nov', ym: '2025-11', placedOrders: 8149, deliveredOrders: 7413, deliveredGmvM: 4.97, deliveredGmv: 4973820.0, repeatUsers: 3666 },
  { month: 'Dec', ym: '2025-12', placedOrders: 10829, deliveredOrders: 9873, deliveredGmvM: 6.66, deliveredGmv: 6662103.0, repeatUsers: 4750 },
];

export const ORDER_STATUS_DISTRIBUTION = [
  { name: 'Delivered', status: 'delivered', orders: 45516, pct: 91.03, color: '#14B8A6' },
  { name: 'Cancelled by User', status: 'cancelled_by_user', orders: 2221, pct: 4.44, color: '#F59E0B' },
  { name: 'Cancelled by Restaurant', status: 'cancelled_by_restaurant', orders: 1277, pct: 2.55, color: '#EF4444' },
  { name: 'Refunded', status: 'refunded', orders: 986, pct: 1.97, color: '#6366F1' },
];

export const CUISINE_PERFORMANCE = [
  { cuisine: 'Pizza & Italian', deliveredOrders: 4819, deliveredGmvM: 4.2, deliveredGmv: 4202731.0 },
  { cuisine: 'Biryani', deliveredOrders: 5876, deliveredGmvM: 4.17, deliveredGmv: 4172946.0 },
  { cuisine: 'Healthy & Salads', deliveredOrders: 5042, deliveredGmvM: 3.99, deliveredGmv: 3991104.0 },
  { cuisine: 'Chinese', deliveredOrders: 5784, deliveredGmvM: 3.97, deliveredGmv: 3965333.0 },
  { cuisine: 'Mughlai', deliveredOrders: 4084, deliveredGmvM: 3.53, deliveredGmv: 3527411.5 },
  { cuisine: 'Desserts & Bakery', deliveredOrders: 7021, deliveredGmvM: 3.31, deliveredGmv: 3311216.5 },
  { cuisine: 'North Indian', deliveredOrders: 3717, deliveredGmvM: 2.58, deliveredGmv: 2575940.0 },
  { cuisine: 'South Indian', deliveredOrders: 4654, deliveredGmvM: 2.39, deliveredGmv: 2388514.0 },
  { cuisine: 'Fast Food & Burgers', deliveredOrders: 4519, deliveredGmvM: 2.39, deliveredGmv: 2387701.0 },
];

export const CITY_PERFORMANCE = [
  { city: 'Bengaluru', users: 3422, deliveredOrders: 12277, deliveredGmvM: 8.06, avgDeliveryMins: 41.57 },
  { city: 'Mumbai', users: 2993, deliveredOrders: 11042, deliveredGmvM: 7.57, avgDeliveryMins: 41.4 },
  { city: 'Delhi NCR', users: 2801, deliveredOrders: 10148, deliveredGmvM: 6.52, avgDeliveryMins: 41.53 },
  { city: 'Hyderabad', users: 1521, deliveredOrders: 5710, deliveredGmvM: 4.08, avgDeliveryMins: 41.22 },
  { city: 'Chennai', users: 776, deliveredOrders: 2824, deliveredGmvM: 1.85, avgDeliveryMins: 41.53 },
  { city: 'Kolkata', users: 495, deliveredOrders: 1785, deliveredGmvM: 1.31, avgDeliveryMins: 41.49 },
  { city: 'Pune', users: 486, deliveredOrders: 1730, deliveredGmvM: 1.13, avgDeliveryMins: 41.42 },
];

export const RFM_SEGMENTS = [
  { segment: 'Loyal Customers', customers: 2702, totalGmvM: 8.02, sharePct: 22.28, avgRecency: 20.8, avgFrequency: 4.51, rule: 'R >= 3, F >= 3' },
  { segment: 'Champions', customers: 2343, totalGmvM: 12.76, sharePct: 19.32, avgRecency: 8.0, avgFrequency: 7.88, rule: 'R >= 4, F >= 4, M >= 4' },
  { segment: 'Lost Customers', customers: 1550, totalGmvM: 1.04, sharePct: 12.78, avgRecency: 152.4, avgFrequency: 1.14, rule: 'R = 1, F <= 2' },
  { segment: 'Customers Needing Attention', customers: 1354, totalGmvM: 4.39, sharePct: 11.17, avgRecency: 59.9, avgFrequency: 4.66, rule: 'R = 2, F >= 3' },
  { segment: 'Hibernating', customers: 1071, totalGmvM: 0.71, sharePct: 8.83, avgRecency: 61.0, avgFrequency: 1.19, rule: 'R = 2, F <= 2' },
  { segment: 'Promising Customers', customers: 810, totalGmvM: 0.53, sharePct: 6.68, avgRecency: 29.8, avgFrequency: 1.19, rule: 'R = 3, F <= 2' },
  { segment: 'Potential Loyalists', customers: 723, totalGmvM: 0.7, sharePct: 5.96, avgRecency: 8.7, avgFrequency: 1.37, rule: 'R >= 4, F in [2,3]' },
  { segment: 'Recent Customers', customers: 697, totalGmvM: 0.25, sharePct: 5.75, avgRecency: 8.0, avgFrequency: 1.0, rule: 'R >= 4, F = 1' },
  { segment: 'At Risk', customers: 584, totalGmvM: 0.96, sharePct: 4.82, avgRecency: 143.4, avgFrequency: 2.27, rule: 'R = 1, F >= 3' },
  { segment: 'Cannot Lose Them', customers: 292, totalGmvM: 1.15, sharePct: 2.41, avgRecency: 121.2, avgFrequency: 5.25, rule: 'R = 1, F >= 4, M >= 4' },
];

export const COHORT_MATRIX: { cohort: string; size: number; rates: (number | null)[] }[] = [
  { cohort: '2025-01', size: 810, rates: [17.04, 27.16, 32.22, 29.63, 32.72, 32.10, 30.74, 30.99, 28.52, 31.73, 30.86, 32.10] },
  { cohort: '2025-02', size: 945, rates: [13.97, 34.50, 31.01, 32.06, 32.38, 35.24, 33.44, 30.90, 30.69, 28.04, 32.59, null] },
  { cohort: '2025-03', size: 1189, rates: [17.24, 32.46, 30.70, 33.05, 32.72, 32.46, 31.37, 33.47, 30.78, 31.62, null, null] },
  { cohort: '2025-04', size: 1176, rates: [20.49, 32.14, 31.55, 34.35, 30.87, 33.59, 36.73, 33.76, 31.72, null, null, null] },
  { cohort: '2025-05', size: 1246, rates: [19.26, 33.07, 34.03, 32.91, 33.15, 34.67, 33.63, 32.10, null, null, null, null] },
  { cohort: '2025-06', size: 1236, rates: [19.98, 36.57, 36.41, 35.84, 37.30, 35.11, 37.22, null, null, null, null, null] },
  { cohort: '2025-07', size: 1368, rates: [21.71, 36.62, 36.84, 35.53, 34.36, 38.74, null, null, null, null, null, null] },
  { cohort: '2025-08', size: 1394, rates: [24.25, 39.24, 39.53, 40.96, 42.83, null, null, null, null, null, null, null] },
  { cohort: '2025-09', size: 1352, rates: [25.30, 46.23, 44.38, 48.82, null, null, null, null, null, null, null, null] },
  { cohort: '2025-10', size: 1365, rates: [26.96, 49.38, 48.64, null, null, null, null, null, null, null, null, null] },
  { cohort: '2025-11', size: 1428, rates: [31.30, 53.57, null, null, null, null, null, null, null, null, null, null] },
  { cohort: '2025-12', size: 1491, rates: [57.95, null, null, null, null, null, null, null, null, null, null, null] },
];

export const CONVERSION_FUNNEL = [
  { order: 1, stage: '1. App Open', eventType: 'app_open', sessions: 180000, pctOfTotal: 100.0, stepConvPct: 100.0 },
  { order: 2, stage: '2. Restaurant Search', eventType: 'search_restaurant', sessions: 131836, pctOfTotal: 73.24, stepConvPct: 73.24 },
  { order: 3, stage: '3. Restaurant View', eventType: 'view_restaurant', sessions: 85651, pctOfTotal: 47.58, stepConvPct: 64.97 },
  { order: 4, stage: '4. Menu View', eventType: 'view_menu_item', sessions: 54874, pctOfTotal: 30.49, stepConvPct: 64.07 },
  { order: 5, stage: '5. Add to Cart', eventType: 'add_to_cart', sessions: 50196, pctOfTotal: 27.89, stepConvPct: 91.48 },
  { order: 6, stage: '6. Checkout Initiated', eventType: 'initiate_checkout', sessions: 50020, pctOfTotal: 27.79, stepConvPct: 99.65 },
  { order: 7, stage: '7. Order Confirmed', eventType: 'order_confirmed', sessions: 50000, pctOfTotal: 27.78, stepConvPct: 99.96 },
];

export const DELIVERY_SLA_BUCKETS = [
  { bucket: '16–30 min', orders: 12484, pct: 27.43, withinSla: true },
  { bucket: '31–45 min', orders: 14068, pct: 30.91, withinSla: true },
  { bucket: '46–60 min', orders: 14184, pct: 31.16, withinSla: false },
  { bucket: 'Above 60 min', orders: 4780, pct: 10.5, withinSla: false },
];

export interface ExperimentSummary {
  experimentId: string;
  experimentName: string;
  hypothesis: string;
  control: { assigned: number; converted: number; rate: number };
  treatment: { assigned: number; converted: number; rate: number };
  diffPp: string;
  zScore: number;
  pValue: number;
  chiSquareSrm: number;
  decision: string;
  implication: string;
}

export const EXPERIMENT_RESULTS: ExperimentSummary[] = [
  {
    experimentId: 'EXP_CHECKOUT_ONE_CLICK',
    experimentName: 'One-Click Instant Checkout Flow',
    hypothesis: 'Streamlining final checkout confirmation into a single tap increases post-exposure user order conversion.',
    control: { assigned: 2515, converted: 1934, rate: 76.9 },
    treatment: { assigned: 2521, converted: 1959, rate: 77.71 },
    diffPp: '+0.81 pp',
    zScore: 0.685,
    pValue: 0.4934,
    chiSquareSrm: 0.0071,
    decision: 'Not Statistically Significant (p = 0.4934 > 0.05)',
    implication:
      'Sequential funnel telemetry already converts 99.65% from cart to checkout and 99.96% through confirmation, leaving minimal late-stage friction. Do not ship globally based on lift.',
  },
  {
    experimentId: 'EXP_DYNAMIC_DELIVERY_FEE',
    experimentName: 'Dynamic Delivery Fee Display',
    hypothesis: 'Surfacing weather/peak dynamic delivery fees earlier alters customer post-exposure order completion.',
    control: { assigned: 2485, converted: 1943, rate: 78.19 },
    treatment: { assigned: 2479, converted: 1928, rate: 77.77 },
    diffPp: '−0.42 pp',
    zScore: -0.354,
    pValue: 0.7237,
    chiSquareSrm: 0.0073,
    decision: 'Not Statistically Significant (p = 0.7237 > 0.05)',
    implication:
      'Observed −0.42 pp difference falls well inside random sampling variance (|z| = 0.354 < 1.96). Retain existing fee presentation while optimizing courier ETA SLA.',
  },
];

export const EXPERIMENT_CHART_DATA = [
  {
    experiment: 'One-Click Checkout',
    shortLabel: '1-Click Checkout',
    experimentId: 'EXP_CHECKOUT_ONE_CLICK',
    control: 76.9,
    treatment: 77.71,
  },
  {
    experiment: 'Dynamic Delivery Fee',
    shortLabel: 'Dynamic Fee',
    experimentId: 'EXP_DYNAMIC_DELIVERY_FEE',
    control: 78.19,
    treatment: 77.77,
  },
];

export interface ArchitectureStage {
  id: string;
  step: string;
  title: string;
  subtitle: string;
  artifactPath: string;
  details: string;
  metrics: string[];
}

export const ARCHITECTURE_STAGES: ArchitectureStage[] = [
  {
    id: 'raw-data',
    step: '01',
    title: 'Raw Data',
    subtitle: 'Deterministic Synthetic Engine',
    artifactPath: 'src/data_generation/generator.py -> data/raw/',
    details:
      'Pure-Python generator (seed=42) producing 8 linked food-delivery entities across 2025 with integer-paise arithmetic and strict chronological order.',
    metrics: ['1,612,787 raw rows', 'Seed 42 reproducible', '0 chronological violations'],
  },
  {
    id: 'python-etl',
    step: '02',
    title: 'Python / Pandas ETL',
    subtitle: 'Schema Normalization & Quality Gates',
    artifactPath: 'src/etl/pipeline.py & src/validation/',
    details:
      'Coerces types, computes derived fields (cohorts, status flags, net commissions), quarantines anomalies, and compresses into Snappy Parquet extracts (~77% reduction).',
    metrics: ['31.99 MB Snappy Parquet', 'Quarantine audit gate', '100% financial rollup check'],
  },
  {
    id: 'postgres-warehouse',
    step: '03',
    title: 'PostgreSQL Warehouse',
    subtitle: 'bitepulse_db (analytics schema)',
    artifactPath: 'sql/schema/01_create_warehouse_schema.sql',
    details:
      'Deploys 8 relational tables with PK/FK/CHECK constraints and B-Tree indexes via idempotent temporary-staging COPY ingestion and automated reconciliation.',
    metrics: ['8 base tables', 'Exact NUMERIC(10,2) INR', 'Zero orphaned keys'],
  },
  {
    id: 'sql-views',
    step: '04',
    title: 'SQL Analytical Views',
    subtitle: 'Pre-Aggregated BI Serving Layer',
    artifactPath: 'sql/analysis/01..06_*.sql',
    details:
      'Materializes complex window/statistical logic in PostgreSQL views (cohort retention, quintile RFM, sequential funnel, and A/B z-test statistics) to prevent BI fan-out.',
    metrics: ['v_customer_cohort_retention', 'agg_customer_rfm', 'agg_conversion_funnel & agg_experiment_results'],
  },
  {
    id: 'power-query',
    step: '05',
    title: 'Power BI Power Query',
    subtitle: 'M Transformations & Calendar Dim',
    artifactPath: 'powerbi/power_query_m/all_queries.m',
    details:
      'Connects cleanly via PostgreSQL.Database("localhost:5432", "bitepulse_db") without embedded secrets and generates the 365-day conformed dim_date table.',
    metrics: ['Import mode partitions', 'Typed M columns', 'Zero hardcoded credentials'],
  },
  {
    id: 'semantic-model',
    step: '06',
    title: 'Semantic Model',
    subtitle: '13-Relationship Star Schema',
    artifactPath: 'powerbi/BitePulse_Analytics.Dataset/model.bim',
    details:
      'Maintains 13 unambiguous core star-schema relationships, using inactive role-playing date links and TREATAS cross-filtering to prevent path ambiguity.',
    metrics: ['13 core relationships', 'Zero ambiguous paths', 'Pre-aggregated helper tables'],
  },
  {
    id: 'dax',
    step: '07',
    title: 'DAX Measure Catalog',
    subtitle: '70+ Governed KPI Measures',
    artifactPath: 'powerbi/dax_measures.dax',
    details:
      'Defensive DIVIDE(), explicit delivered-only filters, prior-history Monthly Repeat Customers, and display-folder governance across all 7 analytical domains.',
    metrics: ['79 _Measures definitions', 'SQL-to-DAX parity tests', 'Sub-second VertiPaq queries'],
  },
  {
    id: 'dashboards',
    step: '08',
    title: '6 Power BI Dashboards',
    subtitle: 'Executive & Product Storytelling',
    artifactPath: 'powerbi/BitePulse_Analytics.pbip',
    details:
      'Six production report pages manually crafted in Power BI Desktop 2.139.1678.0 with synchronized slicers, data labels, heatmaps, and tooltips.',
    metrics: ['6 completed report pages', 'Verified against SQL', '119 passing pytest assertions'],
  },
];

export const TECH_STACK = [
  { name: 'Python 3.11', role: 'Data Generation & Orchestration', detail: 'Deterministic simulation engine & modular CLI pipelines' },
  { name: 'Pandas & PyArrow', role: 'ETL & Columnar Storage', detail: 'Type enforcement, derived KPIs & Snappy Parquet compression' },
  { name: 'PostgreSQL 18.6', role: 'Analytical Data Warehouse', detail: 'Relational constraints, B-Tree indexes & COPY bulk loader' },
  { name: 'Advanced SQL', role: 'CTEs, Windows & Views', detail: 'Sequential funnels, NTILE(5) RFM, cohort retention & z-tests' },
  { name: 'Power BI Desktop', role: 'Enterprise BI & PBIP', detail: '6 interactive report pages authored in 2.139.1678.0 PBIP' },
  { name: 'DAX', role: 'Semantic Calculation Layer', detail: '70+ defensive measures using DIVIDE(), TREATAS & time intelligence' },
  { name: 'Power Query M', role: 'Warehouse Ingestion Layer', detail: 'Typed PostgreSQL partition connectors & dynamic dim_date' },
  { name: 'SciPy', role: 'Statistical Verification', detail: 'Independent two-proportion z-score & p-value verification' },
  { name: 'Pytest (119 Tests)', role: 'Automated Parity & QA', detail: '119 passing assertions covering ETL, SQL invariants & PBIP parity' },
];
