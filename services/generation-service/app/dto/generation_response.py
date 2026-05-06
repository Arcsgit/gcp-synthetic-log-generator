"""Generation response DTO"""

from typing import Optional
from datetime import datetime
from pydantic import BaseModel, Field


class LogStatistics(BaseModel):
    """Statistics about generated logs"""
    info_count: int = Field(description="Number of INFO logs")
    warning_count: int = Field(description="Number of WARNING logs")
    error_count: int = Field(description="Number of ERROR logs")
    info_percentage: float = Field(description="Percentage of INFO logs")
    warning_percentage: float = Field(description="Percentage of WARNING logs")
    error_percentage: float = Field(description="Percentage of ERROR logs")


class GenerationResponse(BaseModel):
    """Response model for log generation"""
    message: str = Field(description="Response message")
    service_type: str = Field(description="GCP service type")
    total_logs_generated: int = Field(description="Total number of logs generated")
    output_file: str = Field(description="Path to output file")
    statistics: LogStatistics = Field(description="Log statistics")
    # generated_at: datetime = Field(description="Timestamp of generation")
    # execution_time_ms: int = Field(description="Execution time in milliseconds")
    generated_at: datetime = Field(
        default_factory=datetime.now,
        description="Timestamp when generation completed"
    )
    execution_time_ms: int = Field(
        default=0,
        description="Total execution time in milliseconds (updated by API layer)"
    )

    # ── Optional enrichment fields ────────────────────────────────────────────
    seed_used: Optional[int] = Field(
        default=None,
        description="Random seed used (if any) for reproducibility"
    )
    error_count: int = Field(
        default=0,
        description="Number of error-severity logs generated"
    )
    warning_count: int = Field(
        default=0,
        description="Number of warning-severity logs generated"
    )
    class Config:
        json_schema_extra = {
            "example": {
                "message": "Successfully generated BigQuery audit logs",
                "service_type": "BIGQUERY",
                "total_logs_generated": 300,
                "output_file": "output/bigquery_audit_logs_20251227_121500.json",
                "statistics": {
                    "info_count": 255,
                    "warning_count": 30,
                    "error_count": 15,
                    "info_percentage": 85.0,
                    "warning_percentage": 10.0,
                    "error_percentage": 5.0
                },
                "generated_at": "2025-12-27T12:15:00.123456Z",
                "execution_time_ms": 1250
            }
        }
