-- Create Logistic Regression Model
CREATE OR REPLACE MODEL `{project}.{dataset}.churn_prediction_model`
OPTIONS(
  model_type='logistic_reg',
  input_label_cols=['churned'],
  max_iterations=50,
  learn_rate=0.1,
  l1_reg=0.01,
  l2_reg=0.01
) AS
SELECT
  tenure_days,
  total_purchases,
  avg_order_value,
  days_since_last_purchase,
  customer_segment,
  churned
FROM `{project}.{dataset}.customer_features`
WHERE DATE(feature_date) < '{date}'

-- Predict with Model
SELECT
  customer_id,
  predicted_churned,
  predicted_churned_probs[OFFSET(0)].prob as churn_probability
FROM ML.PREDICT(
  MODEL `{project}.{dataset}.churn_prediction_model`,
  (
    SELECT
      customer_id,
      tenure_days,
      total_purchases,
      avg_order_value,
      days_since_last_purchase,
      customer_segment
    FROM `{project}.{dataset}.customer_features`
    WHERE DATE(feature_date) = '{date}'
  )
)
WHERE predicted_churned_probs[OFFSET(0)].prob > 0.7
ORDER BY churn_probability DESC

-- Evaluate Model
SELECT
  *
FROM ML.EVALUATE(
  MODEL `{project}.{dataset}.churn_prediction_model`,
  (
    SELECT
      tenure_days,
      total_purchases,
      avg_order_value,
      days_since_last_purchase,
      customer_segment,
      churned
    FROM `{project}.{dataset}.customer_features`
    WHERE DATE(feature_date) = '{date}'
  )
)

-- Feature Importance
SELECT
  feature,
  importance
FROM ML.FEATURE_IMPORTANCE(MODEL `{project}.{dataset}.churn_prediction_model`)
ORDER BY importance DESC
LIMIT 20

-- Create Boosted Tree Classifier
CREATE OR REPLACE MODEL `{project}.{dataset}.fraud_detection_model`
OPTIONS(
  model_type='boosted_tree_classifier',
  input_label_cols=['is_fraud'],
  num_parallel_tree=100,
  max_tree_depth=10,
  subsample=0.8,
  tree_method='hist'
) AS
SELECT
  transaction_amount,
  merchant_category,
  transaction_hour,
  days_since_last_transaction,
  avg_transaction_amount_30d,
  transaction_velocity,
  device_fingerprint_match,
  location_match,
  is_fraud
FROM `{project}.{dataset}.transaction_features`
WHERE split = 'train'

-- K-Means Clustering
CREATE OR REPLACE MODEL `{project}.{dataset}.customer_segmentation_model`
OPTIONS(
  model_type='kmeans',
  num_clusters=5,
  standardize_features=true
) AS
SELECT
  recency,
  frequency,
  monetary_value,
  avg_basket_size,
  category_diversity
FROM `{project}.{dataset}.rfm_features`

-- Time Series Forecasting with ARIMA
CREATE OR REPLACE MODEL `{project}.{dataset}.sales_forecast_model`
OPTIONS(
  model_type='arima_plus',
  time_series_timestamp_col='date',
  time_series_data_col='sales',
  horizon=30,
  auto_arima=true
) AS
SELECT
  date,
  SUM(revenue) as sales
FROM `{project}.{dataset}.daily_sales`
GROUP BY date

-- Forecast Future Values
SELECT
  *
FROM ML.FORECAST(
  MODEL `{project}.{dataset}.sales_forecast_model`,
  STRUCT(30 AS horizon, 0.95 AS confidence_level)
)

-- Deep Neural Network
CREATE OR REPLACE MODEL `{project}.{dataset}.product_recommendation_model`
OPTIONS(
  model_type='dnn_classifier',
  input_label_cols=['purchased'],
  hidden_units=[128, 64, 32],
  dropout=0.2,
  batch_size=32,
  max_iterations=100
) AS
SELECT
  user_embedding,
  product_embedding,
  user_product_similarity,
  user_category_affinity,
  product_popularity_score,
  purchased
FROM `{project}.{dataset}.recommendation_features`

-- Matrix Factorization for Recommendations
CREATE OR REPLACE MODEL `{project}.{dataset}.collaborative_filtering_model`
OPTIONS(
  model_type='matrix_factorization',
  user_col='user_id',
  item_col='product_id',
  rating_col='rating',
  num_factors=50,
  regularization=0.01
) AS
SELECT
  user_id,
  product_id,
  rating
FROM `{project}.{dataset}.user_ratings`

-- Get Recommendations
SELECT
  *
FROM ML.RECOMMEND(
  MODEL `{project}.{dataset}.collaborative_filtering_model`,
  (SELECT '{user_id}' as user_id)
)
ORDER BY predicted_rating DESC
LIMIT 10
