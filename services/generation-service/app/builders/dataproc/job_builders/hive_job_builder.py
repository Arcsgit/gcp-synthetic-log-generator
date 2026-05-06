"""
Hive job builder for DataProc.
"""

from typing import Dict, Any, List
import random

from .base_job_builder import BaseDataProcJobBuilder


class HiveJobBuilder(BaseDataProcJobBuilder):
    """
    Builder for Hive SQL jobs.
    """

    # Sample Hive queries
    HIVE_QUERIES = [
        """
        SELECT customer_id, COUNT(*) as order_count, SUM(amount) as total_amount
        FROM orders
        WHERE order_date >= '2026-01-01'
        GROUP BY customer_id
        ORDER BY total_amount DESC
        LIMIT 100
        """,
        """
        INSERT OVERWRITE TABLE daily_summary PARTITION(date='2026-02-16')
        SELECT product_id, SUM(quantity) as total_quantity, SUM(revenue) as total_revenue
        FROM sales
        WHERE date = '2026-02-16'
        GROUP BY product_id
        """,
        """
        CREATE TABLE IF NOT EXISTS user_sessions AS
        SELECT user_id, session_id, MIN(timestamp) as session_start, MAX(timestamp) as session_end
        FROM events
        WHERE date >= '2026-02-01'
        GROUP BY user_id, session_id
        """,
        """
        SELECT t1.user_id, t1.event_count, t2.purchase_amount
        FROM user_events t1
        JOIN user_purchases t2 ON t1.user_id = t2.user_id
        WHERE t1.date >= '2026-02-01' AND t2.date >= '2026-02-01'
        """
    ]

    def build_job_config(
            self,
            complexity: str = "medium",
            query: str = None,
            **kwargs
    ) -> Dict[str, Any]:
        """
        Build Hive job configuration.

        Args:
            complexity: Job complexity
            query: Hive query (auto-generated if None)
            **kwargs: Additional configuration

        Returns:
            Job configuration dictionary
        """
        if not query:
            query = random.choice(self.HIVE_QUERIES)

        bucket = f"gs://{self.project_id}-hive-jobs"

        # Hive properties
        properties = {
            "hive.exec.dynamic.partition": "true",
            "hive.exec.dynamic.partition.mode": "nonstrict",
            "hive.exec.max.dynamic.partitions": "10000",
            "hive.vectorized.execution.enabled": "true",
            "hive.optimize.sort.dynamic.partition": "true",
            "mapreduce.job.reduces": str(self._get_num_reducers(complexity))
        }

        return {
            "queryList": {
                "queries": [query.strip()]
            },
            "scriptVariables": {
                "DATE": "2026-02-16",
                "INPUT_PATH": f"{bucket}/input",
                "OUTPUT_PATH": f"{bucket}/output"
            },
            "properties": properties,
            "jarFileUris": [
                f"{bucket}/libs/hive-jdbc-3.1.3.jar",
                f"{bucket}/libs/hadoop-common-3.3.0.jar"
            ]
        }

    def _get_num_reducers(self, complexity: str) -> int:
        """Get number of reducers"""
        reducers_map = {
            "simple": random.randint(1, 10),
            "medium": random.randint(10, 50),
            "complex": random.randint(50, 200)
        }
        return reducers_map.get(complexity, reducers_map["medium"])
