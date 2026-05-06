"""
Operation tracking information for GCP audit logs.

Tracks long-running operations across multiple log entries.
"""

from dataclasses import dataclass
from typing import Optional, Dict, Any


@dataclass
class OperationInfo:
    """
    Information about a long-running operation.

    Based on: google.logging.v2.LogEntryOperation
    """

    id: str
    """Operation identifier (unique within a log)"""

    producer: str
    """Service that produced the operation"""

    first: bool = False
    """True if this is the first log entry in the operation"""

    last: bool = False
    """True if this is the last log entry in the operation"""

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary"""
        return {
            "id": self.id,
            "producer": self.producer,
            "first": self.first,
            "last": self.last,
        }

    @classmethod
    def create_single_entry(cls, operation_id: str, producer: str) -> "OperationInfo":
        """Factory for single-entry operations (first=True, last=True)"""
        return cls(
            id=operation_id,
            producer=producer,
            first=True,
            last=True
        )

    @classmethod
    def create_first(cls, operation_id: str, producer: str) -> "OperationInfo":
        """Factory for first entry in multi-entry operation"""
        return cls(
            id=operation_id,
            producer=producer,
            first=True,
            last=False
        )

    @classmethod
    def create_middle(cls, operation_id: str, producer: str) -> "OperationInfo":
        """Factory for middle entries"""
        return cls(
            id=operation_id,
            producer=producer,
            first=False,
            last=False
        )

    @classmethod
    def create_last(cls, operation_id: str, producer: str) -> "OperationInfo":
        """Factory for last entry"""
        return cls(
            id=operation_id,
            producer=producer,
            first=False,
            last=True
        )
