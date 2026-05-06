"""
Networking flow and event metadata models.
"""

from typing import Any, Dict, Optional
from pydantic import BaseModel, Field

from app.models.gcp.networking.network_reference import VpcReference, InstanceReference


class VpcFlowRecord(BaseModel):
    """A single VPC Flow Log record."""

    vpc_ref: VpcReference
    src_ip: str
    dest_ip: str
    src_port: int
    dest_port: int
    protocol: str
    protocol_number: int
    bytes_sent: int
    packets_sent: int
    start_time: str
    end_time: str
    direction: str           # INGRESS | EGRESS | INTERNAL
    reporter: str            # SRC | DEST
    rtt_ms: Optional[float] = None
    src_instance: Optional[InstanceReference] = None
    dest_instance: Optional[InstanceReference] = None


class FirewallRuleHitRecord(BaseModel):
    """A single Firewall Rule match record."""

    vpc_ref: VpcReference
    rule_name: str
    rule_priority: int
    action: str              # ALLOW | DENY
    direction: str           # INGRESS | EGRESS
    protocol: str
    src_ip: str
    dest_ip: str
    src_port: int
    dest_port: int
    target_instance: Optional[InstanceReference] = None
    disposition: str         # ALLOWED | DENIED


class LoadBalancerRequestRecord(BaseModel):
    """A single Load Balancer access log record."""

    lb_type: str
    forwarding_rule_name: str
    backend_service_name: str
    http_method: str
    url: str
    status_code: int
    request_size_bytes: int
    response_size_bytes: int
    latency_ms: int
    client_ip: str
    user_agent: str
    backend_ip: str
    cache_hit: bool = False


class VpnTunnelEventRecord(BaseModel):
    """A single Cloud VPN tunnel state event."""

    tunnel_name: str
    gateway_name: str
    vpc_ref: VpcReference
    peer_ip: str
    local_ip: str
    tunnel_state: str
    ike_version: int
    cipher_suite: str
    uptime_seconds: int
    bytes_in: int
    bytes_out: int
    packets_in: int
    packets_out: int
    error_message: Optional[str] = None
