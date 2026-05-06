"""
Builder for VPN_TUNNEL_EVENT audit log entries.
"""

import random
from datetime import datetime
from typing import Any, Dict

from app.builders.networking.base_networking_builder import BaseNetworkingBuilder


class VpnTunnelEventBuilder(BaseNetworkingBuilder):
    """
    Builds VPN_TUNNEL_EVENT audit log entries (protoPayload).

    Covers tunnel state changes: ESTABLISHED, NO_INCOMING_PACKETS,
    NEGOTIATION_FAILURE, AUTHORIZATION_ERROR, and DEPROVISIONING.
    Each entry includes full IKE metadata, cipher suite, and traffic stats.
    """

    METHOD = "compute.vpnTunnels.insert"
    PERMISSION = "compute.vpnTunnels.get"

    # Error states that should produce WARNING/ERROR logs
    ERROR_STATES = {
        "AUTHORIZATION_ERROR",
        "NEGOTIATION_FAILURE",
        "REJECTED"
    }

    def build(
        self,
        timestamp: datetime,
        should_fail: bool = False,
        **kwargs: Any
    ) -> Dict[str, Any]:

        insert_id = self._insert_id()
        trace_id = self._trace_id()

        vpc_name = self.networking_gen.generate_vpc_name()
        subnet_name = self.networking_gen.generate_subnet_name()
        tunnel_name = self.networking_gen.generate_vpn_tunnel_name()
        gateway_name = self.networking_gen.generate_vpn_gateway_name()

        peer_ip = self.networking_gen.generate_peer_ip()
        local_ip = self.networking_gen.generate_external_ip()
        ike_version = self.networking_gen.generate_ike_version()
        cipher_suite = self.networking_gen.generate_cipher_suite()
        uptime_seconds = self.networking_gen.generate_vpn_uptime_seconds()

        if should_fail:
            tunnel_state = random.choice(
                list(self.ERROR_STATES)
            )
        else:
            tunnel_state = self.networking_gen.generate_vpn_state()

        bytes_in = self.networking_gen.generate_bytes_sent()
        bytes_out = self.networking_gen.generate_bytes_sent()
        packets_in = self.networking_gen.generate_packets(bytes_in)
        packets_out = self.networking_gen.generate_packets(bytes_out)

        vpc_ref = self._vpc_ref(vpc_name, subnet_name)
        tunnel_resource = (
            f"projects/{self.project_id}/regions/{self.region}"
            f"/vpnTunnels/{tunnel_name}"
        )

        # Severity
        if tunnel_state in self.ERROR_STATES:
            severity = "ERROR"
            status = self._error_status(
                2,
                f"VPN tunnel {tunnel_name} entered state {tunnel_state}"
            )
        elif tunnel_state == "NO_INCOMING_PACKETS":
            severity = "WARNING"
            status = self._ok_status()
        else:
            severity = "NOTICE"
            status = self._ok_status()

        error_message = None
        if tunnel_state == "AUTHORIZATION_ERROR":
            error_message = "Pre-shared key mismatch or unauthorized peer."
        elif tunnel_state == "NEGOTIATION_FAILURE":
            error_message = (
                f"IKEv{ike_version} phase 1/2 negotiation failed. "
                f"Cipher suite mismatch or DPD timeout."
            )
        elif tunnel_state == "REJECTED":
            error_message = "Tunnel rejected by peer gateway."

        proto_payload = {
            "@type": "type.googleapis.com/google.cloud.audit.AuditLog",
            "status": status,
            "serviceName": self.SERVICE_NAME,
            "methodName": self.METHOD,
            "resourceName": tunnel_resource,
            "request": {
                "@type": "type.googleapis.com/compute.VpnTunnel",
                "name": tunnel_name,
                "region": self.region,
                "ikeVersion": ike_version,
                "peerIp": peer_ip,
                "localIp": local_ip,
                "status": tunnel_state,
                "vpnGateway": (
                    f"projects/{self.project_id}/regions/{self.region}"
                    f"/vpnGateways/{gateway_name}"
                )
            },
            "response": {
                "@type": "type.googleapis.com/compute.Operation",
                "status": "DONE" if status["code"] == 0 else "FAILED",
                "operationType": "insert"
            },
            "metadata": {
                "tunnelEvent": {
                    "tunnelName":    tunnel_name,
                    "gatewayName":   gateway_name,
                    "tunnelState":   tunnel_state,
                    "ikeVersion":    ike_version,
                    "cipherSuite":   cipher_suite,
                    "uptimeSeconds": uptime_seconds,
                    "peerIp":        peer_ip,
                    "localIp":       local_ip,
                    "traffic": {
                        "bytesIn":    bytes_in,
                        "bytesOut":   bytes_out,
                        "packetsIn":  packets_in,
                        "packetsOut": packets_out
                    },
                    "vpcRef":        vpc_ref,
                    "errorMessage":  error_message
                }
            }
        }

        return self._build_proto_payload_log_entry(
            log_name_suffix=self.LOG_NAME_VPN,
            resource_type="vpn_tunnel",
            resource_labels={
                "project_id": self.project_id,
                "region":     self.region,
                "tunnel_id":  str(random.randint(10**15, 10**16 - 1))
            },
            timestamp=timestamp,
            severity=severity,
            insert_id=insert_id,
            proto_payload=proto_payload,
            trace_id=trace_id,
            labels={
                "tunnel_name":  tunnel_name,
                "tunnel_state": tunnel_state,
                "ike_version":  str(ike_version),
                "peer_ip":      peer_ip
            }
        )
