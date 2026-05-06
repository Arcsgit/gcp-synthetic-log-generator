"""
Networking V2 main log builder — routes event types to builders.
"""

import random
from datetime import datetime, timedelta, timezone
from typing import List

from app.data.generators.identity_generator import IdentityGenerator
from app.data.generators.network_generator import NetworkGenerator
from app.data.generators.networking_data_generator import NetworkingDataGenerator
from app.models.common.log_entry import LogEntry
from app.core.config import settings

from app.builders.networking.vpc_flow_builder import VpcFlowBuilder
from app.builders.networking.firewall_rule_hit_builder import FirewallRuleHitBuilder
from app.builders.networking.load_balancer_request_builder import LoadBalancerRequestBuilder
from app.builders.networking.vpn_tunnel_event_builder import VpnTunnelEventBuilder


class NetworkingLogBuilder:
    """
    High-level builder for GCP Networking logs.

    Routes event_type strings to the correct per-event builder.
    Handles both jsonPayload (VPC Flow, Firewall) and
    protoPayload (Load Balancer, VPN) log types transparently.
    """

    SUPPORTED_EVENT_TYPES = {
        "VPC_FLOW",
        "FIREWALL_RULE_HIT",
        "LOAD_BALANCER_REQUEST",
        "VPN_TUNNEL_EVENT"
    }

    def __init__(self, project_id: str, region: str):
        self.project_id = project_id
        self.region = region

        self.identity_gen = IdentityGenerator(project_id)
        self.network_gen = NetworkGenerator()
        self.networking_gen = NetworkingDataGenerator()

        _args = (
            project_id, region,
            self.identity_gen, self.network_gen, self.networking_gen
        )

        self._builders = {
            "VPC_FLOW":               VpcFlowBuilder(*_args),
            "FIREWALL_RULE_HIT":       FirewallRuleHitBuilder(*_args),
            "LOAD_BALANCER_REQUEST":   LoadBalancerRequestBuilder(*_args),
            "VPN_TUNNEL_EVENT":        VpnTunnelEventBuilder(*_args)
        }

    def build_logs(
        self,
        event_type: str,
        count: int,
        timestamp_pattern: str,
        time_range_minutes: int,
        error_rate: float = 0.05
    ) -> List[LogEntry]:
        """
        Build a list of LogEntry objects for the given Networking event type.
        """
        builder = self._builders.get(event_type, self._builders["VPC_FLOW"])

        base_time = datetime.now(timezone.utc)
        logs: List[LogEntry] = []

        for i in range(count):
            ts = base_time + timedelta(
                seconds=(i * time_range_minutes * 60) / max(count, 1)
            )

            should_fail = self.networking_gen.should_fail(error_rate)
            payload = builder.build(timestamp=ts, should_fail=should_fail)

            # ── Build LogEntry based on payload type ──────────────────────────
            # VPC Flow and Firewall use jsonPayload; LB and VPN use protoPayload
            has_proto = "protoPayload" in payload
            has_http = "httpRequest" in payload

            log_entry = LogEntry(
                timestamp=ts,
                receive_timestamp=ts + timedelta(milliseconds=random.randint(10, 150)),
                log_name=payload["logName"],
                severity=payload["severity"],
                insert_id=payload["insertId"],
                resource=payload["resource"],
                proto_payload=payload.get("protoPayload") or payload.get("jsonPayload", {}),
                trace=payload.get("trace"),
                span_id=payload.get("spanId"),
                labels=payload.get("labels", {})
            )
            logs.append(log_entry)

        return logs
