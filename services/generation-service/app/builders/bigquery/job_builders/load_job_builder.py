"""
Builder for BigQuery load jobs.

Handles data loading from GCS or other sources.
"""

from typing import Dict, Any, Optional, List
import random

from .base_job_builder import BaseJobBuilder
from app.models.gcp.bigquery.job_configuration import (
    JobConfiguration, LoadConfiguration
)
from app.models.gcp.bigquery.job_statistics import (
    JobStatistics, LoadStatistics
)
from app.models.gcp.bigquery.table_reference import TableReference


class LoadJobBuilder(BaseJobBuilder):
    """Builds realistic load job entries"""

    # Common source formats
    SOURCE_FORMATS = [
        "CSV", "JSON", "AVRO", "PARQUET", "ORC", "DATASTORE_BACKUP"
    ]

    def build_job_config(
            self,
            destination_table: TableReference,
            source_uris: Optional[List[str]] = None,
            source_format: str = "CSV",
            write_disposition: str = "WRITE_APPEND",
            create_disposition: str = "CREATE_IF_NEEDED",
            skip_leading_rows: int = 1,
            autodetect: bool = False
    ) -> JobConfiguration:
        """
        Build load job configuration.

        Args:
            destination_table: Destination table reference
            source_uris: List of source URIs (GCS paths)
            source_format: Source file format
            write_disposition: Write disposition
            create_disposition: Create disposition
            skip_leading_rows: Rows to skip (for CSV)
            autodetect: Auto-detect schema

        Returns:
            JobConfiguration instance
        """
        # Generate source URIs if not provided
        if not source_uris:
            source_uris = self._generate_source_uris(
                destination_table,
                source_format
            )

        load_config = LoadConfiguration(
            source_uris=source_uris,
            destination_table=destination_table,
            source_format=source_format,
            create_disposition=create_disposition,
            write_disposition=write_disposition,
            skip_leading_rows=skip_leading_rows if source_format == "CSV" else 0,
            autodetect=autodetect,
            max_bad_records=0,
            ignore_unknown_values=False,
            allow_jagged_rows=False if source_format == "CSV" else None,
            allow_quoted_newlines=True if source_format == "CSV" else None
        )

        return JobConfiguration(
            job_type="LOAD",
            load=load_config
        )

    def build_job_statistics(
            self,
            creation_time: int,
            start_time: int,
            end_time: int,
            num_files: int = 1,
            file_size_mb: int = 100
    ) -> JobStatistics:
        """
        Build load job statistics.

        Args:
            creation_time: Job creation time (ms)
            start_time: Job start time (ms)
            end_time: Job end time (ms)
            num_files: Number of input files
            file_size_mb: Average file size in MB

        Returns:
            JobStatistics instance with load stats
        """
        # Calculate file sizes
        total_bytes = file_size_mb * 1024 * 1024 * num_files
        total_bytes = int(total_bytes * random.uniform(0.8, 1.2))

        # Estimate rows (assume ~1KB per row average)
        rows_loaded = int(total_bytes / 1024)
        rows_loaded = int(rows_loaded * random.uniform(0.9, 1.1))

        # Bad records (usually 0, sometimes a few)
        bad_records = 0
        if random.random() < 0.1:  # 10% chance of bad records
            bad_records = random.randint(1, 100)

        # Slot time for load jobs
        duration_sec = (end_time - start_time) / 1000
        total_slot_ms = int(duration_sec * 1000 * random.uniform(0.5, 2.0))

        load_stats = LoadStatistics(
            input_files=num_files,
            input_file_bytes=total_bytes,
            output_rows=rows_loaded,
            output_bytes=int(total_bytes * 1.1),  # Compressed vs stored
            bad_records=bad_records
        )

        return JobStatistics.create_for_load(
            creation_time=creation_time,
            start_time=start_time,
            end_time=end_time,
            total_slot_ms=total_slot_ms,
            load_stats=load_stats
        )

    def _generate_source_uris(
            self,
            destination: TableReference,
            source_format: str
    ) -> List[str]:
        """Generate realistic GCS source URIs"""

        bucket = f"gs://{self.project_id}-data"
        path = f"raw/{destination.dataset_id}/{destination.table_id}"

        # File extension based on format
        extension_map = {
            "CSV": "csv",
            "JSON": "json",
            "AVRO": "avro",
            "PARQUET": "parquet",
            "ORC": "orc"
        }
        ext = extension_map.get(source_format, "data")

        # Number of files
        num_files = random.choices(
            [1, 5, 10, 100],
            weights=[0.4, 0.3, 0.2, 0.1]
        )[0]

        if num_files == 1:
            return [f"{bucket}/{path}/data.{ext}"]
        else:
            # Use wildcard pattern
            return [f"{bucket}/{path}/data-*.{ext}"]
