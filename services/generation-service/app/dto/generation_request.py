"""Request DTOs for log generation"""

from typing import Literal, Optional, List
from pydantic import BaseModel, Field, field_validator


class GenerationRequest(BaseModel):
    """
    Request for log generation (single or multi-service).

    Supports three modes:
    1. Legacy: logs_per_type + enable_* flags (backward compatible)
    2. Modern: total_logs (smart distribution)
    3. Scenario: Called by orchestrator with total_logs
    """

    service_type: Literal["BIGQUERY", "DATAPROC", "PUBSUB", "CLOUD_FUNCTIONS", "CLOUD_STORAGE", "NETWORKING"] = Field(
        description="GCP service type"
    )

    # ==================== Log Count Parameters ====================

    # Legacy parameter (backward compatible)
    logs_per_type: Optional[int] = Field(
        default=10,
        ge=1,
        le=10000,
        description="[Legacy] Number of logs per event type"
    )

    # Modern parameter (preferred)
    total_logs: Optional[int] = Field(
        default=None,
        ge=1,
        le=100000,
        description="[Modern] Total number of logs to generate"
    )

    # ==================== Legacy Enable Flags (BigQuery) ====================
    # Keep for backward compatibility with existing API users

    enable_query_jobs: bool = Field(default=False, description="[Legacy] Enable QUERY_JOB events")
    enable_load_jobs: bool = Field(default=False, description="[Legacy] Enable LOAD_JOB events")
    enable_extract_jobs: bool = Field(default=False, description="[Legacy] Enable EXTRACT_JOB events")
    enable_table_reads: bool = Field(default=False, description="[Legacy] Enable TABLE_READ events")
    enable_table_changes: bool = Field(default=False, description="[Legacy] Enable TABLE_CHANGE events")
    enable_dataset_operations: bool = Field(default=False, description="[Legacy] Enable DATASET_OPERATION events")

    # ==================== Legacy Enable Flags (Dataproc) ====================
    # Keep for backward compatibility

    enable_job_events: bool = Field(default=False, description="[Legacy] Enable Dataproc job events")
    enable_cluster_events: bool = Field(default=False, description="[Legacy] Enable cluster events")
    enable_spark_events: bool = Field(default=False, description="[Legacy] Enable Spark events")
    enable_yarn_events: bool = Field(default=False, description="[Legacy] Enable YARN events")
    enable_hdfs_events: bool = Field(default=False, description="[Legacy] Enable HDFS events")
    enable_autoscaler_events: bool = Field(default=False, description="[Legacy] Enable autoscaler events")

    # ==================== Modern Event Filtering ====================

    event_types: Optional[List[str]] = Field(
        default=None,
        description="[Modern] Generate only specific event types (e.g., ['QUERY_JOB', 'LOAD_JOB'])"
    )

    # ==================== Common Parameters ====================

    error_rate: float = Field(default=0.05, ge=0.0, le=0.3)
    warning_rate: float = Field(default=0.10, ge=0.0, le=0.5)

    timestamp_pattern: Literal["STEADY_STREAM", "BURST_LOAD", "BUSINESS_HOURS", "RANDOM"] = Field(
        default="STEADY_STREAM"
    )

    time_range_minutes: int = Field(default=60, ge=1, le=1440)

    output_file_name: Optional[str] = Field(
        default=None,
        description="Custom output filename (without path)"
    )

    seed: Optional[int] = Field(
        default=None,
        description="Random seed for reproducibility"
    )

    def get_effective_total_logs(self, service_id: str) -> int:
        """
        Calculate effective total logs for this request.

        ✅ FIXED: Clearer priority logic
        """
        from app.core.service_registry import service_registry

        # Priority 1: Explicit total_logs (modern mode)
        if self.total_logs is not None and self.total_logs > 0:
            return self.total_logs

        # Priority 2: logs_per_type (if set)
        if self.logs_per_type is not None and self.logs_per_type > 0:
            service = service_registry.get_service(service_id)

            # Check if legacy flags are used
            if service_id == "BIGQUERY":
                enabled_count = sum([
                    self.enable_query_jobs,
                    self.enable_load_jobs,
                    self.enable_extract_jobs,
                    self.enable_table_reads,
                    self.enable_table_changes,
                    self.enable_dataset_operations,
                ])
                if enabled_count > 0:
                    return self.logs_per_type * enabled_count

            elif service_id == "DATAPROC":
                # Count enabled event types based on flags
                enabled_types = []
                if self.enable_job_events:
                    enabled_types.extend([1, 1, 1, 1])  # 4 job events
                if self.enable_cluster_events:
                    enabled_types.extend([1, 1, 1])  # 3 cluster events
                if self.enable_spark_events:
                    enabled_types.extend([1, 1, 1])  # 3 spark events
                if self.enable_yarn_events:
                    enabled_types.extend([1, 1])  # 2 yarn events
                if self.enable_hdfs_events:
                    enabled_types.extend([1, 1])  # 2 hdfs events
                if self.enable_autoscaler_events:
                    enabled_types.extend([1, 1])  # 2 autoscaler events

                if len(enabled_types) > 0:
                    return self.logs_per_type * len(enabled_types)

            # If event_types filter is used
            event_count = len(service.event_types)
            if self.event_types:
                event_count = len(self.event_types)
            return self.logs_per_type * event_count

        # Priority 3: Default fallback (10 per type)
        service = service_registry.get_service(service_id)
        default_logs_per_type = 10
        return default_logs_per_type * len(service.event_types)

    class Config:
        json_schema_extra = {
            "examples": [
                {
                    "title": "Modern Mode - Total Logs",
                    "value": {
                        "service_type": "BIGQUERY",
                        "total_logs": 1000,
                        "error_rate": 0.05,
                        "timestamp_pattern": "BURST_LOAD"
                    }
                },
                {
                    "title": "Legacy Mode - Logs Per Type",
                    "value": {
                        "service_type": "BIGQUERY",
                        "logs_per_type": 50,
                        "enable_query_jobs": True,
                        "enable_load_jobs": True,
                        "error_rate": 0.08
                    }
                }
            ]
        }
