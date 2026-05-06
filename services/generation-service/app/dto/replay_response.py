"""Replay response DTO"""

from datetime import datetime
from pydantic import BaseModel, Field


class ReplayResponse(BaseModel):
    """Response model for log replay"""

    message: str = Field(description="Response message")
    input_file: str = Field(description="Input file path")
    output_file: str = Field(description="Output file path")
    speed_multiplier: float = Field(description="Speed multiplier used")
    total_logs_replayed: int = Field(description="Total number of logs replayed")
    original_time_span_minutes: float = Field(description="Original time span in minutes")
    replayed_time_span_minutes: float = Field(description="Replayed time span in minutes")
    replayed_at: datetime = Field(description="Timestamp when replay was performed")
    execution_time_ms: int = Field(description="Execution time in milliseconds")

    class Config:
        json_schema_extra = {
            "example": {
                "message": "Successfully replayed logs",
                "input_file": "output/bigquery_audit_logs_20251227_130000.json",
                "output_file": "output/replayed_logs.json",
                "speed_multiplier": 10.0,
                "total_logs_replayed": 300,
                "original_time_span_minutes": 60.0,
                "replayed_time_span_minutes": 6.0,
                "replayed_at": "2025-12-27T13:15:00.123456Z",
                "execution_time_ms": 850
            }
        }
