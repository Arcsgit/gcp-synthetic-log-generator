-- Daily Incremental Load
INSERT INTO `{project}.{dataset}.{table_dest}`
SELECT
  *,
  CURRENT_TIMESTAMP() as _loaded_at
FROM `{project}.{dataset}.{table_src}`
WHERE DATE(created_at) = '{date}'
  AND _loaded_at IS NULL

-- Upsert with MERGE
MERGE `{project}.{dataset}.{table_dest}` T
USING `{project}.{dataset}.{table_src}` S
ON T.id = S.id
WHEN MATCHED AND S.updated_at > T.updated_at THEN
  UPDATE SET
    T.status = S.status,
    T.updated_at = S.updated_at,
    T._etl_timestamp = CURRENT_TIMESTAMP()
WHEN NOT MATCHED THEN
  INSERT (id, status, created_at, updated_at, _etl_timestamp)
  VALUES (S.id, S.status, S.created_at, S.updated_at, CURRENT_TIMESTAMP())

-- Create Partitioned Table
CREATE OR REPLACE TABLE `{project}.{dataset}.{table}`
PARTITION BY DATE(event_timestamp)
CLUSTER BY user_id, event_type
OPTIONS(
  partition_expiration_days=90,
  require_partition_filter=true
)
AS
SELECT
  event_id,
  event_timestamp,
  user_id,
  event_type,
  event_data,
  _processed_at
FROM `{project}.{dataset}.raw_events`
WHERE DATE(event_timestamp) = '{date}'

-- Deduplicate Records
CREATE OR REPLACE TABLE `{project}.{dataset}.{table}` AS
SELECT * EXCEPT(row_num)
FROM (
  SELECT
    *,
    ROW_NUMBER() OVER (
      PARTITION BY id
      ORDER BY updated_at DESC
    ) as row_num
  FROM `{project}.{dataset}.{table_src}`
)
WHERE row_num = 1

-- Aggregate Daily Summary
CREATE OR REPLACE TABLE `{project}.{dataset}.{table}` AS
SELECT
  DATE(timestamp) as date,
  user_id,
  COUNT(DISTINCT session_id) as sessions,
  COUNT(*) as events,
  SUM(CASE WHEN event_type = 'purchase' THEN revenue ELSE 0 END) as total_revenue,
  MAX(timestamp) as last_activity
FROM `{project}.{dataset}.events`
WHERE DATE(timestamp) = '{date}'
GROUP BY date, user_id

-- Delete Old Partitions
DELETE FROM `{project}.{dataset}.{table}`
WHERE DATE(_PARTITIONTIME) < DATE_SUB(CURRENT_DATE(), INTERVAL 90 DAY)

-- Flatten Nested Data
CREATE OR REPLACE TABLE `{project}.{dataset}.{table}` AS
SELECT
  id,
  timestamp,
  user_id,
  event.name as event_name,
  event.value as event_value,
  param.key as param_key,
  param.value as param_value
FROM `{project}.{dataset}.raw_events`,
  UNNEST(events) as event,
  UNNEST(event.params) as param
WHERE DATE(timestamp) = '{date}'

-- Create Slowly Changing Dimension (Type 2)
MERGE `{project}.{dataset}.dim_customer` T
USING (
  SELECT
    customer_id,
    name,
    email,
    address,
    segment,
    updated_at
  FROM `{project}.{dataset}.customer_staging`
) S
ON T.customer_id = S.customer_id AND T.is_current = true
WHEN MATCHED AND (
  T.name != S.name OR
  T.email != S.email OR
  T.address != S.address OR
  T.segment != S.segment
) THEN
  UPDATE SET
    T.is_current = false,
    T.valid_to = CURRENT_TIMESTAMP()
WHEN NOT MATCHED THEN
  INSERT (
    customer_id, name, email, address, segment,
    is_current, valid_from, valid_to
  )
  VALUES (
    S.customer_id, S.name, S.email, S.address, S.segment,
    true, CURRENT_TIMESTAMP(), TIMESTAMP('2099-12-31')
  )

-- Create Snapshot Table
CREATE OR REPLACE TABLE `{project}.{dataset}.{table}_snapshot_{date}` AS
SELECT
  *,
  CURRENT_TIMESTAMP() as _snapshot_timestamp
FROM `{project}.{dataset}.{table}`

-- Window Function for Running Totals
CREATE OR REPLACE TABLE `{project}.{dataset}.{table}` AS
SELECT
  date,
  customer_id,
  order_amount,
  SUM(order_amount) OVER (
    PARTITION BY customer_id
    ORDER BY date
    ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW
  ) as cumulative_total,
  AVG(order_amount) OVER (
    PARTITION BY customer_id
    ORDER BY date
    ROWS BETWEEN 6 PRECEDING AND CURRENT ROW
  ) as moving_avg_7days
FROM `{project}.{dataset}.orders`
WHERE date >= '{start_date}'
