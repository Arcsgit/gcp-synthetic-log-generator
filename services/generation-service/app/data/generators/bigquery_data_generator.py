"""
Generator for realistic BigQuery data (queries, tables, datasets).
"""

import random
from typing import List, Dict, Any, Optional, Tuple
from datetime import datetime, timedelta
from .base_data_generator import BaseDataGenerator


class BigQueryDataGenerator(BaseDataGenerator):
    """Generates realistic BigQuery queries, tables, and datasets"""

    # Realistic dataset names by domain
    DATASETS = {
        "analytics": ["web_analytics", "app_analytics", "user_behavior", "marketing_analytics"],
        "transactions": ["orders", "payments", "invoices", "subscriptions"],
        "logs": ["audit_logs", "application_logs", "system_logs", "access_logs"],
        "ml": ["ml_training_data", "ml_features", "ml_predictions", "ml_models"],
        "warehouse": ["dwh_staging", "dwh_curated", "dwh_aggregated", "data_warehouse"],
        "raw": ["raw_data", "raw_events", "ingestion", "landing_zone"],
    }

    # Table name patterns by type
    TABLE_PATTERNS = {
        "events": ["events", "clicks", "impressions", "pageviews", "sessions"],
        "users": ["users", "customers", "accounts", "profiles"],
        "products": ["products", "items", "catalog", "inventory"],
        "transactions": ["orders", "purchases", "transactions", "payments"],
        "logs": ["logs", "activity", "audit", "access"],
        "facts": ["fact_sales", "fact_orders", "fact_revenue"],
        "dimensions": ["dim_date", "dim_customer", "dim_product", "dim_geography"],
    }

    def __init__(self, project_id: str, seed: Optional[int] = None):
        """
        Initialize BigQuery data generator.

        Args:
            project_id: GCP project ID
            seed: Random seed
        """
        super().__init__(seed)
        self.project_id = project_id

        # Load SQL queries from files
        self._analytics_queries = self._load_query_templates("analytics")
        self._etl_queries = self._load_query_templates("etl")
        self._ml_queries = self._load_query_templates("ml")
        self._reporting_queries = self._load_query_templates("reporting")

        # Cache for consistency
        self._dataset_cache: List[str] = []
        self._table_cache: Dict[str, List[str]] = {}

    def _load_query_templates(self, query_type: str) -> List[str]:
        """Load query templates from file"""
        queries = self.load_text_file(f"sql_queries/{query_type}.sql")

        # If file doesn't exist, return built-in templates
        if not queries:
            return self._get_builtin_queries(query_type)

        return queries

    def _get_builtin_queries(self, query_type: str) -> List[str]:
        """Get built-in query templates as fallback"""

        if query_type == "analytics":
            return [
                "SELECT user_id, COUNT(*) as event_count FROM `{project}.{dataset}.{table}` WHERE DATE(timestamp) = '{date}' GROUP BY user_id",
                "SELECT event_name, COUNT(*) as total FROM `{project}.{dataset}.{table}` WHERE timestamp >= TIMESTAMP_SUB(CURRENT_TIMESTAMP(), INTERVAL 7 DAY) GROUP BY event_name ORDER BY total DESC LIMIT 100",
                "SELECT DATE(timestamp) as date, COUNT(DISTINCT user_id) as dau FROM `{project}.{dataset}.{table}` WHERE DATE(timestamp) BETWEEN '{start_date}' AND '{end_date}' GROUP BY date ORDER BY date",
                "SELECT platform, device_category, COUNT(*) as sessions FROM `{project}.{dataset}.{table}` WHERE DATE(timestamp) = '{date}' GROUP BY platform, device_category",
                "SELECT country, COUNT(DISTINCT user_id) as users, SUM(revenue) as total_revenue FROM `{project}.{dataset}.{table}` WHERE DATE(timestamp) >= '{date}' GROUP BY country ORDER BY total_revenue DESC",
            ]

        elif query_type == "etl":
            return [
                "INSERT INTO `{project}.{dataset}.{table_dest}` SELECT * FROM `{project}.{dataset}.{table_src}` WHERE DATE(created_at) = '{date}'",
                "MERGE `{project}.{dataset}.{table_dest}` T USING `{project}.{dataset}.{table_src}` S ON T.id = S.id WHEN MATCHED THEN UPDATE SET updated_at = S.updated_at WHEN NOT MATCHED THEN INSERT ROW",
                "CREATE OR REPLACE TABLE `{project}.{dataset}.{table}` AS SELECT customer_id, SUM(amount) as total_spent, COUNT(*) as order_count FROM `{project}.{dataset}.orders` GROUP BY customer_id",
                "DELETE FROM `{project}.{dataset}.{table}` WHERE DATE(created_at) < DATE_SUB(CURRENT_DATE(), INTERVAL 90 DAY)",
                "CREATE OR REPLACE TABLE `{project}.{dataset}.{table}` PARTITION BY DATE(timestamp) AS SELECT * FROM `{project}.{dataset}.raw_events` WHERE DATE(timestamp) = '{date}'",
            ]

        elif query_type == "ml":
            return [
                "CREATE OR REPLACE MODEL `{project}.{dataset}.model_{name}` OPTIONS(model_type='logistic_reg', input_label_cols=['label']) AS SELECT * EXCEPT(user_id) FROM `{project}.{dataset}.{table}` WHERE DATE(timestamp) < '{date}'",
                "SELECT * FROM ML.PREDICT(MODEL `{project}.{dataset}.model_{name}`, (SELECT * FROM `{project}.{dataset}.{table}` WHERE DATE(timestamp) = '{date}'))",
                "SELECT * FROM ML.EVALUATE(MODEL `{project}.{dataset}.model_{name}`, (SELECT * FROM `{project}.{dataset}.{table}` WHERE DATE(timestamp) = '{date}'))",
                "CREATE OR REPLACE MODEL `{project}.{dataset}.model_{name}` OPTIONS(model_type='boosted_tree_classifier', num_parallel_tree=100) AS SELECT * FROM `{project}.{dataset}.{table}` WHERE split = 'train'",
                "SELECT feature, importance FROM ML.FEATURE_IMPORTANCE(MODEL `{project}.{dataset}.model_{name}`) ORDER BY importance DESC LIMIT 20",
            ]

        elif query_type == "reporting":
            return [
                "SELECT DATE_TRUNC(timestamp, WEEK) as week, SUM(revenue) as weekly_revenue FROM `{project}.{dataset}.{table}` GROUP BY week ORDER BY week DESC LIMIT 52",
                "SELECT product_id, product_name, SUM(quantity) as units_sold, SUM(revenue) as total_revenue FROM `{project}.{dataset}.{table}` WHERE DATE(timestamp) BETWEEN '{start_date}' AND '{end_date}' GROUP BY product_id, product_name ORDER BY total_revenue DESC LIMIT 100",
                "WITH daily_metrics AS (SELECT DATE(timestamp) as date, COUNT(DISTINCT user_id) as dau, SUM(revenue) as revenue FROM `{project}.{dataset}.{table}` GROUP BY date) SELECT date, dau, revenue, AVG(revenue) OVER (ORDER BY date ROWS BETWEEN 6 PRECEDING AND CURRENT ROW) as revenue_7d_avg FROM daily_metrics ORDER BY date DESC",
                "SELECT customer_segment, COUNT(DISTINCT customer_id) as customers, AVG(order_value) as avg_order_value, SUM(total_spent) as segment_revenue FROM `{project}.{dataset}.{table}` GROUP BY customer_segment",
                "SELECT DATE(timestamp) as date, country, SUM(revenue) as revenue FROM `{project}.{dataset}.{table}` WHERE DATE(timestamp) >= DATE_SUB(CURRENT_DATE(), INTERVAL 30 DAY) GROUP BY date, country ORDER BY date DESC, revenue DESC",
            ]

        return []

    def generate_dataset_name(self, domain: Optional[str] = None) -> str:
        """
        Generate realistic dataset name.

        Args:
            domain: Dataset domain (analytics, transactions, etc.)

        Returns:
            Dataset name
        """
        if not domain:
            domain = random.choice(list(self.DATASETS.keys()))

        dataset = random.choice(self.DATASETS.get(domain, ["dataset"]))

        # Add to cache for reuse
        if dataset not in self._dataset_cache:
            self._dataset_cache.append(dataset)

        return dataset

    def generate_table_name(
            self,
            dataset: str,
            table_type: Optional[str] = None,
            partitioned: bool = False,
            date: Optional[datetime] = None
    ) -> str:
        """
        Generate realistic table name.

        Args:
            dataset: Parent dataset name
            table_type: Table type (events, users, etc.)
            partitioned: If True, append date partition suffix
            date: Date for partition suffix

        Returns:
            Table name
        """
        if not table_type:
            table_type = random.choice(list(self.TABLE_PATTERNS.keys()))

        base_name = random.choice(self.TABLE_PATTERNS.get(table_type, ["table"]))

        # Add to cache
        if dataset not in self._table_cache:
            self._table_cache[dataset] = []
        if base_name not in self._table_cache[dataset]:
            self._table_cache[dataset].append(base_name)

        # Add partition suffix if needed
        if partitioned:
            if not date:
                date = datetime.now() - timedelta(days=random.randint(0, 365))
            suffix = date.strftime("%Y%m%d")
            return f"{base_name}_{suffix}"

        return base_name

    def generate_query(
            self,
            query_type: str = "analytics",
            complexity: str = "simple"
    ) -> Tuple[str, List[str]]:
        """
        Generate realistic SQL query.

        Args:
            query_type: Type of query (analytics, etl, ml, reporting)
            complexity: Query complexity (simple, medium, complex)

        Returns:
            Tuple of (query_string, referenced_tables)
        """
        # Select query template
        if query_type == "analytics":
            template = random.choice(self._analytics_queries)
        elif query_type == "etl":
            template = random.choice(self._etl_queries)
        elif query_type == "ml":
            template = random.choice(self._ml_queries)
        else:
            template = random.choice(self._reporting_queries)

        # Generate realistic parameters
        dataset = self.get_random_dataset()
        table = self.get_random_table(dataset)
        date = (datetime.now() - timedelta(days=random.randint(0, 30))).strftime("%Y-%m-%d")
        start_date = (datetime.now() - timedelta(days=random.randint(30, 90))).strftime("%Y-%m-%d")
        end_date = datetime.now().strftime("%Y-%m-%d")

        # Format query
        query = template.format(
            project=self.project_id,
            dataset=dataset,
            table=table,
            table_src=self.get_random_table(dataset),
            table_dest=self.get_random_table(dataset),
            date=date,
            start_date=start_date,
            end_date=end_date,
            name=self.generate_id(length=8)
        )

        # Extract referenced tables (simplified)
        referenced_tables = [f"{self.project_id}.{dataset}.{table}"]

        return query, referenced_tables

    def get_random_dataset(self) -> str:
        """Get random dataset from cache or generate new"""
        if self._dataset_cache and random.random() > 0.2:
            return random.choice(self._dataset_cache)
        return self.generate_dataset_name()

    def get_random_table(self, dataset: str) -> str:
        """Get random table from cache or generate new"""
        if dataset in self._table_cache and self._table_cache[dataset] and random.random() > 0.3:
            return random.choice(self._table_cache[dataset])
        return self.generate_table_name(dataset)

    def generate_bytes_processed(self, query_complexity: str = "medium") -> Tuple[int, int]:
        """
        Generate realistic bytes processed and billed.

        Args:
            query_complexity: Query complexity affects size

        Returns:
            Tuple of (bytes_processed, bytes_billed)
        """
        # Complexity determines base size
        base_sizes = {
            "simple": (1_000_000, 100_000_000),  # 1MB - 100MB
            "medium": (100_000_000, 10_000_000_000),  # 100MB - 10GB
            "complex": (10_000_000_000, 1_000_000_000_000)  # 10GB - 1TB
        }

        min_size, max_size = base_sizes.get(query_complexity, base_sizes["medium"])
        bytes_processed = random.randint(min_size, max_size)

        # Bytes billed rounds up to nearest 10MB
        min_billing = 10_485_760  # 10MB minimum
        bytes_billed = max(min_billing, ((bytes_processed + min_billing - 1) // min_billing) * min_billing)

        return bytes_processed, bytes_billed

    def generate_slot_time(self, bytes_processed: int, is_cached: bool = False) -> int:
        """
        Generate realistic slot milliseconds.

        Args:
            bytes_processed: Bytes processed by query
            is_cached: If True, slot time is minimal

        Returns:
            Slot milliseconds
        """
        if is_cached:
            return random.randint(10, 100)

        # Rough estimate: 1 slot-second per 100MB processed
        base_slot_ms = (bytes_processed / 100_000_000) * 1000

        # Add variance
        variance = random.uniform(0.5, 2.0)
        return int(base_slot_ms * variance)
