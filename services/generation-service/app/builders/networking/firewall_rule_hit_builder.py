"""
Builder for FIREWALL_RULE_HIT log entries.
"""

import random
from datetime import datetime
from typing import Any, Dict

from app.builders.networking.base_networking_builder import BaseNetworkingBuilder


class FirewallRuleHitBuilder(BaseNetworkingBuilder):
    """
    Builds FIREWALL_RULE_HIT log entries (platform logs, jsonPayload).

    Mirrors the real GCP Firewall Rules Logging schema with:
    - rule_details (name, priority, action, direction, IP ranges)
    - connection (src/dest IP, port, protocol)
    - instance (target VM metadata)
    - disposition (ALLOWED or DENIED)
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
        instance_name = self.networking_gen.generate_instance_name()
        instance_ip = self.networking_gen.generate_internal_ip()

        protocol = self.networking_gen.generate_protocol()
        proto_num = self.networking_gen.PROTOCOL_NUMBERS.get(protocol, 6)

        direction = self.networking_gen.generate_firewall_direction()
        action = self.networking_gen.generate_firewall_action()
        rule_name = self.networking_gen.generate_firewall_rule()
        priority = self.networking_gen.generate_firewall_priority()

        # For DENY, force ERROR/WARNING severity
        if action == "DENY" or should_fail:
            action = "DENY"
            disposition = "DENIED"
            severity = "WARNING"
        else:
            disposition = "ALLOWED"
            severity = "DEFAULT"

        # Src/dest based on direction
        if direction == "INGRESS":
            src_ip = self.networking_gen.generate_external_ip()
            dest_ip = instance_ip
        else:
            src_ip = instance_ip
            dest_ip = self.networking_gen.generate_external_ip()

        src_port = self.networking_gen.generate_port(protocol)
        dest_port = self.networking_gen.generate_port(protocol)

        vpc_ref = self._vpc_ref(vpc_name, subnet_name)
        target_instance = self._instance_ref(instance_name, zone, instance_ip)

        json_payload = {
            "rule_details": {
                "reference": (
                    f"network:{vpc_name}/firewall:{rule_name}"
                ),
                "priority":  priority,
                "action":    action,
                "direction": direction,
                "ip_port_info": [
                    {
                        "ip_protocol": protocol,
                        "port_range":  [str(dest_port)]
                    }
                ]
            },
            "connection": {
                "src_ip":   src_ip,
                "dest_ip":  dest_ip,
                "src_port": src_port,
                "dest_port": dest_port,
                "protocol": proto_num
            },
            "disposition":    disposition,
            "direction":      direction,
            "src_instance":   None if direction == "INGRESS" else target_instance,
            "dest_instance":  target_instance if direction == "INGRESS" else None,
            "src_vpc": {
                "project_id":      self.project_id,
                "vpc_name":        vpc_name,
                "subnetwork_name": subnet_name
            },
            "dest_vpc": {
                "project_id":      self.project_id,
                "vpc_name":        vpc_name,
                "subnetwork_name": subnet_name
            }
        }

        json_payload = {k: v for k, v in json_payload.items() if v is not None}

        return self._build_json_payload_log_entry(
            log_name_suffix=self.LOG_NAME_FIREWALL,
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
                "rule_name":   rule_name,
                "action":      action,
                "disposition": disposition
            }
        )
