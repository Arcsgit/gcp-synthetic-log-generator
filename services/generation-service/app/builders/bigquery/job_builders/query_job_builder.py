"""
Builder for BigQuery query jobs.

Handles query-specific configuration and statistics.
"""

from typing import Dict, Any, Optional, List
from datetime import datetime
import random

from .base_job_builder import BaseJobBuilder
from app.models.gcp.bigquery.job_configuration import (
    JobConfiguration, QueryConfiguration
)
from app.models.gcp.bigquery.job_statistics import (
    JobStatistics, QueryStatistics
)
from app.models.gcp.bigquery.table_reference import TableReference


class QueryJobBuilder(BaseJobBuilder):
    """Builds realistic query job entries"""

    def build_job_config(
            self,
            query_type: str = "analytics",
            complexity: str = "medium",
            use_cache: bool = True,
            destination_table: Optional[TableReference] = None,
            write_disposition: str = "WRITE_TRUNCATE"
    ) -> JobConfiguration:
        """
        Build query job configuration.

        Args:
            query_type: Type of query (analytics, etl, ml, reporting)
            complexity: Query complexity (simple, medium, complex)
            use_cache: Whether to use query cache
            destination_table: Optional destination table
            write_disposition: Write disposition if destination table exists

        Returns:
            JobConfiguration instance
        """
        # Generate realistic query
        query, referenced_tables = self.bq_gen.generate_query(
            query_type=query_type,
            complexity=complexity
        )

        query_config = QueryConfiguration(
            query=query,
            destination_table=destination_table,
            create_disposition="CREATE_IF_NEEDED",
            write_disposition=write_disposition,
            priority="INTERACTIVE",
            use_legacy_sql=False,
            use_query_cache=use_cache,
            flatten_results=False,
            maximum_billing_tier=1,
            allow_large_results=destination_table is not None
        )

        return JobConfiguration(
            job_type="QUERY",
            query=query_config
        )

    def build_job_statistics(
            self,
            creation_time: int,
            start_time: int,
            end_time: int,
            query_complexity: str = "medium",
            cache_hit: bool = False,
            statement_type: str = "SELECT"
    ) -> JobStatistics:
        """
        Build query job statistics.

        Args:
            creation_time: Job creation time (ms)
            start_time: Job start time (ms)
            end_time: Job end time (ms)
            query_complexity: Query complexity
            cache_hit: Whether query hit cache
            statement_type: SQL statement type

        Returns:
            JobStatistics instance with query stats
        """
        # Generate bytes processed
        bytes_processed, bytes_billed = self.bq_gen.generate_bytes_processed(
            query_complexity
        )

        # Generate slot time
        total_slot_ms = self.bq_gen.generate_slot_time(
            bytes_processed,
            is_cached=cache_hit
        )

        # Cache hit means no billing
        if cache_hit:
            bytes_billed = 0
            total_slot_ms = random.randint(10, 100)

        # Billing tier (1 for on-demand)
        billing_tier = 1

        # Number of partitions processed
        num_partitions = random.randint(1, 50) if query_complexity != "simple" else 1

        # Output rows
        output_rows = self._estimate_output_rows(statement_type, query_complexity)

        # Build query statistics
        query_stats = QueryStatistics(
            total_bytes_processed=bytes_processed,
            total_bytes_billed=bytes_billed,
            billing_tier=billing_tier,
            total_slot_ms=total_slot_ms,
            cache_hit=cache_hit,
            statement_type=statement_type,
            estimated_bytes_processed=int(bytes_processed * random.uniform(0.9, 1.1)),
            total_partitions_processed=num_partitions,
            output_row_count=output_rows
        )

        return JobStatistics.create_for_query(
            creation_time=creation_time,
            start_time=start_time,
            end_time=end_time,
            total_slot_ms=total_slot_ms,
            query_stats=query_stats
        )

    def _estimate_output_rows(
            self,
            statement_type: str,
            complexity: str
    ) -> int:
        """
        Estimate output row count based on query type.

        Args:
            statement_type: SQL statement type
            complexity: Query complexity

        Returns:
            Estimated row count
        """
        if statement_type in ["INSERT", "UPDATE", "DELETE", "MERGE"]:
            # DML statements
            ranges = {
                "simple": (1, 1000),
                "medium": (1000, 100000),
                "complex": (100000, 10000000)
            }
        else:
            # SELECT statements
            ranges = {
                "simple": (1, 100),
                "medium": (100, 10000),
                "complex": (10000, 1000000)
            }

        min_rows, max_rows = ranges.get(complexity, (1, 1000))
        return random.randint(min_rows, max_rows)

    def build_referenced_tables(
            self,
            num_tables: int = 1
    ) -> List[TableReference]:
        """
        Build list of referenced tables.

        Args:
            num_tables: Number of tables to reference

        Returns:
            List of TableReference instances
        """
        tables = []

        for _ in range(num_tables):
            dataset = self.bq_gen.get_random_dataset()
            table = self.bq_gen.get_random_table(dataset)

            tables.append(TableReference(
                project_id=self.project_id,
                dataset_id=dataset,
                table_id=table
            ))

        return tables
