"""
Authorization information for GCP audit logs.

Represents permission checks performed during API requests.
"""

from dataclasses import dataclass, field
from typing import Optional, Dict, Any, List


@dataclass
class ResourceAttributes:
    """Attributes of the resource being accessed"""

    service: str
    """Service name (e.g., 'bigquery', 'storage')"""

    name: str
    """Full resource name"""

    type: str
    """Resource type (e.g., 'bigquery.dataset')"""

    labels: Optional[Dict[str, str]] = None
    """Resource labels"""

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary"""
        result = {
            "service": self.service,
            "name": self.name,
            "type": self.type,
        }

        if self.labels:
            result["labels"] = self.labels

        return result


@dataclass
class AuthorizationInfo:
    """
    Authorization information for a single permission check.

    Represents one permission check in the authorization decision.
    Based on: google.cloud.audit.AuthorizationInfo
    """

    resource: str
    """Full resource name being accessed"""

    permission: str
    """IAM permission being checked (e.g., 'bigquery.jobs.create')"""

    granted: bool
    """Whether the permission was granted"""

    resource_attributes: Optional[ResourceAttributes] = None
    """Detailed resource attributes"""

    permission_type: Optional[str] = None
    """Type of permission (e.g., 'DATA_READ', 'ADMIN_WRITE')"""

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary"""
        result = {
            "resource": self.resource,
            "permission": self.permission,
            "granted": self.granted,
        }

        if self.resource_attributes:
            result["resourceAttributes"] = self.resource_attributes.to_dict()

        if self.permission_type:
            result["permissionType"] = self.permission_type

        return result

    @classmethod
    def create_granted(
            cls,
            resource: str,
            permission: str,
            service: str,
            resource_type: str
    ) -> "AuthorizationInfo":
        """Factory method for granted permission"""
        return cls(
            resource=resource,
            permission=permission,
            granted=True,
            resource_attributes=ResourceAttributes(
                service=service,
                name=resource,
                type=resource_type
            )
        )

    @classmethod
    def create_denied(
            cls,
            resource: str,
            permission: str,
            service: str,
            resource_type: str
    ) -> "AuthorizationInfo":
        """Factory method for denied permission"""
        return cls(
            resource=resource,
            permission=permission,
            granted=False,
            resource_attributes=ResourceAttributes(
                service=service,
                name=resource,
                type=resource_type
            )
        )
