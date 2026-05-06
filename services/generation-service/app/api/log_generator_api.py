"""
API for generating BigQuery audit logs.
"""

from typing import Dict, Any, List, Optional
from datetime import datetime, timedelta, timezone
import json

from app.builders.bigquery.bigquery_log_builder import BigQueryLogBuilder

class LogGeneratorAPI:
    """
    High-level API for generating synthetic BigQuery audit logs.

    Example:
        api = LogGeneratorAPI(project_id="my-project")
        logs = api.generate_query_logs(count=100)
        api.export_to_file(logs, "output.jsonl")
    """

    def __init__(
            self,
            project_id: str,
            seed: Optional[int] = None
    ):
        """
        Initialize the log generator API.

        Args:
            project_id: GCP project ID
            seed: Random seed for reproducibility
        """
        self.project_id = project_id
        self.seed = seed
        self.builder = BigQueryLogBuilder(project_id, seed)

    def generate_query_logs(
            self,
            count: int = 10,
            query_type: str = "analytics",
            complexity: str = "medium",
            start_time: Optional[datetime] = None,
            time_range_hours: int = 24,
            cache_hit_rate: float = 0.15,
            failure_rate: float = 0.05
    ) -> List[Dict[str, Any]]:
        """
        Generate query job audit logs.

        Args:
            count: Number of query jobs to generate
            query_type: Type of queries (analytics, etl, ml, reporting)
            complexity: Query complexity (simple, medium, complex)
            start_time: Start of time range (defaults to now)
            time_range_hours: Time range to distribute logs across
            cache_hit_rate: Probability of cache hits (0.0 to 1.0)
            failure_rate: Probability of job failures (0.0 to 1.0)

        Returns:
            List of audit log entries (includes insertion + completion for each job)
        """
        import random

        if not start_time:
            start_time = datetime.now(timezone.utc)

        all_logs = []

        for i in range(count):
            # Distribute timestamps across time range
            offset_seconds = random.randint(0, time_range_hours * 3600)
            timestamp = start_time - timedelta(seconds=offset_seconds)

            # Determine cache hit
            cache_hit = random.random() < cache_hit_rate

            # Determine failure
            should_fail = random.random() < failure_rate

            # Generate logs for this job
            logs = self.builder.build_query_job(
                timestamp=timestamp,
                query_type=query_type,
                complexity=complexity,
                cache_hit=cache_hit,
                should_fail=should_fail
            )

            all_logs.extend(logs)

        return all_logs

    def generate_load_logs(
            self,
            count: int = 10,
            source_format: str = "CSV",
            start_time: Optional[datetime] = None,
            time_range_hours: int = 24
    ) -> List[Dict[str, Any]]:
        """
        Generate load job audit logs.

        Args:
            count: Number of load jobs to generate
            source_format: Source file format (CSV, JSON, AVRO, PARQUET)
            start_time: Start of time range
            time_range_hours: Time range to distribute logs across

        Returns:
            List of audit log entries
        """
        import random

        if not start_time:
            start_time = datetime.now(timezone.utc)

        all_logs = []

        for _ in range(count):
            offset_seconds = random.randint(0, time_range_hours * 3600)
            timestamp = start_time - timedelta(seconds=offset_seconds)

            logs = self.builder.build_load_job(
                timestamp=timestamp,
                source_format=source_format
            )

            all_logs.extend(logs)

        return all_logs

    def generate_extract_logs(
            self,
            count: int = 10,
            destination_format: str = "CSV",
            start_time: Optional[datetime] = None,
            time_range_hours: int = 24
    ) -> List[Dict[str, Any]]:
        """
        Generate extract job audit logs.

        Args:
            count: Number of extract jobs to generate
            destination_format: Destination file format
            start_time: Start of time range
            time_range_hours: Time range to distribute logs across

        Returns:
            List of audit log entries
        """
        import random

        if not start_time:
            start_time = datetime.now(timezone.utc)

        all_logs = []

        for _ in range(count):
            offset_seconds = random.randint(0, time_range_hours * 3600)
            timestamp = start_time - timedelta(seconds=offset_seconds)

            logs = self.builder.build_extract_job(
                timestamp=timestamp,
                destination_format=destination_format
            )

            all_logs.extend(logs)

        return all_logs

    def generate_mixed_logs(
            self,
            total_count: int = 100,
            query_weight: float = 0.7,
            load_weight: float = 0.15,
            extract_weight: float = 0.10,
            copy_weight: float = 0.05,
            start_time: Optional[datetime] = None,
            time_range_hours: int = 24
    ) -> List[Dict[str, Any]]:
        """
        Generate a realistic mix of different job types.

        Args:
            total_count: Total number of jobs to generate
            query_weight: Proportion of query jobs
            load_weight: Proportion of load jobs
            extract_weight: Proportion of extract jobs
            copy_weight: Proportion of copy jobs
            start_time: Start of time range
            time_range_hours: Time range to distribute logs across

        Returns:
            List of audit log entries, sorted by timestamp
        """
        import random

        if not start_time:
            start_time = datetime.now(timezone.utc)

        # Calculate counts for each job type
        num_query = int(total_count * query_weight)
        num_load = int(total_count * load_weight)
        num_extract = int(total_count * extract_weight)
        num_copy = int(total_count * copy_weight)

        all_logs = []

        # Generate query logs
        all_logs.extend(self.generate_query_logs(
            count=num_query,
            start_time=start_time,
            time_range_hours=time_range_hours
        ))

        # Generate load logs
        all_logs.extend(self.generate_load_logs(
            count=num_load,
            start_time=start_time,
            time_range_hours=time_range_hours
        ))

        # Generate extract logs
        all_logs.extend(self.generate_extract_logs(
            count=num_extract,
            start_time=start_time,
            time_range_hours=time_range_hours
        ))

        # Generate copy logs
        for _ in range(num_copy):
            offset_seconds = random.randint(0, time_range_hours * 3600)
            timestamp = start_time - timedelta(seconds=offset_seconds)

            logs = self.builder.build_copy_job(timestamp=timestamp)
            all_logs.extend(logs)

        # Sort by timestamp
        all_logs.sort(key=lambda x: x['timestamp'], reverse=True)

        return all_logs

    def export_to_file(
            self,
            logs: List[Dict[str, Any]],
            output_path: str,
            format: str = "jsonl"
    ):
        """
        Export logs to file.

        Args:
            logs: List of log entries
            output_path: Output file path
            format: Output format (jsonl, json)
        """
        with open(output_path, 'w') as f:
            if format == "jsonl":
                for log in logs:
                    f.write(json.dumps(log) + "\n")
            elif format == "json":
                json.dump(logs, f, indent=2)
            else:
                raise ValueError(f"Unsupported format: {format}")

        print(f"Exported {len(logs)} log entries to {output_path}")

    def export_to_bigquery_schema(
            self,
            logs: List[Dict[str, Any]],
            output_path: str
    ):
        """
        Export logs in BigQuery import-ready format.

        Args:
            logs: List of log entries
            output_path: Output file path (JSON format)
        """
        self.export_to_file(logs, output_path, format="jsonl")

        print(f"\nTo import to BigQuery:")
        print(f"bq load --source_format=NEWLINE_DELIMITED_JSON \\")
        print(f"  {self.project_id}:audit_logs.bigquery_logs \\")
        print(f"  {output_path}")

    def generate_time_series(
            self,
            days: int = 7,
            logs_per_day: int = 100,
            end_time: Optional[datetime] = None
    ) -> List[Dict[str, Any]]:
        """
        Generate a time series of logs spanning multiple days.

        Args:
            days: Number of days to generate
            logs_per_day: Number of logs per day
            end_time: End time (defaults to now)

        Returns:
            List of audit log entries
        """
        if not end_time:
            end_time = datetime.now(timezone.utc)
        all_logs = []
        for day in range(days):
            day_start = end_time - timedelta(days=day)

            day_logs = self.generate_mixed_logs(
                total_count=logs_per_day,
                start_time=day_start,
                time_range_hours=24
            )
            all_logs.extend(day_logs)
        # Sort by timestamp (newest first)
        all_logs.sort(key=lambda x: x['timestamp'], reverse=True)
        return all_logs
