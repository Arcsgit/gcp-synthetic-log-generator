"""
Builder for BigQuery extract jobs.

Handles exporting table data to GCS.
"""

from typing import Dict, Any, Optional, List
import random

from .base_job_builder import BaseJobBuilder
from app.models.gcp.bigquery.job_configuration import (
    JobConfiguration, ExtractConfiguration
)
from app.models.gcp.bigquery.job_statistics import (
    JobStatistics, ExtractStatistics
)
from app.models.gcp.bigquery.table_reference import TableReference


class ExtractJobBuilder(BaseJobBuilder):
    """Builds realistic extract job entries"""

    # Destination formats
    DESTINATION_FORMATS = ["CSV", "JSON", "AVRO", "PARQUET"]

    def build_job_config(
            self,
            source_table: TableReference,
            destination_uris: Optional[List[str]] = None,
            destination_format: str = "CSV",
            compression: str = "GZIP",
            print_header: bool = True
    ) -> JobConfiguration:
        """
        Build extract job configuration.

        Args:
            source_table: Source table to extract
            destination_uris: List of destination URIs (GCS paths)
            destination_format: Output file format
            compression: Compression type
            print_header: Include header row (CSV only)

        Returns:
            JobConfiguration instance
        """
        # Generate destination URIs if not provided
        if not destination_uris:
            destination_uris = self._generate_destination_uris(
                source_table,
                destination_format
            )

        extract_config = ExtractConfiguration(
            destination_uris=destination_uris,
            source_table=source_table,
            destination_format=destination_format,
            compression=compression,
            field_delimiter="," if destination_format == "CSV" else None,
            print_header=print_header if destination_format == "CSV" else None
        )

        return JobConfiguration(
            job_type="EXTRACT",
            extract=extract_config
        )

    def build_job_statistics(
            self,
            creation_time: int,
            start_time: int,
            end_time: int,
            num_output_files: int = 1,
            total_rows: int = 10000
    ) -> JobStatistics:
        """
        Build extract job statistics.

        Args:
            creation_time: Job creation time (ms)
            start_time: Job start time (ms)
            end_time: Job end time (ms)
            num_output_files: Number of output files created
            total_rows: Total rows extracted

        Returns:
            JobStatistics instance with extract stats
        """
        # Slot time for extract jobs
        duration_sec = (end_time - start_time) / 1000
        total_slot_ms = int(duration_sec * 1000 * random.uniform(0.3, 1.5))

        # File counts per URI (if multiple URIs)
        file_counts = [num_output_files] if num_output_files == 1 else self._distribute_files(num_output_files)

        extract_stats = ExtractStatistics(
            destination_uri_file_counts=file_counts,
            input_rows=total_rows
        )

        return JobStatistics.create_for_extract(
            creation_time=creation_time,
            start_time=start_time,
            end_time=end_time,
            total_slot_ms=total_slot_ms,
            extract_stats=extract_stats
        )

    def _generate_destination_uris(
            self,
            source: TableReference,
            destination_format: str
    ) -> List[str]:
        """Generate realistic GCS destination URIs"""

        bucket = f"gs://{self.project_id}-exports"
        path = f"{source.dataset_id}/{source.table_id}"

        # File extension based on format
        extension_map = {
            "CSV": "csv.gz",
            "JSON": "json.gz",
            "AVRO": "avro",
            "PARQUET": "parquet"
        }
        ext = extension_map.get(destination_format, "data")

        # Use wildcard pattern for multiple files
        return [f"{bucket}/{path}/export-*.{ext}"]

    def _distribute_files(self, total: int) -> List[int]:
        """Distribute file count across URIs"""
        # Simple case: one URI gets all files
        return [total]
