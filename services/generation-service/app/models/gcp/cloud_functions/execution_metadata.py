"""
Cloud Functions execution metadata models.
"""

from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field

from app.models.gcp.cloud_functions.function_reference import FunctionReference


class ExecutionMetrics(BaseModel):
    """Execution-time metrics for a single function invocation."""

    execution_id: str = Field(description="Unique execution ID")
    duration_ms: int = Field(description="Execution duration in milliseconds")
    memory_limit_mb: int = Field(description="Configured memory limit in MB")
    memory_used_mb: int = Field(description="Actual memory used in MB")
    cpu_allocation: str = Field(description="CPU allocation (Gen 2)")
    instance_id: str = Field(description="Instance that handled the invocation")
    cold_start: bool = Field(
        default=False,
        description="Whether this invocation caused a cold start"
    )
    cold_start_duration_ms: Optional[int] = Field(
        default=None,
        description="Cold start overhead in ms (if cold_start=True)"
    )
    concurrency: int = Field(
        default=1,
        description="Number of concurrent requests handled by this instance"
    )


class TriggerContext(BaseModel):
    """Context about what triggered the function invocation."""

    trigger_type: str = Field(description="Trigger type: HTTP, PUBSUB, STORAGE, etc.")
    trigger_metadata: Dict[str, Any] = Field(
        default_factory=dict,
        description="Trigger-specific metadata (topic, bucket, HTTP method, etc.)"
    )


class FunctionInvokeMetadata(BaseModel):
    """Metadata for a FUNCTION_INVOKE audit log entry."""

    function_ref: FunctionReference
    execution: ExecutionMetrics
    trigger: TriggerContext
    log_lines: List[str] = Field(
        default_factory=list,
        description="Sample stdout/stderr lines from the function"
    )


class FunctionCompleteMetadata(BaseModel):
    """Metadata for a FUNCTION_COMPLETE audit log entry."""

    function_ref: FunctionReference
    execution: ExecutionMetrics
    trigger: TriggerContext
    exit_code: int = Field(default=0, description="Exit code (0 = success)")
    log_lines: List[str] = Field(default_factory=list)


class FunctionErrorMetadata(BaseModel):
    """Metadata for a FUNCTION_ERROR audit log entry."""

    function_ref: FunctionReference
    execution: ExecutionMetrics
    trigger: TriggerContext
    error: Dict[str, Any] = Field(description="Structured error with type, message, stackTrace")
    exit_code: int = Field(default=1)


class FunctionTimeoutMetadata(BaseModel):
    """Metadata for a FUNCTION_TIMEOUT audit log entry."""

    function_ref: FunctionReference
    execution: ExecutionMetrics
    trigger: TriggerContext
    timeout_seconds: int = Field(description="Configured timeout that was exceeded")


class FunctionColdStartMetadata(BaseModel):
    """Metadata for a FUNCTION_COLD_START audit log entry."""

    function_ref: FunctionReference
    execution: ExecutionMetrics
    trigger: TriggerContext
    cold_start_cause: str = Field(description="Why this cold start occurred")
    init_duration_ms: int = Field(
        description="Time spent in instance initialisation"
    )
    instance_counts: Dict[str, int] = Field(
        description="Active/idle/total instance counts at invocation time"
    )
