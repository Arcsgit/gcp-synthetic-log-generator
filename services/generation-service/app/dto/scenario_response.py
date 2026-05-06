"""DTOs for scenario responses"""

from datetime import datetime
from pydantic import BaseModel, Field

from app.models.scenario.scenario_definition import ScenarioDefinition


class ScenarioPlanningResponse(BaseModel):
    """Response from scenario planning"""

    message: str
    scenario: ScenarioDefinition
    llm_provider: str
    llm_model: str
    tokens_used: int | None = None
    created_at: datetime

    class Config:
        json_schema_extra = {
            "example": {
                "message": "Scenario planned successfully",
                "scenario": {},
                "llm_provider": "openai",
                "llm_model": "gpt-4",
                "tokens_used": 2150,
                "created_at": "2026-02-13T13:15:00Z"
            }
        }


class ScenarioGenerationResponse(BaseModel):
    """Response from scenario execution (log generation)"""

    message: str
    scenario_name: str
    total_logs_generated: int
    logs_by_service: dict[str, int]
    output_file: str
    execution_time_ms: int
    generated_at: datetime

    class Config:
        json_schema_extra = {
            "example": {
                "message": "Multi-service logs generated successfully",
                "scenario_name": "Fintech Payment Pipeline",
                "total_logs_generated": 10000,
                "logs_by_service": {
                    "PUBSUB": 3000,
                    "CLOUD_FUNCTIONS": 3000,
                    "BIGQUERY": 2500,
                    "CLOUD_STORAGE": 1500
                },
                "output_file": "output/scenario_fintech_20260213_131500.json",
                "execution_time_ms": 4500,
                "generated_at": "2026-02-13T13:15:00Z"
            }
        }
