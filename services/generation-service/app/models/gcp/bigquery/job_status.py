"""BigQuery job status models"""

from dataclasses import dataclass, field
from typing import Optional, List, Dict, Any
from enum import Enum


class JobState(Enum):
    """Job state enumeration"""
    PENDING = "PENDING"
    RUNNING = "RUNNING"
    DONE = "DONE"


@dataclass
class ErrorResult:
    """
    Error information for a failed BigQuery job.

    Based on: https://cloud.google.com/bigquery/docs/reference/rest/v2/ErrorProto
    """

    reason: str
    """Error reason code"""

    location: Optional[str] = None
    """Location in query where error occurred"""

    debug_info: Optional[str] = None
    """Debug information"""

    message: Optional[str] = None
    """Human-readable error message"""

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary"""
        result = {"reason": self.reason}

        if self.location:
            result["location"] = self.location
        if self.debug_info:
            result["debugInfo"] = self.debug_info
        if self.message:
            result["message"] = self.message

        return result

    @classmethod
    def create_common_error(cls, error_type: str) -> "ErrorResult":
        """Factory for common BigQuery errors"""
        errors = {
            "notFound": cls(
                reason="notFound",
                message="Not found: Dataset/Table was not found"
            ),
            "accessDenied": cls(
                reason="accessDenied",
                message="Access Denied: User does not have permission"
            ),
            "invalid": cls(
                reason="invalid",
                message="Invalid query syntax"
            ),
            "rateLimitExceeded": cls(
                reason="rateLimitExceeded",
                message="Exceeded rate limits. Try again in a few seconds"
            ),
            "quotaExceeded": cls(
                reason="quotaExceeded",
                message="Quota exceeded for query"
            ),
            "internalError": cls(
                reason="internalError",
                message="Internal error encountered"
            ),
            "timeout": cls(
                reason="timeout",
                message="Query execution exceeded timeout"
            ),
        }
        return errors.get(error_type, cls(reason="backendError", message="Unknown error"))


@dataclass
class JobStatus:
    """
    Status of a BigQuery job.

    Based on: https://cloud.google.com/bigquery/docs/reference/rest/v2/JobStatus
    """

    state: str
    """Job state (PENDING, RUNNING, DONE)"""

    error_result: Optional[ErrorResult] = None
    """Primary error if job failed"""

    errors: Optional[List[ErrorResult]] = field(default_factory=list)
    """All errors encountered during job execution"""

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary"""
        result = {"state": self.state}

        if self.error_result:
            result["errorResult"] = self.error_result.to_dict()

        if self.errors:
            result["errors"] = [e.to_dict() for e in self.errors]

        return result

    @classmethod
    def create_success(cls) -> "JobStatus":
        """Factory for successful job status"""
        return cls(state="DONE", error_result=None)

    @classmethod
    def create_failed(cls, error_type: str) -> "JobStatus":
        """Factory for failed job status"""
        error = ErrorResult.create_common_error(error_type)
        return cls(
            state="DONE",
            error_result=error,
            errors=[error]
        )

    @classmethod
    def create_running(cls) -> "JobStatus":
        """Factory for running job status"""
        return cls(state="RUNNING")

    @classmethod
    def create_pending(cls) -> "JobStatus":
        """Factory for pending job status"""
        return cls(state="PENDING")

    @property
    def is_done(self) -> bool:
        """Check if job is complete"""
        return self.state == "DONE"

    @property
    def is_success(self) -> bool:
        """Check if job completed successfully"""
        return self.state == "DONE" and self.error_result is None

    @property
    def is_failed(self) -> bool:
        """Check if job failed"""
        return self.state == "DONE" and self.error_result is not None
