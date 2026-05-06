"""DTOs for scenario planning"""

from typing import Literal
from pydantic import BaseModel, Field


class ScenarioPlanningRequest(BaseModel):
    """Request for LLM-driven scenario planning"""

    description: str = Field(
        description="Natural language description of the business scenario"
    )

    target_log_count: int = Field(
        default=5000,
        ge=100,
        le=100000,
        description="Total number of logs to generate across all services"
    )

    duration_minutes: int = Field(
        default=60,
        ge=1,
        le=1440,
        description="Time span for the scenario in minutes"
    )

    enabled_services: list[str] = Field(
        default=["BIGQUERY", "DATAPROC", "PUBSUB", "CLOUD_FUNCTIONS", "CLOUD_STORAGE"],
        description="List of enabled GCP services"
    )

    error_rate: float = Field(default=0.05, ge=0.0, le=0.3)
    warning_rate: float = Field(default=0.10, ge=0.0, le=0.5)

    timestamp_pattern: Literal["STEADY_STREAM", "BURST_LOAD", "BUSINESS_HOURS", "RANDOM"] = Field(
        default="STEADY_STREAM"
    )

    llm_provider: Literal["openai", "ollama", "vertex_ai", "aimlapi", "openrouter"] = Field(
        default="openrouter",
        description="LLM provider to use for scenario planning"
    )

    llm_model: str = Field(
        default="openrouter/elephant-alpha",
        description="Specific model to use (e.g., gpt-4, llama3:8b, gemini-1.5-pro)"
    )

    class Config:
        json_schema_extra = {
            "example": {
                "description": "We are a fintech company processing real-time payments across APAC. Users submit payment requests which are validated, authorized, and settled. We need to track the entire flow from request to settlement.",
                "target_log_count": 10000,
                "duration_minutes": 120,
                "enabled_services": ["PUBSUB", "CLOUD_FUNCTIONS", "BIGQUERY", "CLOUD_STORAGE"],
                "error_rate": 0.03,
                "llm_provider": "openai",
                "llm_model": "gpt-4"
            }
        }
