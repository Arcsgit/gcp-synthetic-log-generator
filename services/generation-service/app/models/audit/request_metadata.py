"""
Request metadata for GCP audit logs.

Contains information about the request context including:
- Caller IP address
- User agent
- Request attributes
"""

from dataclasses import dataclass, field
from typing import Optional, Dict, Any
from datetime import datetime


@dataclass
class RequestAttributes:
    """Attributes of the HTTP request"""

    time: str
    """Request timestamp in RFC3339 format"""

    reason: Optional[str] = None
    """Reason for the request"""

    auth: Optional[Dict[str, Any]] = None
    """Authentication attributes"""

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary"""
        result = {"time": self.time}

        if self.reason:
            result["reason"] = self.reason

        if self.auth:
            result["auth"] = self.auth

        return result


@dataclass
class DestinationAttributes:
    """Attributes of the request destination"""

    ip: Optional[str] = None
    """Destination IP address"""

    port: Optional[int] = None
    """Destination port"""

    principal: Optional[str] = None
    """Destination principal"""

    region_code: Optional[str] = None
    """Destination region"""

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary"""
        result = {}

        if self.ip:
            result["ip"] = self.ip
        if self.port:
            result["port"] = self.port
        if self.principal:
            result["principal"] = self.principal
        if self.region_code:
            result["regionCode"] = self.region_code

        return result


@dataclass
class RequestMetadata:
    """
    Metadata about the request context.

    Based on: google.cloud.audit.RequestMetadata
    """

    caller_ip: str
    """IP address of the caller"""

    caller_supplied_user_agent: str
    """User agent string from the caller"""

    request_attributes: RequestAttributes
    """HTTP request attributes"""

    destination_attributes: Optional[DestinationAttributes] = None
    """Destination attributes"""

    caller_network: Optional[str] = None
    """Network from which the request originated"""

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary"""
        result = {
            "callerIp": self.caller_ip,
            "callerSuppliedUserAgent": self.caller_supplied_user_agent,
            "requestAttributes": self.request_attributes.to_dict(),
        }

        if self.destination_attributes:
            result["destinationAttributes"] = self.destination_attributes.to_dict()

        if self.caller_network:
            result["callerNetwork"] = self.caller_network

        return result

    @classmethod
    def create_default(
            cls,
            caller_ip: str,
            user_agent: str,
            timestamp: datetime
    ) -> "RequestMetadata":
        """Factory method with sensible defaults"""
        return cls(
            caller_ip=caller_ip,
            caller_supplied_user_agent=user_agent,
            request_attributes=RequestAttributes(
                time=timestamp.isoformat() + "Z",
                auth={}
            )
        )
