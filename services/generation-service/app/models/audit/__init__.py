"""
Core audit log models shared across all GCP services.

These models represent the standard audit log structure as defined by:
https://cloud.google.com/logging/docs/reference/audit/auditlog/rest/Shared.Types/AuditLog
"""

from .authentication_info import AuthenticationInfo
from .authorization_info import AuthorizationInfo, ResourceAttributes
from .request_metadata import RequestMetadata, RequestAttributes, DestinationAttributes
from .operation_info import OperationInfo
from .status_info import StatusInfo

__all__ = [
    "AuthenticationInfo",
    "AuthorizationInfo",
    "ResourceAttributes",
    "RequestMetadata",
    "RequestAttributes",
    "DestinationAttributes",
    "OperationInfo",
    "StatusInfo",
]
