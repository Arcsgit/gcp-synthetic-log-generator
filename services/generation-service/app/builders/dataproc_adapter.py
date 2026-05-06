"""
Adapter to bridge old service layer with new DataProc builder.

Converts new builder's Dict output to old LogEntry objects.
"""

from typing import List, Dict, Any
from datetime import datetime, timezone
import uuid

from app.models.common.log_entry import LogEntry
from app.builders.dataproc.dataproc_log_builder import DataProcLogBuilder
from app.models.enums.dataproc_event_type import DataprocEventType


class DataProcBuilderAdapter:
    """
    Adapts new DataProcLogBuilder to work with existing service layer.

    Converts rich audit log dictionaries to LogEntry objects.
    """

    def __init__(
            self,
            project_id: str = "my-gcp-project",
            region: str = "us-central1",
            seed: int = None
    ):
        """
        Initialize adapter.

        Args:
            project_id: GCP project ID
            region: GCP region
            seed: Random seed
        """
        self.project_id = project_id
        self.region = region
        self.new_builder = DataProcLogBuilder(project_id, region, seed)

    def build_log_entry(self, event_type: DataprocEventType) -> LogEntry:
        """
        Build a log entry for the given event type.

        Adapts new builder output to old LogEntry format.

        Args:
            event_type: DataProc event type

        Returns:
            LogEntry object compatible with existing code
        """
        # Map event type to operation and job type
        operation, job_type, complexity = self._map_event_type(event_type)

        # Generate logs using new builder
        audit_logs = self.new_builder.build(
            operation=operation,
            timestamp=datetime.now(timezone.utc),
            job_type=job_type,
            complexity=complexity
        )

        # Take the completion log (has full stats)
        if len(audit_logs) > 1:
            audit_log = audit_logs[-1]  # Completion log
        else:
            audit_log = audit_logs[0]  # Single log

        # Convert to LogEntry
        return self._convert_to_log_entry(audit_log)

    def _map_event_type(self, event_type: DataprocEventType) -> tuple:
        """
        Map event type to operation, job type, and complexity.

        Args:
            event_type: DataProc event type

        Returns:
            Tuple of (operation, job_type, complexity)
        """
        import random

        # Map from your existing enum to operations
        event_map = {
            # Job events
            DataprocEventType.JOB_SUBMIT: ("job", "spark", "medium"),
            DataprocEventType.JOB_SETUP: ("job", "spark", "medium"),
            DataprocEventType.JOB_START: ("job", "pyspark", "medium"),
            DataprocEventType.JOB_RUNNING: ("job", "spark", "medium"),
            DataprocEventType.JOB_COMPLETE: ("job", "spark", "medium"),
            DataprocEventType.JOB_CANCEL: ("job", "spark", "simple"),
            DataprocEventType.JOB_ERROR: ("job", "spark", "medium"),
            DataprocEventType.JOB_DELETE: ("job", "spark", "simple"),

            # Cluster events
            DataprocEventType.CLUSTER_CREATE: ("cluster_create", None, None),
            DataprocEventType.CLUSTER_UPDATE: ("cluster_update", None, None),
            DataprocEventType.CLUSTER_DELETE: ("cluster_delete", None, None),
            DataprocEventType.CLUSTER_START: ("cluster_create", None, None),
            DataprocEventType.CLUSTER_STOP: ("cluster_delete", None, None),
            DataprocEventType.CLUSTER_DIAGNOSE: ("cluster_update", None, None),
            DataprocEventType.CLUSTER_REPAIR: ("cluster_update", None, None),

            # Spark application events
            DataprocEventType.SPARK_APPLICATION_START: ("job", "spark", "complex"),
            DataprocEventType.SPARK_STAGE_START: ("job", "spark", "complex"),
            DataprocEventType.SPARK_STAGE_COMPLETE: ("job", "spark", "complex"),
            DataprocEventType.SPARK_TASK_START: ("job", "spark", "complex"),
            DataprocEventType.SPARK_TASK_COMPLETE: ("job", "spark", "complex"),
            DataprocEventType.SPARK_EXECUTOR_ADDED: ("job", "spark", "complex"),
            DataprocEventType.SPARK_EXECUTOR_REMOVED: ("job", "spark", "complex"),
            DataprocEventType.SPARK_SQL_QUERY: ("job", "spark", "medium"),

            # YARN events
            DataprocEventType.YARN_RESOURCE_MANAGER: ("job", "hadoop", "medium"),
            DataprocEventType.YARN_NODE_MANAGER: ("job", "hadoop", "medium"),
            DataprocEventType.YARN_CONTAINER_ALLOCATED: ("job", "hadoop", "medium"),
            DataprocEventType.YARN_CONTAINER_RELEASED: ("job", "hadoop", "simple"),
            DataprocEventType.YARN_APPLICATION_SUBMIT: ("job", "hadoop", "medium"),

            # HDFS events
            DataprocEventType.HDFS_NAMENODE: ("cluster_update", None, None),
            DataprocEventType.HDFS_DATANODE: ("cluster_update", None, None),
            DataprocEventType.HDFS_BLOCK_REPORT: ("cluster_update", None, None),
            DataprocEventType.HDFS_FILE_CREATE: ("job", "hadoop", "simple"),
            DataprocEventType.HDFS_FILE_DELETE: ("job", "hadoop", "simple"),

            # Autoscaler events
            DataprocEventType.AUTOSCALER_SCALE_UP: ("cluster_update", None, None),
            DataprocEventType.AUTOSCALER_SCALE_DOWN: ("cluster_update", None, None),
            DataprocEventType.AUTOSCALER_POLICY_UPDATE: ("cluster_update", None, None),

            # Batch & workflow events
            DataprocEventType.BATCH_CREATE: ("job", "spark", "medium"),
            DataprocEventType.BATCH_DELETE: ("job", "spark", "simple"),
            DataprocEventType.WORKFLOW_INSTANTIATE: ("job", "spark", "complex"),
            DataprocEventType.WORKFLOW_COMPLETE: ("job", "spark", "complex"),

            # Session events
            DataprocEventType.SESSION_CREATE: ("cluster_create", None, None),
            DataprocEventType.SESSION_DELETE: ("cluster_delete", None, None),
            DataprocEventType.SESSION_TERMINATE: ("cluster_delete", None, None),

            # Node group events
            DataprocEventType.NODE_GROUP_CREATE: ("cluster_update", None, None),
            DataprocEventType.NODE_GROUP_RESIZE: ("cluster_update", None, None),
            DataprocEventType.NODE_GROUP_REPAIR: ("cluster_update", None, None),
        }

        return event_map.get(
            event_type,
            ("job", "spark", "medium")  # Default
        )

    def _convert_to_log_entry(self, audit_log: Dict[str, Any]) -> LogEntry:
        """
        Convert new audit log format to LogEntry model.

        Args:
            audit_log: Full audit log dictionary from new builder

        Returns:
            LogEntry object with all required fields
        """
        # Extract key fields
        proto_payload = audit_log.get("protoPayload", {})

        # Generate realistic trace and span IDs
        trace_id = self._generate_trace_id()
        span_id = self._generate_span_id()

        # Parse timestamps
        timestamp_str = audit_log.get("timestamp", "")
        receive_timestamp_str = audit_log.get("receiveTimestamp", timestamp_str)

        timestamp = self._parse_timestamp(timestamp_str)
        receive_timestamp = self._parse_timestamp(receive_timestamp_str)

        # Extract or generate labels
        labels = self._extract_labels(audit_log, proto_payload)

        # Create LogEntry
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
        """Generate realistic Cloud Trace ID"""
        return uuid.uuid4().hex

    def _generate_span_id(self) -> str:
        """Generate realistic Span ID"""
        return uuid.uuid4().hex[:16]

    def _parse_timestamp(self, timestamp_str: str) -> datetime:
        """Parse ISO 8601 timestamp string to datetime object"""
        if not timestamp_str:
            return datetime.now(timezone.utc)

        try:
            if timestamp_str.endswith('Z'):
                timestamp_str = timestamp_str[:-1] + '+00:00'

            return datetime.fromisoformat(timestamp_str.replace('Z', '+00:00'))

        except (ValueError, AttributeError):
            return datetime.now(timezone.utc)

    def _extract_labels(
            self,
            audit_log: Dict[str, Any],
            proto_payload: Dict[str, Any]
    ) -> Dict[str, str]:
        """Extract or generate realistic labels"""
        labels = {}

        # Extract resource information
        resource = audit_log.get("resource", {})
        resource_labels = resource.get("labels", {})

        # Add resource labels
        if resource.get("type") == "cloud_dataproc_cluster":
            cluster_name = resource_labels.get("cluster_name", "")
            if cluster_name:
                labels["cluster.name"] = cluster_name

        # Add method-based labels
        method_name = proto_payload.get("methodName", "")
        if "JobController" in method_name:
            labels["resource.type"] = "job"
        elif "ClusterController" in method_name:
            labels["resource.type"] = "cluster"

        # Add metadata-based labels
        metadata = proto_payload.get("metadata", {})

        if "jobSubmission" in metadata:
            job = metadata["jobSubmission"].get("job", {})
            job_labels = job.get("labels", {})
            labels.update(job_labels)

        if "jobCompletion" in metadata:
            job = metadata["jobCompletion"].get("job", {})
            job_labels = job.get("labels", {})
            labels.update(job_labels)

        return labels if labels else None
