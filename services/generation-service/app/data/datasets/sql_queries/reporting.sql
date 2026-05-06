-- Executive Dashboard - KPIs
SELECT
  DATE_TRUNC(order_date, WEEK) as week,
  COUNT(DISTINCT customer_id) as unique_customers,
  COUNT(DISTINCT order_id) as total_orders,
  SUM(order_amount) as total_revenue,
  AVG(order_amount) as avg_order_value,
  SUM(order_amount) / COUNT(DISTINCT customer_id) as revenue_per_customer
FROM `{project}.{dataset}.orders`
WHERE order_date BETWEEN '{start_date}' AND '{end_date}'
GROUP BY week
ORDER BY week DESC

-- Month-over-Month Growth
WITH monthly_metrics AS (
  SELECT
    DATE_TRUNC(order_date, MONTH) as month,
    SUM(order_amount) as revenue
  FROM `{project}.{dataset}.orders`
  GROUP BY month
)
SELECT
  month,
  revenue,
  LAG(revenue) OVER (ORDER BY month) as prev_month_revenue,
  revenue - LAG(revenue) OVER (ORDER BY month) as revenue_change,
  SAFE_DIVIDE(
    revenue - LAG(revenue) OVER (ORDER BY month),
    LAG(revenue) OVER (ORDER BY month)
  ) * 100 as growth_pct
FROM monthly_metrics
ORDER BY month DESC

-- Top Products by Revenue
SELECT
  product_id,
  product_name,
  product_category,
  SUM(quantity) as units_sold,
  SUM(revenue) as total_revenue,
  COUNT(DISTINCT customer_id) as unique_buyers,
  AVG(unit_price) as avg_unit_price
FROM `{project}.{dataset}.order_items`
WHERE DATE(order_date) BETWEEN '{start_date}' AND '{end_date}'
GROUP BY product_id, product_name, product_category
ORDER BY total_revenue DESC
LIMIT 100

-- Customer Lifetime Value
WITH customer_orders AS (
  SELECT
    customer_id,
    MIN(order_date) as first_order_date,
    MAX(order_date) as last_order_date,
    COUNT(DISTINCT order_id) as total_orders,
    SUM(order_amount) as lifetime_value,
    AVG(order_amount) as avg_order_value
  FROM `{project}.{dataset}.orders`
  GROUP BY customer_id
)
SELECT
  CASE
    WHEN lifetime_value >= 10000 THEN 'VIP'
    WHEN lifetime_value >= 5000 THEN 'High Value'
    WHEN lifetime_value >= 1000 THEN 'Medium Value'
    ELSE 'Low Value'
  END as customer_segment,
  COUNT(*) as customer_count,
  AVG(lifetime_value) as avg_ltv,
  AVG(total_orders) as avg_orders,
  SUM(lifetime_value) as segment_revenue
FROM customer_orders
GROUP BY customer_segment
ORDER BY avg_ltv DESC

-- Sales by Region
SELECT
  country,
  region,
  city,
  COUNT(DISTINCT order_id) as orders,
  SUM(order_amount) as revenue,
  AVG(order_amount) as avg_order_value,
  COUNT(DISTINCT customer_id) as customers
FROM `{project}.{dataset}.orders`
WHERE DATE(order_date) BETWEEN '{start_date}' AND '{end_date}'
GROUP BY country, region, city
ORDER BY revenue DESC
LIMIT 500

-- Conversion Funnel Report
SELECT
  funnel_step,
  COUNT(DISTINCT user_id) as users,
  LAG(COUNT(DISTINCT user_id)) OVER (ORDER BY step_order) as prev_step_users,
  SAFE_DIVIDE(
    COUNT(DISTINCT user_id),
    LAG(COUNT(DISTINCT user_id)) OVER (ORDER BY step_order)
  ) * 100 as conversion_rate
FROM (
  SELECT user_id, 'Step 1: Viewed Product' as funnel_step, 1 as step_order
  FROM `{project}.{dataset}.events` WHERE event_name = 'view_item'
  UNION ALL
  SELECT user_id, 'Step 2: Added to Cart', 2
  FROM `{project}.{dataset}.events` WHERE event_name = 'add_to_cart'
  UNION ALL
  SELECT user_id, 'Step 3: Began Checkout', 3
  FROM `{project}.{dataset}.events` WHERE event_name = 'begin_checkout'
  UNION ALL
  SELECT user_id, 'Step 4: Completed Purchase', 4
  FROM `{project}.{dataset}.events` WHERE event_name = 'purchase'
)
WHERE DATE(timestamp) = '{date}'
GROUP BY funnel_step, step_order
ORDER BY step_order

-- Cohort Retention Report
WITH cohorts AS (
  SELECT
    customer_id,
    DATE_TRUNC(MIN(order_date), MONTH) as cohort_month
  FROM `{project}.{dataset}.orders`
  GROUP BY customer_id
),
cohort_activity AS (
  SELECT
    c.cohort_month,
    DATE_TRUNC(o.order_date, MONTH) as activity_month,
    COUNT(DISTINCT o.customer_id) as active_customers
  FROM cohorts c
  JOIN `{project}.{dataset}.orders` o USING(customer_id)
  GROUP BY c.cohort_month, activity_month
),
cohort_sizes AS (
  SELECT
    cohort_month,
    COUNT(*) as cohort_size
  FROM cohorts
  GROUP BY cohort_month
)
SELECT
  ca.cohort_month,
  ca.activity_month,
  DATE_DIFF(ca.activity_month, ca.cohort_month, MONTH) as months_since_first,
  ca.active_customers,
  cs.cohort_size,
  SAFE_DIVIDE(ca.active_customers, cs.cohort_size) * 100 as retention_pct
FROM cohort_activity ca
JOIN cohort_sizes cs USING(cohort_month)
WHERE ca.cohort_month >= '{start_date}'
ORDER BY ca.cohort_month, months_since_first

-- Year-over-Year Comparison
SELECT
  DATE_TRUNC(order_date, MONTH) as month,
  EXTRACT(YEAR FROM order_date) as year,
  SUM(order_amount) as revenue,
  COUNT(DISTINCT order_id) as orders,
  COUNT(DISTINCT customer_id) as customers
FROM `{project}.{dataset}.orders`
WHERE order_date >= DATE_SUB(CURRENT_DATE(), INTERVAL 2 YEAR)
GROUP BY month, year
ORDER BY month DESC, year

-- Moving Averages and Trends
SELECT
  date,
  daily_revenue,
  AVG(daily_revenue) OVER (
    ORDER BY date
    ROWS BETWEEN 6 PRECEDING AND CURRENT ROW
  ) as revenue_7day_avg,
  AVG(daily_revenue) OVER (
    ORDER BY date
    ROWS BETWEEN 29 PRECEDING AND CURRENT ROW
  ) as revenue_30day_avg
FROM (
  SELECT
    DATE(order_date) as date,
    SUM(order_amount) as daily_revenue
  FROM `{project}.{dataset}.orders`
  GROUP BY date
)
WHERE date >= '{start_date}'
ORDER BY date DESC
