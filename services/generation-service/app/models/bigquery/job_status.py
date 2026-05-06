from typing import Optional
from pydantic import BaseModel, Field
from enum import Enum


class JobState(str, Enum):
    """Job execution states"""
    PENDING = "PENDING"
    RUNNING = "RUNNING"
    DONE = "DONE"
    FAILED = "FAILED"


class ErrorInfo(BaseModel):
    """Error information for failed operations"""
    reason: str
    location: Optional[str] = None
    message: str

    class Config:
        populate_by_name = True


class JobStatus(BaseModel):
    """
    Job execution status.
    Reference: https://cloud.google.com/bigquery/docs/reference/rest/v2/Job#JobStatus
    """
    state: JobState
    error: Optional[ErrorInfo] = None
    error_result: Optional[ErrorInfo] = Field(None, alias="errorResult")

    class Config:
        populate_by_name = True
