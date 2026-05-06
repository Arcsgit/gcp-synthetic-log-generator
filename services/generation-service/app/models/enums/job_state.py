from enum import Enum


class JobState(str, Enum):
    """
    Job execution states for BigQuery and Dataproc.
    Reference: https://cloud.google.com/bigquery/docs/reference/rest/v2/Job#JobStatus
    """
    PENDING = "PENDING"
    RUNNING = "RUNNING"
    DONE = "DONE"
    FAILED = "FAILED"
    CANCELLED = "CANCELLED"

    # Additional states for Dataproc
    SETUP_DONE = "SETUP_DONE"
    ATTEMPT_FAILURE = "ATTEMPT_FAILURE"
    CANCEL_PENDING = "CANCEL_PENDING"
    CANCEL_STARTED = "CANCEL_STARTED"

    def is_terminal(self) -> bool:
        """Check if this is a terminal state"""
        return self in [JobState.DONE, JobState.FAILED, JobState.CANCELLED]

    def is_active(self) -> bool:
        """Check if this is an active state"""
        return self in [JobState.PENDING, JobState.RUNNING, JobState.SETUP_DONE]
