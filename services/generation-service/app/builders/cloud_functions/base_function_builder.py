"""
Base builder for Cloud Functions audit logs.
"""

import uuid
from abc import ABC, abstractmethod
from datetime import datetime, timezone, timedelta
from typing import Any, Dict, Optional

from app.data.generators.identity_generator import IdentityGenerator
from app.data.generators.network_generator import NetworkGenerator
from app.data.generators.cloud_functions_data_generator import CloudFunctionsDataGenerator
from app.core.config import settings


class BaseFunctionBuilder(ABC):
    """
    Abstract base for all Cloud Functions event builders.

    Provides shared helpers: AuditLog envelope, protoPayload skeleton,
    resource labels, principal generation, and timestamp formatting.
    """

    SERVICE_NAME = "cloudfunctions.googleapis.com"
    LOG_NAME_DATA = "cloudaudit.googleapis.com%2Fdata_access"
    LOG_NAME_ADMIN = "cloudaudit.googleapis.com%2Factivity"
    LOG_NAME_SYSTEM = "cloudfunctions.googleapis.com%2Fcloud-functions"
    PROTO_TYPE = "type.googleapis.com/google.cloud.audit.AuditLog"

    def __init__(
        self,
        project_id: str,
        region: str,
        identity_gen: IdentityGenerator,
        network_gen: NetworkGenerator,
        functions_gen: CloudFunctionsDataGenerator
    ):
        self.project_id = project_id
        self.region = region
        self.identity_gen = identity_gen
        self.network_gen = network_gen
        self.functions_gen = functions_gen

    @abstractmethod
    def build(
        self,
        timestamp: datetime,
        function_name: str,
        **kwargs: Any
    ) -> Dict[str, Any]:
        raise NotImplementedError

    # ── Timestamp ─────────────────────────────────────────────────────────────

    def _fmt(self, dt: datetime) -> str:
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return dt.replace(tzinfo=None).isoformat() + "Z"

    def _receive_ts(self, ts: datetime) -> datetime:
        return ts + timedelta(milliseconds=random_jitter())

    # ── Identity ──────────────────────────────────────────────────────────────

    def _principal(self) -> str:
        return self.identity_gen.generate_user_email()

    def _service_account(self, function_name: str) -> str:
        return f"{function_name}@{self.project_id}.iam.gserviceaccount.com"

    def _caller_ip(self) -> str:
        return self.network_gen.generate_ip_address(internal=False)

    def _user_agent(self) -> str:
        return self.network_gen.generate_user_agent(source="functions")

    # ── IDs ───────────────────────────────────────────────────────────────────

    def _insert_id(self) -> str:
        return uuid.uuid4().hex

    def _trace_id(self) -> str:
        return uuid.uuid4().hex

    def _span_id(self) -> str:
        return uuid.uuid4().hex[:16]

    # ── Resource names ────────────────────────────────────────────────────────

    def _function_resource(self, function_name: str) -> str:
        return (
            f"projects/{self.project_id}/locations/{self.region}"
            f"/functions/{function_name}"
        )

    # ── Shared auth / request blocks ─────────────────────────────────────────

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
            "callerNetwork": self.network_gen.generate_caller_network(),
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
                    "service": self.SERVICE_NAME,
                    "name": resource,
                    "type": "cloudfunctions.googleapis.com/CloudFunction"
                }
            }
        ]

    def _build_proto_payload(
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
        metadata: Dict[str, Any]
    ) -> Dict[str, Any]:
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
                "@type": f"type.googleapis.com/google.cloud.functions.v2.{method_name.split('.')[-1]}Request",
                **request
            },
            "response": response,
            "metadata": metadata,
            "logEntryOperation": {
                "id": uuid.uuid4().hex,
                "producer": self.SERVICE_NAME,
                "first": True,
                "last": True
            }
        }

    def _build_log_entry(
        self,
        log_name_suffix: str,
        resource_type: str,
        resource_labels: Dict[str, str],
        timestamp: datetime,
        severity: str,
        insert_id: str,
        proto_payload: Dict[str, Any],
        trace_id: Optional[str] = None,
        span_id: Optional[str] = None,
        labels: Optional[Dict[str, str]] = None
    ) -> Dict[str, Any]:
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
            "trace": trace_id,
            "spanId": span_id,
            "protoPayload": proto_payload
        }

    def _ok_status(self) -> Dict[str, Any]:
        return {"code": 0, "message": ""}

    def _error_status(self, code: int, message: str) -> Dict[str, Any]:
        return {"code": code, "message": message}


def random_jitter(min_ms: int = 50, max_ms: int = 300) -> int:
    """Return random jitter in milliseconds for receive_timestamp."""
    import random
    return random.randint(min_ms, max_ms)
