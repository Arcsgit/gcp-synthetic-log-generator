"""
Adapter to bridge old service layer with new builder.

Converts new builder's Dict output to old LogEntry objects.
Maintains FULL quality - no compromises.
"""

from typing import List, Dict, Any
from datetime import datetime, timezone
import uuid

from app.models.common.log_entry import LogEntry
from app.builders.bigquery.bigquery_log_builder import BigQueryLogBuilder
from app.models.enums.bigquery_event_type import BigQueryEventType


class BigQueryBuilderAdapter:
    """
    Adapts new BigQueryLogBuilder to work with existing service layer.

    Converts rich audit log dictionaries to LogEntry objects.
    Generates realistic trace and span IDs for distributed tracing.
    """

    def __init__(
        self,
        project_id: str = "my-gcp-project",
        seed: int = None
    ):
        """
        Initialize adapter.

        Args:
            project_id: GCP project ID
            seed: Random seed
        """
        self.project_id = project_id
        self.new_builder = BigQueryLogBuilder(project_id, seed)

    def build_log_entry(self, event_type: BigQueryEventType) -> LogEntry:
        """
        Build a log entry for the given event type.

        Adapts new builder output to old LogEntry format with full quality.

        Args:
            event_type: BigQuery event type

        Returns:
            LogEntry object compatible with existing code
        """
        # Map event type to operation
        operation_map = {
            BigQueryEventType.QUERY_JOB: "query",
            BigQueryEventType.LOAD_JOB: "load",
            BigQueryEventType.EXTRACT_JOB: "extract",
            BigQueryEventType.TABLE_READ: "query",
            BigQueryEventType.TABLE_CHANGE: "query",
            BigQueryEventType.DATASET_OPERATION: "query"
        }

        operation = operation_map.get(event_type, "query")

        # Generate logs using new builder
        audit_logs = self.new_builder.build(
            operation=operation,
            timestamp=datetime.now(timezone.utc)
        )

        # Take the completion log (has full stats)
        # For query/load/extract/copy, we get [insertion, completion]
        # We want the completion log for full statistics
        if len(audit_logs) > 1:
            audit_log = audit_logs[-1]  # Completion log
        else:
            audit_log = audit_logs[0]  # Single log

        # Convert to LogEntry
        return self._convert_to_log_entry(audit_log)

    def _convert_to_log_entry(self, audit_log: Dict[str, Any]) -> LogEntry:
        """
        Convert new audit log format to LogEntry model.

        Maintains FULL quality - no field compromises.

        Args:
            audit_log: Full audit log dictionary from new builder

        Returns:
            LogEntry object with all required fields
        """
        # Extract key fields
        proto_payload = audit_log.get("protoPayload", {})

        # ✅ Generate realistic trace and span IDs
        trace_id = self._generate_trace_id()
        span_id = self._generate_span_id()

        # ✅ Parse timestamps from ISO strings to datetime objects
        timestamp_str = audit_log.get("timestamp", "")
        receive_timestamp_str = audit_log.get("receiveTimestamp", timestamp_str)

        timestamp = self._parse_timestamp(timestamp_str)
        receive_timestamp = self._parse_timestamp(receive_timestamp_str)

        # ✅ Extract or generate labels
        labels = self._extract_labels(audit_log, proto_payload)

        # ✅ Create LogEntry with FULL quality
        log_entry = LogEntry(
            timestamp=timestamp,
            receive_timestamp=receive_timestamp,
            log_name=audit_log.get("logName", ""),
            severity=audit_log.get("severity", "INFO"),
            insert_id=audit_log.get("insertId", ""),
            resource=audit_log.get("resource", {}),
            trace=trace_id,
            span_id=span_id,
            labels=labels,
            proto_payload=proto_payload
        )

        return log_entry

    def _generate_trace_id(self) -> str:
        """
        Generate realistic Cloud Trace ID.

        Format: UUID without hyphens (matches GCP trace format)

        Returns:
            Trace ID string
        """
        return uuid.uuid4().hex

    def _generate_span_id(self) -> str:
        """
        Generate realistic Span ID.

        Format: 16-digit hex string (matches GCP span format)

        Returns:
            Span ID string
        """
        # Generate 8 bytes (64 bits) for span ID
        return uuid.uuid4().hex[:16]

    def _parse_timestamp(self, timestamp_str: str) -> datetime:
        """
        Parse ISO 8601 timestamp string to datetime object.

        Args:
            timestamp_str: ISO 8601 timestamp string

        Returns:
            datetime object
        """
        if not timestamp_str:
            return datetime.now(timezone.utc)

        try:
            # Remove 'Z' suffix and parse
            if timestamp_str.endswith('Z'):
                timestamp_str = timestamp_str[:-1] + '+00:00'

            # Parse ISO format
            return datetime.fromisoformat(timestamp_str.replace('Z', '+00:00'))

        except (ValueError, AttributeError):
            # Fallback to current time if parsing fails
            return datetime.now(timezone.utc)

    def _extract_labels(
        self,
        audit_log: Dict[str, Any],
        proto_payload: Dict[str, Any]
    ) -> Dict[str, str]:
        """
        Extract or generate realistic labels for the log entry.

        Args:
            audit_log: Full audit log
            proto_payload: Proto payload section

        Returns:
            Dictionary of labels
        """
        labels = {}

        # Extract resource information for labels
        resource = audit_log.get("resource", {})
        resource_labels = resource.get("labels", {})

        # Add compute resource name if applicable
        if resource.get("type") == "bigquery_project":
            project_id = resource_labels.get("project_id", self.project_id)
            labels["compute.googleapis.com/resource_name"] = project_id

        # Add method-based labels
        method_name = proto_payload.get("methodName", "")
        if "JobService" in method_name:
            labels["job.type"] = self._extract_job_type(method_name)
        elif "DatasetService" in method_name:
            labels["resource.type"] = "dataset"
        elif "TableService" in method_name:
            labels["resource.type"] = "table"

        # Add metadata-based labels
        metadata = proto_payload.get("metadata", {})

        if "jobChange" in metadata:
            job_change = metadata["jobChange"]
            job = job_change.get("job", {})
            job_config = job.get("jobConfig", {})
            job_type = job_config.get("type", "")
            if job_type:
                labels["bigquery.job.type"] = job_type.lower()

        if "jobInsertion" in metadata:
            job_insertion = metadata["jobInsertion"]
            job = job_insertion.get("job", {})
            job_config = job.get("jobConfig", {})
            job_type = job_config.get("type", "")
            if job_type:
                labels["bigquery.job.type"] = job_type.lower()

        return labels if labels else None

    def _extract_job_type(self, method_name: str) -> str:
        """
        Extract job type from method name.

        Args:
            method_name: GCP method name

        Returns:
            Job type string
        """
        if "InsertJob" in method_name:
            return "insert"
        elif "JobCompleted" in method_name:
            return "completed"
        elif "GetQueryResults" in method_name:
            return "query"
        else:
            return "unknown"
