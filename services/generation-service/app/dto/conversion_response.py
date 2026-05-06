"""Conversion response DTO"""

from typing import Optional
from pydantic import BaseModel, Field


class ConversionResult(BaseModel):
    """Result model for file conversion"""

    success: bool = Field(description="Whether conversion was successful")
    output_path: Optional[str] = Field(None, description="Path to converted file")
    record_count: Optional[int] = Field(None, description="Number of records converted")
    duration_ms: Optional[int] = Field(None, description="Conversion duration in milliseconds")
    format: Optional[str] = Field(None, description="Output format (CSV, Parquet)")
    error_message: Optional[str] = Field(None, description="Error message if conversion failed")

    class Config:
        json_schema_extra = {
            "example": {
                "success": True,
                "output_path": "/app/converted/12345-abcde.csv",
                "record_count": 300,
                "duration_ms": 1250,
                "format": "CSV",
                "error_message": None
            }
        }
