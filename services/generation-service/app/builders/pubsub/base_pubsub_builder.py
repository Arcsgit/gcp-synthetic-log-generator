"""
Base builder for Pub/Sub audit logs.
"""

import uuid
from abc import ABC, abstractmethod
from datetime import datetime, timezone, timedelta
from typing import Dict, Any, Optional

from app.data.generators.identity_generator import IdentityGenerator
from app.data.generators.network_generator import NetworkGenerator
from app.data.generators.pubsub_data_generator import PubSubDataGenerator


class BasePubSubBuilder(ABC):
    """
    Abstract base for all Pub/Sub event builders.

    Provides shared helpers: timestamp formatting, resource names,
    standard protoPayload skeleton, principal and network generation.
    """

    SERVICE_NAME = "pubsub.googleapis.com"
    LOG_NAME_ADMIN = "cloudaudit.googleapis.com%2Factivity"
    LOG_NAME_DATA = "cloudaudit.googleapis.com%2Fdata_access"
    PROTO_TYPE = "type.googleapis.com/google.cloud.audit.AuditLog"

    def __init__(
        self,
        project_id: str,
        identity_gen: IdentityGenerator,
        network_gen: NetworkGenerator,
        pubsub_gen: PubSubDataGenerator
    ):
        self.project_id = project_id
        self.identity_gen = identity_gen
        self.network_gen = network_gen
        self.pubsub_gen = pubsub_gen

    @abstractmethod
    def build(
        self,
        timestamp: datetime,
        **kwargs: Any
    ) -> Dict[str, Any]:
        """Build a full structured log entry dict."""
        raise NotImplementedError

    # ── Helpers ───────────────────────────────────────────────────────────────

    def _fmt(self, dt: datetime) -> str:
        """Format datetime → RFC3339 with Z suffix."""
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return dt.replace(tzinfo=None).isoformat() + "Z"

    def _insert_id(self) -> str:
        return uuid.uuid4().hex

    def _receive_ts(self, ts: datetime, jitter_ms: int = 120) -> datetime:
        return ts + timedelta(milliseconds=jitter_ms)

    def _principal(self) -> str:
        return self.identity_gen.generate_user_email()

    def _caller_ip(self) -> str:
        return self.network_gen.generate_ip_address(internal=False)  # ✅ now exists

    def _user_agent(self) -> str:
        return self.network_gen.generate_user_agent(source="pubsub")  # ✅ already existed

    def _topic_resource(self, topic_id: str) -> str:
        return f"projects/{self.project_id}/topics/{topic_id}"

    def _subscription_resource(self, subscription_id: str) -> str:
        return f"projects/{self.project_id}/subscriptions/{subscription_id}"

    def _build_authentication_info(self, email: str) -> Dict[str, Any]:
        return {
            "principalEmail": email,
            "principalSubject": f"user:{email}",
            "serviceAccountKeyName": "",
            "thirdPartyPrincipal": {}
        }

    def _build_request_metadata(
        self,
        caller_ip: str,
        user_agent: str,
        timestamp: datetime
    ) -> Dict[str, Any]:
        return {
            "callerIp": caller_ip,
            "callerSuppliedUserAgent": user_agent,
            "callerNetwork": f"//compute.googleapis.com/projects/{self.project_id}/global/networks/default",
            "requestAttributes": {
                "time": self._fmt(timestamp),
                "auth": {}
            },
            "destinationAttributes": {}
        }

    def _build_authorization_info(
        self,
        resource: str,
        permission: str,
        granted: bool = True
    ) -> list:
        return [
            {
                "resource": resource,
                "permission": permission,
                "granted": granted,
                "resourceAttributes": {
                    "service": "pubsub.googleapis.com",
                    "name": resource,
                    "type": "pubsub.googleapis.com/Topic"
                }
            }
        ]

    def _build_proto_payload_skeleton(
        self,
        method_name: str,
        resource_name: str,
        permission: str,
        principal_email: str,
        caller_ip: str,
        user_agent: str,
        timestamp: datetime,
        status: Dict[str, Any],
        request: Dict[str, Any],
        response: Dict[str, Any],
        metadata: Dict[str, Any],
        log_type: str = "DATA_READ"
    ) -> Dict[str, Any]:
        """
        Assemble a full Google AuditLog protoPayload dict with every
        standard field populated — mirrors real GCP Cloud Audit Logs.
        """
        return {
            "@type": self.PROTO_TYPE,
            "status": status,
            "authenticationInfo": self._build_authentication_info(principal_email),
            "requestMetadata": self._build_request_metadata(
                caller_ip, user_agent, timestamp
            ),
            "serviceName": self.SERVICE_NAME,
            "methodName": method_name,
            "authorizationInfo": self._build_authorization_info(
                resource=resource_name,
                permission=permission,
                granted=(status.get("code", 0) == 0)
            ),
            "resourceName": resource_name,
            "request": {
                "@type": f"type.googleapis.com/google.pubsub.v1.{method_name.split('.')[-1]}Request",
                **request
            },
            "response": {
                "@type": f"type.googleapis.com/google.pubsub.v1.{method_name.split('.')[-1]}Response",
                **response
            },
            "metadata": metadata,
            "logEntryOperation": {
                "id": uuid.uuid4().hex,
                "producer": self.SERVICE_NAME,
                "first": True,
                "last": True
            }
        }

    def _ok_status(self) -> Dict[str, Any]:
        return {"code": 0, "message": ""}

    def _error_status(self, error_type: Optional[str] = None) -> Dict[str, Any]:
        return self.pubsub_gen.generate_error(error_type)

    def _build_log_entry(
        self,
        log_name_suffix: str,
        resource_type: str,
        resource_labels: Dict[str, str],
        timestamp: datetime,
        severity: str,
        insert_id: str,
        proto_payload: Dict[str, Any],
        labels: Optional[Dict[str, str]] = None
    ) -> Dict[str, Any]:
        """Assemble the outer LogEntry envelope."""
        receive_ts = self._receive_ts(timestamp)
        return {
            "insertId": insert_id,
            "logName": f"projects/{self.project_id}/logs/{log_name_suffix}",
            "severity": severity,
            "timestamp": self._fmt(timestamp),
            "receiveTimestamp": self._fmt(receive_ts),
            "resource": {
                "type": resource_type,
                "labels": resource_labels
            },
            "labels": labels or {},
            "protoPayload": proto_payload
        }

