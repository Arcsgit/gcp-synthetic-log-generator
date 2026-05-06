"""
DataProc job status model.
"""

from dataclasses import dataclass
from typing import Optional, Dict, Any
from enum import Enum


class JobState(str, Enum):
    """Job states"""
    PENDING = "PENDING"
    SETUP_DONE = "SETUP_DONE"
    RUNNING = "RUNNING"
    CANCEL_PENDING = "CANCEL_PENDING"
    CANCEL_STARTED = "CANCEL_STARTED"
    CANCELLED = "CANCELLED"
    DONE = "DONE"
    ERROR = "ERROR"
    ATTEMPT_FAILURE = "ATTEMPT_FAILURE"


@dataclass
class JobStatus:
    """
    Status of a DataProc job.

    Based on: https://cloud.google.com/dataproc/docs/reference/rest/v1/JobStatus
    """

    state: str
    """Job state"""

    state_start_time: Optional[str] = None
    """Time when state started"""

    details: Optional[str] = None
    """Output-only details about job state"""

    error_message: Optional[str] = None
    """Error message if job failed"""

    error_code: Optional[int] = None
    """Error code if job failed"""

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary"""
        result = {
            "state": self.state
        }

        if self.state_start_time:
            result["stateStartTime"] = self.state_start_time

        if self.details:
            result["details"] = self.details

        if self.error_message:
            result["errorMessage"] = self.error_message

        if self.error_code:
            result["errorCode"] = self.error_code

        return result
