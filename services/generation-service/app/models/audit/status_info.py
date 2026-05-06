"""
Status and error information for GCP audit logs.
"""

from dataclasses import dataclass, field
from typing import Optional, Dict, Any, List


@dataclass
class StatusInfo:
    """
    Status of the API request.

    Based on: google.rpc.Status
    """

    code: int = 0
    """Status code (0 = OK, non-zero = error)"""

    message: Optional[str] = None
    """Human-readable error message"""

    details: Optional[List[Dict[str, Any]]] = field(default_factory=list)
    """Additional error details"""

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary"""
        result = {"code": self.code}

        if self.message:
            result["message"] = self.message

        if self.details:
            result["details"] = self.details

        return result

    @classmethod
    def create_success(cls) -> "StatusInfo":
        """Factory for successful status"""
        return cls(code=0)

    @classmethod
    def create_error(cls, code: int, message: str) -> "StatusInfo":
        """Factory for error status"""
        return cls(code=code, message=message)

    @property
    def is_success(self) -> bool:
        """Check if status indicates success"""
        return self.code == 0

    @property
    def is_error(self) -> bool:
        """Check if status indicates error"""
        return self.code != 0
