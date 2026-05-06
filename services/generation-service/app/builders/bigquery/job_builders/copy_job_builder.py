"""
Builder for BigQuery copy jobs.

Handles copying tables within BigQuery.
"""

from typing import Dict, Any, Optional, List
import random

from .base_job_builder import BaseJobBuilder
from app.models.gcp.bigquery.job_configuration import (
    JobConfiguration, CopyConfiguration
)
from app.models.gcp.bigquery.job_statistics import (
    JobStatistics, CopyStatistics
)
from app.models.gcp.bigquery.table_reference import TableReference


class CopyJobBuilder(BaseJobBuilder):
    """Builds realistic copy job entries"""

    def build_job_config(
            self,
            source_tables: List[TableReference],
            destination_table: TableReference,
            create_disposition: str = "CREATE_IF_NEEDED",
            write_disposition: str = "WRITE_TRUNCATE"
    ) -> JobConfiguration:
        """
        Build copy job configuration.

        Args:
            source_tables: List of source tables to copy
            destination_table: Destination table
            create_disposition: Create disposition
            write_disposition: Write disposition

        Returns:
            JobConfiguration instance
        """
        copy_config = CopyConfiguration(
            source_tables=source_tables,
            destination_table=destination_table,
            create_disposition=create_disposition,
            write_disposition=write_disposition
        )

        return JobConfiguration(
            job_type="COPY",
            copy=copy_config
        )

    def build_job_statistics(
            self,
            creation_time: int,
            start_time: int,
            end_time: int,
            total_rows: int = 100000,
            total_bytes: int = 10485760
    ) -> JobStatistics:
        """
        Build copy job statistics.

        Args:
            creation_time: Job creation time (ms)
            start_time: Job start time (ms)
            end_time: Job end time (ms)
            total_rows: Total rows copied
            total_bytes: Total bytes copied

        Returns:
            JobStatistics instance with copy stats
        """
        # Slot time for copy jobs (typically fast)
        duration_sec = (end_time - start_time) / 1000
        total_slot_ms = int(duration_sec * 1000 * random.uniform(0.2, 0.8))

        copy_stats = CopyStatistics(
            rows_copied=total_rows,
            bytes_copied=total_bytes
        )

        return JobStatistics(
            creation_time=creation_time,
            start_time=start_time,
            end_time=end_time,
            total_slot_ms=total_slot_ms,
            copy=copy_stats
        )
