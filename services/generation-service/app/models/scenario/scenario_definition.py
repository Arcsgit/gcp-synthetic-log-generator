"""Scenario definition models for multi-service log generation"""

from typing import Literal, Optional, Any
from pydantic import BaseModel, Field


class ScenarioStep(BaseModel):
    """Single step in a multi-service workflow"""

    step_id: str = Field(description="Unique identifier for this step")
    service_type: Literal[
        "BIGQUERY",
        "DATAPROC",
        "PUBSUB",
        "CLOUD_FUNCTIONS",
        "CLOUD_STORAGE",
        "NETWORKING"
    ] = Field(description="GCP service type")

    event_type: str = Field(description="Specific event type (e.g., PUBLISH, INVOKE, QUERY_JOB)")
    log_count: int = Field(ge=1, le=10000, description="Number of logs to generate for this step")

    depends_on: list[str] = Field(
        default_factory=list,
        description="List of step_ids this step depends on"
    )

    correlation_keys: dict[str, str] = Field(
        default_factory=dict,
        description="Correlation keys for inter-service linking (e.g., order_id, trace_id)"
    )

    error_rate: float = Field(default=0.05, ge=0.0, le=0.3)
    warning_rate: float = Field(default=0.10, ge=0.0, le=0.5)

    delay_from_previous_ms: int = Field(
        default=0,
        ge=0,
        description="Delay in milliseconds from previous step"
    )

    metadata: dict[str, Any] = Field(
        default_factory=dict,
        description="Additional service-specific metadata"
    )

    class Config:
        json_schema_extra = {
            "example": {
                "step_id": "pubsub_order_publish",
                "service_type": "PUBSUB",
                "event_type": "PUBLISH",
                "log_count": 1000,
                "depends_on": [],
                "correlation_keys": {"order_id": "generated"},
                "error_rate": 0.02,
                "delay_from_previous_ms": 0
            }
        }


# class ScenarioDefinition(BaseModel):
#     """Complete multi-service scenario definition"""
#
#     scenario_id: str = Field(description="Unique scenario identifier")
#     name: str = Field(description="Human-readable scenario name")
#     description: str = Field(description="Detailed scenario description")
#
#     steps: list[ScenarioStep] = Field(description="Ordered list of workflow steps")
#
#     global_settings: dict[str, Any] = Field(
#         default_factory=dict,
#         description="Global settings like project_id, region, etc."
#     )
#
#     time_range_minutes: int = Field(
#         default=60,
#         ge=1,
#         le=1440,
#         description="Total time span for the scenario"
#     )
#
#     timestamp_pattern: Literal["STEADY_STREAM", "BURST_LOAD", "BUSINESS_HOURS", "RANDOM"] = Field(
#         default="STEADY_STREAM"
#     )
#
#     class Config:
#         json_schema_extra = {
#             "example": {
#                 "scenario_id": "ecommerce_checkout_001",
#                 "name": "E-commerce Checkout Pipeline",
#                 "description": "Complete order processing from cart to fulfillment",
#                 "steps": [],
#                 "global_settings": {
#                     "project_id": "ecommerce-prod-12345",
#                     "region": "us-central1"
#                 },
#                 "time_range_minutes": 120,
#                 "timestamp_pattern": "BURST_LOAD"
#             }
#         }

class ScenarioDefinition(BaseModel):
    """
    Complete multi-service scenario definition.

    ✅ V2 ENHANCED: Supports quality control and service versioning
    """

    scenario_id: str = Field(description="Unique scenario identifier")
    name: str = Field(description="Human-readable scenario name")
    description: str = Field(description="Detailed scenario description")

    steps: list[ScenarioStep] = Field(description="Ordered list of workflow steps")

    global_settings: dict[str, Any] = Field(
        default_factory=dict,
        description="Global settings like project_id, region, etc."
    )

    time_range_minutes: int = Field(
        default=60,
        ge=1,
        le=1440,
        description="Total time span for the scenario"
    )

    timestamp_pattern: Literal["STEADY_STREAM", "BURST_LOAD", "BUSINESS_HOURS", "RANDOM"] = Field(
        default="STEADY_STREAM"
    )

    # ✅ NEW: Log quality control
    log_quality: Literal["legacy", "enhanced"] = Field(
        default="enhanced",
        description="Log quality level: enhanced (60+ fields) or legacy (8 fields)"
    )

    # ✅ NEW: Service version overrides
    service_versions: dict[str, str] = Field(
        default_factory=lambda: {
            "BIGQUERY": "v2",
            "DATAPROC": "v2"
        },
        description="Service version overrides (v1 = legacy, v2 = enhanced)"
    )

    class Config:
        json_schema_extra = {
            "example": {
                "scenario_id": "ecommerce_checkout_001",
                "name": "E-commerce Checkout Pipeline",
                "description": "Complete order processing from cart to fulfillment",
                "steps": [],
                "global_settings": {
                    "project_id": "ecommerce-prod-12345",
                    "region": "us-central1"
                },
                "time_range_minutes": 120,
                "timestamp_pattern": "BURST_LOAD",
                "log_quality": "enhanced",
                "service_versions": {
                    "BIGQUERY": "v2",
                    "DATAPROC": "v2"
                }
            }
        }

class CorrelationContext(BaseModel):
    """Context for correlating logs across services"""

    trace_id: str = Field(description="Global trace ID for the entire workflow")
    business_keys: dict[str, Any] = Field(
        default_factory=dict,
        description="Business-level correlation keys"
    )
    service_ids: dict[str, list[str]] = Field(
        default_factory=dict,
        description="Generated IDs per service (job_ids, message_ids, etc.)"
    )
    parent_span_id: Optional[str] = Field(None, description="Parent span ID for distributed tracing")

    def add_service_id(self, service: str, id_value: str) -> None:
        """Add a service-specific ID to the context"""
        if service not in self.service_ids:
            self.service_ids[service] = []
        self.service_ids[service].append(id_value)

    def get_service_ids(self, service: str) -> list[str]:
        """Get all IDs for a specific service"""
        return self.service_ids.get(service, [])
