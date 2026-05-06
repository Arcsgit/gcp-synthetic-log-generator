"""
Base log builder with common functionality.

All log builders inherit from this.
"""

from abc import ABC, abstractmethod
from typing import Dict, Any, Optional
from datetime import datetime
import uuid


class BaseLogBuilder(ABC):
    """
    Abstract base class for all log builders.

    Provides common utilities for building log entries.
    """

    def __init__(self, project_id: str, seed: Optional[int] = None):
        """
        Initialize base builder.

        Args:
            project_id: GCP project ID
            seed: Random seed for reproducibility
        """
        self.project_id = project_id
        self.seed = seed

    @abstractmethod
    def build(self, **kwargs) -> Dict[str, Any]:
        """
        Build the log entry.

        Returns:
            Complete log entry dictionary
        """
        pass

    def generate_insert_id(self) -> str:
        """Generate unique insert ID for log entry"""
        return str(uuid.uuid4())

    def generate_operation_id(self) -> str:
        """Generate unique operation ID"""
        return str(uuid.uuid4())

    def to_timestamp_string(self, dt: datetime) -> str:
        """
        Convert datetime to RFC3339 timestamp string.

        Args:
            dt: Datetime object

        Returns:
            RFC3339 formatted string (e.g., "2026-02-15T14:30:00.123456Z")
        """
        return dt.strftime("%Y-%m-%dT%H:%M:%S.%fZ")

    def to_milliseconds(self, dt: datetime) -> int:
        """
        Convert datetime to milliseconds since epoch.

        Args:
            dt: Datetime object

        Returns:
            Milliseconds since Unix epoch
        """
        return int(dt.timestamp() * 1000)

    def build_authentication_info(
            self,
            principal_email: str,
            service_account_key_name: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Build authenticationInfo section.

        Args:
            principal_email: Email of authenticated principal
            service_account_key_name: Optional service account key resource name

        Returns:
            authenticationInfo dictionary
        """
        auth_info = {
            "principalEmail": principal_email,
            "principalSubject": f"user:{principal_email}"
        }

        if service_account_key_name:
            auth_info["serviceAccountKeyName"] = service_account_key_name

        return auth_info

    def build_authorization_info(
            self,
            resource: str,
            permission: str,
            granted: bool = True,
            resource_type: str = "bigquery.googleapis.com/Table"
    ) -> Dict[str, Any]:
        """
        Build single authorizationInfo entry.

        Args:
            resource: Full resource name
            permission: Permission being checked
            granted: Whether permission was granted
            resource_type: Type of resource

        Returns:
            authorizationInfo entry
        """
        return {
            "resource": resource,
            "permission": permission,
            "granted": granted,
            "resourceAttributes": {
                "service": "bigquery",
                "name": resource,
                "type": resource_type
            }
        }

    def build_request_metadata(
            self,
            caller_ip: str,
            user_agent: str,
            timestamp: datetime,
            caller_network: str = ""
    ) -> Dict[str, Any]:
        """
        Build requestMetadata section.

        Args:
            caller_ip: IP address of caller
            user_agent: User agent string
            timestamp: Request timestamp
            caller_network: Optional caller network

        Returns:
            requestMetadata dictionary
        """
        metadata = {
            "callerIp": caller_ip,
            "callerSuppliedUserAgent": user_agent,
            "requestAttributes": {
                "time": self.to_timestamp_string(timestamp),
                "auth": {}
            },
            "destinationAttributes": {}
        }

        if caller_network:
            metadata["callerNetwork"] = caller_network

        return metadata

    def build_operation(
            self,
            operation_id: str,
            producer: str = "bigquery.googleapis.com",
            first: bool = True,
            last: bool = True
    ) -> Dict[str, Any]:
        """
        Build operation section for long-running operations.

        Args:
            operation_id: Unique operation identifier
            producer: Service producing the operation
            first: Whether this is the first log entry
            last: Whether this is the last log entry

        Returns:
            operation dictionary
        """
        return {
            "id": operation_id,
            "producer": producer,
            "first": first,
            "last": last
        }
