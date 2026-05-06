"""Replay request DTO"""

from typing import Optional
from pydantic import BaseModel, Field


class ReplayRequest(BaseModel):
    """Request model for log replay"""

    input_file: str = Field(
        description="Path to input log file (relative to output directory)"
    )

    output_file: str = Field(
        description="Path to output log file (relative to output directory)"
    )

    speed_multiplier: float = Field(
        default=1.0,
        ge=0.1,
        le=1000.0,
        description="Speed factor for timestamp compression (0.1-1000.0)"
    )

    class Config:
        json_schema_extra = {
            "example": {
                "input_file": "bigquery_audit_logs_20251227_130000.json",
                "output_file": "replayed_logs.json",
                "speed_multiplier": 10.0
            }
        }
