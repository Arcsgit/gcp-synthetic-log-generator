-- Daily Active Users
SELECT
  DATE(timestamp) as date,
  COUNT(DISTINCT user_id) as dau,
  COUNT(DISTINCT session_id) as sessions
FROM `{project}.{dataset}.{table}`
WHERE DATE(timestamp) = '{date}'
GROUP BY date

-- Top Events by Volume
SELECT
  event_name,
  COUNT(*) as event_count,
  COUNT(DISTINCT user_id) as unique_users
FROM `{project}.{dataset}.{table}`
WHERE DATE(timestamp) BETWEEN '{start_date}' AND '{end_date}'
GROUP BY event_name
ORDER BY event_count DESC
LIMIT 100

-- User Engagement Funnel
WITH funnel AS (
  SELECT
    user_id,
    MAX(CASE WHEN event_name = 'page_view' THEN 1 ELSE 0 END) as viewed,
    MAX(CASE WHEN event_name = 'add_to_cart' THEN 1 ELSE 0 END) as added_cart,
    MAX(CASE WHEN event_name = 'begin_checkout' THEN 1 ELSE 0 END) as began_checkout,
    MAX(CASE WHEN event_name = 'purchase' THEN 1 ELSE 0 END) as purchased
  FROM `{project}.{dataset}.{table}`
  WHERE DATE(timestamp) = '{date}'
  GROUP BY user_id
)
SELECT
  SUM(viewed) as total_views,
  SUM(added_cart) as total_add_cart,
  SUM(began_checkout) as total_checkout,
  SUM(purchased) as total_purchases,
  SAFE_DIVIDE(SUM(purchased), SUM(viewed)) as conversion_rate
FROM funnel

-- Geographic Analysis
SELECT
  geo.country,
  geo.region,
  COUNT(DISTINCT user_id) as users,
  COUNT(*) as sessions,
  SUM(CAST(event_params.value.int_value AS INT64)) as total_events
FROM `{project}.{dataset}.{table}`,
  UNNEST(event_params) as event_params
WHERE DATE(timestamp) = '{date}'
  AND event_params.key = 'engagement_time_msec'
GROUP BY geo.country, geo.region
ORDER BY users DESC
LIMIT 500

-- Retention Cohort Analysis
WITH first_visit AS (
  SELECT
    user_id,
    MIN(DATE(timestamp)) as cohort_date
  FROM `{project}.{dataset}.{table}`
  GROUP BY user_id
),
user_activity AS (
  SELECT
    user_id,
    DATE(timestamp) as activity_date
  FROM `{project}.{dataset}.{table}`
  GROUP BY user_id, activity_date
)
SELECT
  f.cohort_date,
  DATE_DIFF(a.activity_date, f.cohort_date, DAY) as days_since_first,
  COUNT(DISTINCT a.user_id) as retained_users
FROM first_visit f
JOIN user_activity a USING(user_id)
WHERE f.cohort_date >= '{start_date}'
GROUP BY f.cohort_date, days_since_first
ORDER BY f.cohort_date, days_since_first

-- Session Duration Analysis
SELECT
  user_pseudo_id,
  session_id,
  MIN(timestamp) as session_start,
  MAX(timestamp) as session_end,
  TIMESTAMP_DIFF(MAX(timestamp), MIN(timestamp), SECOND) as session_duration_sec,
  COUNT(*) as events_in_session
FROM `{project}.{dataset}.{table}`
WHERE DATE(timestamp) = '{date}'
GROUP BY user_pseudo_id, session_id
HAVING session_duration_sec > 0
ORDER BY session_duration_sec DESC
LIMIT 10000

-- Revenue by Traffic Source
SELECT
  traffic_source.source,
  traffic_source.medium,
  traffic_source.campaign,
  COUNT(DISTINCT user_id) as users,
  SUM(ecommerce.purchase_revenue) as total_revenue,
  AVG(ecommerce.purchase_revenue) as avg_revenue_per_user
FROM `{project}.{dataset}.{table}`
WHERE DATE(timestamp) = '{date}'
  AND event_name = 'purchase'
GROUP BY traffic_source.source, traffic_source.medium, traffic_source.campaign
ORDER BY total_revenue DESC
LIMIT 100

-- Device and Platform Analysis
SELECT
  device.category as device_category,
  device.operating_system,
  device.browser,
  COUNT(DISTINCT user_id) as users,
  COUNT(DISTINCT session_id) as sessions,
  SUM(CASE WHEN event_name = 'purchase' THEN 1 ELSE 0 END) as purchases
FROM `{project}.{dataset}.{table}`
WHERE DATE(timestamp) BETWEEN '{start_date}' AND '{end_date}'
GROUP BY device.category, device.operating_system, device.browser
ORDER BY users DESC

-- Page Performance Metrics
SELECT
  page_location,
  COUNT(DISTINCT user_id) as unique_visitors,
  COUNT(*) as page_views,
  AVG(CAST(JSON_EXTRACT_SCALAR(event_params, '$.page_load_time') AS FLOAT64)) as avg_load_time_ms,
  APPROX_QUANTILES(CAST(JSON_EXTRACT_SCALAR(event_params, '$.page_load_time') AS FLOAT64), 100)[OFFSET(95)] as p95_load_time_ms
FROM `{project}.{dataset}.{table}`
WHERE DATE(timestamp) = '{date}'
  AND event_name = 'page_view'
GROUP BY page_location
HAVING unique_visitors > 10
ORDER BY page_views DESC
LIMIT 200

-- Real-time Active Users (Last Hour)
SELECT
  TIMESTAMP_TRUNC(timestamp, MINUTE) as minute,
  COUNT(DISTINCT user_id) as active_users
FROM `{project}.{dataset}.{table}`
WHERE timestamp >= TIMESTAMP_SUB(CURRENT_TIMESTAMP(), INTERVAL 1 HOUR)
GROUP BY minute
ORDER BY minute DESC
