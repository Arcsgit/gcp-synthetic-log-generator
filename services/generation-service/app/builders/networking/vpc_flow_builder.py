"""
Builder for VPC_FLOW log entries.
"""

import random
from datetime import datetime, timedelta
from typing import Any, Dict

from app.builders.networking.base_networking_builder import BaseNetworkingBuilder
from app.models.gcp.networking.flow_metadata import VpcFlowRecord
from app.models.gcp.networking.network_reference import VpcReference, InstanceReference


class VpcFlowBuilder(BaseNetworkingBuilder):
    """
    Builds VPC_FLOW log entries (platform logs, jsonPayload).

    Mirrors the real VPC Flow Log schema:
    - connection (src/dest IP+port, protocol)
    - bytes_sent, packets_sent
    - start_time, end_time
    - src_instance, dest_instance (with full VM metadata)
    - src_vpc, dest_vpc (with network/subnetwork URIs)
    - reporter (SRC or DEST)
    - rtt_msec (TCP only)
    """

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
        zone = self.networking_gen.generate_zone(self.region)

        protocol = self.networking_gen.generate_protocol()
        src_internal = random.random() < 0.6
        dest_internal = random.random() < 0.6

        src_ip = (
            self.networking_gen.generate_internal_ip()
            if src_internal
            else self.networking_gen.generate_external_ip()
        )
        dest_ip = (
            self.networking_gen.generate_internal_ip()
            if dest_internal
            else self.networking_gen.generate_external_ip()
        )

        src_port = self.networking_gen.generate_port(protocol)
        dest_port = self.networking_gen.generate_port(protocol)
        bytes_sent = self.networking_gen.generate_bytes_sent()
        packets_sent = self.networking_gen.generate_packets(bytes_sent)
        direction = self.networking_gen.generate_flow_direction()
        reporter = self.networking_gen.generate_flow_reporter()
        rtt_ms = (
            self.networking_gen.generate_rtt_ms()
            if protocol == "TCP"
            else None
        )

        end_time = timestamp + timedelta(
            milliseconds=random.randint(1, 60_000)
        )

        vpc_ref = self._vpc_ref(vpc_name, subnet_name)

        # Source instance (only if src_internal)
        src_instance = None
        if src_internal:
            src_name = self.networking_gen.generate_instance_name()
            src_instance = self._instance_ref(src_name, zone, src_ip)

        # Dest instance (only if dest_internal)
        dest_instance = None
        if dest_internal:
            dest_name = self.networking_gen.generate_instance_name()
            dest_instance = self._instance_ref(dest_name, zone, dest_ip)

        proto_num = self.networking_gen.PROTOCOL_NUMBERS.get(protocol, 6)

        # ── jsonPayload mirrors real VPC Flow Log schema ───────────────────────
        json_payload = {
            "connection": {
                "src_ip":   src_ip,
                "dest_ip":  dest_ip,
                "src_port": src_port,
                "dest_port": dest_port,
                "protocol": proto_num
            },
            "bytes_sent":   str(bytes_sent),
            "packets_sent": str(packets_sent),
            "start_time":   self._fmt(timestamp),
            "end_time":     self._fmt(end_time),
            "reporter":     reporter,
            "src_vpc": {
                "project_id":      self.project_id,
                "vpc_name":        vpc_name,
                "subnetwork_name": subnet_name
            },
            "dest_vpc": {
                "project_id":      self.project_id,
                "vpc_name":        vpc_name,
                "subnetwork_name": subnet_name
            } if dest_internal else None,
            "src_instance":  src_instance,
            "dest_instance": dest_instance,
            "rtt_msec":      str(rtt_ms) if rtt_ms else None,
            "flow_direction": direction,
            "internet_routing_details": (
                {"region": random.choice(["us-central1", "europe-west1"])}
                if not dest_internal
                else None
            )
        }

        # Remove None values for clean output
        json_payload = {k: v for k, v in json_payload.items() if v is not None}

        severity = "DEFAULT"  # VPC Flow uses DEFAULT severity

        return self._build_json_payload_log_entry(
            log_name_suffix=self.LOG_NAME_VPC_FLOW,
            resource_type="gce_subnetwork",
            resource_labels={
                "project_id":    self.project_id,
                "region":        self.region,
                "subnetwork_id": str(random.randint(10**15, 10**16 - 1)),
                "subnetwork_name": subnet_name
            },
            timestamp=timestamp,
            severity=severity,
            insert_id=insert_id,
            json_payload=json_payload,
            trace_id=trace_id,
            labels={
                "vpc_name":    vpc_name,
                "subnet_name": subnet_name,
                "protocol":    protocol,
                "direction":   direction
            }
        )
