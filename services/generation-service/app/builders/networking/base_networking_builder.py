"""
Base builder for GCP Networking audit logs.
"""

import uuid
from abc import ABC, abstractmethod
from datetime import datetime, timezone, timedelta
from typing import Any, Dict, Optional
import random

from app.data.generators.networking_data_generator import NetworkingDataGenerator
from app.data.generators.identity_generator import IdentityGenerator
from app.data.generators.network_generator import NetworkGenerator


class BaseNetworkingBuilder(ABC):
    """
    Abstract base for all GCP Networking event builders.

    Note: Networking logs use a different log structure than
    other GCP services — VPC Flow Logs and Firewall logs use
    the `jsonPayload` field, not `protoPayload`, since they are
    NOT audit logs but rather platform logs. Load balancer and VPN
    tunnel events DO use structured protoPayload.
    """

    SERVICE_NAME = "compute.googleapis.com"
    LOG_NAME_VPC_FLOW = "compute.googleapis.com%2Fvpc_flows"
    LOG_NAME_FIREWALL = "compute.googleapis.com%2Ffirewall"
    LOG_NAME_LB = "requests"                                 # under loadbalancing.googleapis.com
    LOG_NAME_VPN = "cloudaudit.googleapis.com%2Factivity"
    PROTO_TYPE = "type.googleapis.com/google.cloud.audit.AuditLog"

    def __init__(
        self,
        project_id: str,
        region: str,
        identity_gen: IdentityGenerator,
        network_gen: NetworkGenerator,
        networking_gen: NetworkingDataGenerator
    ):
        self.project_id = project_id
        self.region = region
        self.identity_gen = identity_gen
        self.network_gen = network_gen
        self.networking_gen = networking_gen

    @abstractmethod
    def build(
        self,
        timestamp: datetime,
        **kwargs: Any
    ) -> Dict[str, Any]:
        raise NotImplementedError

    # ── Timestamp ─────────────────────────────────────────────────────────────

    def _fmt(self, dt: datetime) -> str:
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return dt.replace(tzinfo=None).isoformat() + "Z"

    def _receive_ts(self, ts: datetime) -> datetime:
        return ts + timedelta(milliseconds=random.randint(10, 150))

    # ── IDs ───────────────────────────────────────────────────────────────────

    def _insert_id(self) -> str:
        return uuid.uuid4().hex

    def _trace_id(self) -> str:
        return uuid.uuid4().hex

    def _span_id(self) -> str:
        return uuid.uuid4().hex[:16]

    # ── Resource refs ─────────────────────────────────────────────────────────

    def _vpc_ref(self, vpc_name: str, subnet_name: str) -> Dict[str, str]:
        return {
            "project_id":      self.project_id,
            "vpc_name":        vpc_name,
            "subnet_name":     subnet_name,
            "region":          self.region,
            "subnetwork_uri":  (
                f"projects/{self.project_id}/regions/{self.region}"
                f"/subnetworks/{subnet_name}"
            ),
            "network_uri": (
                f"projects/{self.project_id}/global/networks/{vpc_name}"
            )
        }

    def _instance_ref(
        self,
        instance_name: str,
        zone: str,
        internal_ip: str,
        machine_type: Optional[str] = None
    ) -> Dict[str, Any]:
        return {
            "project_id":    self.project_id,
            "zone":          zone,
            "instance_name": instance_name,
            "instance_id":   str(random.randint(10**15, 10**16 - 1)),
            "machine_type":  machine_type or self.networking_gen.generate_instance_type(),
            "internal_ip":   internal_ip,
            "external_ip":   (
                self.networking_gen.generate_external_ip()
                if random.random() < 0.4
                else None
            )
        }

    # ── Log entry assemblers ──────────────────────────────────────────────────

    def _build_json_payload_log_entry(
        self,
        log_name_suffix: str,
        resource_type: str,
        resource_labels: Dict[str, str],
        timestamp: datetime,
        severity: str,
        insert_id: str,
        json_payload: Dict[str, Any],
        labels: Optional[Dict[str, str]] = None,
        trace_id: Optional[str] = None,
        span_id: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Build a LogEntry with jsonPayload (VPC Flow, Firewall).
        These are platform logs, not audit logs.
        """
        receive_ts = self._receive_ts(timestamp)
        return {
            "insertId":         insert_id,
            "logName":          f"projects/{self.project_id}/logs/{log_name_suffix}",
            "severity":         severity,
            "timestamp":        self._fmt(timestamp),
            "receiveTimestamp": self._fmt(receive_ts),
            "resource": {
                "type":   resource_type,
                "labels": resource_labels
            },
            "labels":   labels or {},
            "trace":    trace_id,
            "spanId":   span_id,
            "jsonPayload": json_payload
        }

    def _build_proto_payload_log_entry(
        self,
        log_name_suffix: str,
        resource_type: str,
        resource_labels: Dict[str, str],
        timestamp: datetime,
        severity: str,
        insert_id: str,
        proto_payload: Dict[str, Any],
        labels: Optional[Dict[str, str]] = None,
        trace_id: Optional[str] = None,
        span_id: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Build a LogEntry with protoPayload (Load Balancer, VPN).
        """
        receive_ts = self._receive_ts(timestamp)
        return {
            "insertId":         insert_id,
            "logName":          f"projects/{self.project_id}/logs/{log_name_suffix}",
            "severity":         severity,
            "timestamp":        self._fmt(timestamp),
            "receiveTimestamp": self._fmt(receive_ts),
            "resource": {
                "type":   resource_type,
                "labels": resource_labels
            },
            "labels":        labels or {},
            "trace":         trace_id,
            "spanId":        span_id,
            "protoPayload":  proto_payload
        }

    def _ok_status(self) -> Dict[str, Any]:
        return {"code": 0, "message": ""}

    def _error_status(self, code: int, message: str) -> Dict[str, Any]:
        return {"code": code, "message": message}
