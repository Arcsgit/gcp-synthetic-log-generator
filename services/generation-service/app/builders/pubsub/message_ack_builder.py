"""
Builder for Pub/Sub MESSAGE_ACK audit logs.
"""

import random
from datetime import datetime
from typing import Dict, Any, Optional, List

from app.builders.pubsub.base_pubsub_builder import BasePubSubBuilder
from app.models.gcp.pubsub.subscription_reference import SubscriptionReference
from app.models.gcp.pubsub.message_metadata import AcknowledgeRequestMetadata


class MessageAckBuilder(BasePubSubBuilder):
    """
    Builds ultra-detailed MESSAGE_ACK audit log entries.

    Each entry contains:
    - Full AuditLog protoPayload with acknowledge request
    - Subscription reference with full config
    - Per-message ack IDs (batch acknowledgement)
    - Processing latency and delivery attempt metadata
    - Error injection for failed acknowledgements
    """

    METHOD = "google.pubsub.v1.Subscriber.Acknowledge"
    PERMISSION = "pubsub.subscriptions.consume"

    def build(
        self,
        timestamp: datetime,
        subscription_id: Optional[str] = None,
        topic_id: Optional[str] = None,
        ack_count: Optional[int] = None,
        should_fail: bool = False,
        **kwargs: Any
    ) -> Dict[str, Any]:

        principal = self._principal()
        caller_ip = self._caller_ip()
        user_agent = self._user_agent()
        insert_id = self._insert_id()

        # ── Topic / Subscription ──────────────────────────────────────────────
        if topic_id is None:
            topic_id = self.pubsub_gen.generate_topic_id()
        if subscription_id is None:
            subscription_id = self.pubsub_gen.generate_subscription_id(topic_id)

        subscription_resource = self._subscription_resource(subscription_id)
        topic_resource = self._topic_resource(topic_id)

        subscription_ref = SubscriptionReference(
            project_id=self.project_id,
            subscription_id=subscription_id,
            full_name=subscription_resource,
            topic_full_name=topic_resource,
            ack_deadline_seconds=self.pubsub_gen.generate_ack_deadline(),
            push_endpoint=None,
            enable_message_ordering=random.random() < 0.2,
            enable_exactly_once_delivery=random.random() < 0.1
        )

        # ── Ack IDs ──────────────────────────────────────────────────────────
        if ack_count is None:
            ack_count = random.randint(1, 100)

        ack_ids = [self.pubsub_gen.generate_ack_id() for _ in range(ack_count)]

        ack_metadata = AcknowledgeRequestMetadata(
            subscription_ref=subscription_ref,
            ack_ids=ack_ids,
            ack_count=ack_count
        )

        # ── Status / severity ─────────────────────────────────────────────────
        if should_fail:
            status = self._error_status("PERMISSION_DENIED")
            severity = "ERROR"
        else:
            status = self._ok_status()
            severity = "INFO"

        # ── Processing latency (realistic: 10ms – 30s) ─────────────────────────
        processing_latency_ms = random.randint(10, 30_000)

        # ── Request / response ────────────────────────────────────────────────
        request_dict = {
            "subscription": subscription_resource,
            "ackIds": ack_ids
        }
        response_dict = {}

        # ── Metadata ──────────────────────────────────────────────────────────
        metadata = {
            "@type": "type.googleapis.com/google.pubsub.v1.PubsubAuditMetadata",
            "subscriptionAck": {
                "subscription": subscription_ref.dict(),
                "ackCount": ack_count,
                "processingLatencyMs": processing_latency_ms,
                "deliveryAttempt": self.pubsub_gen.generate_delivery_attempt(),
                "enableExactlyOnce": subscription_ref.enable_exactly_once_delivery
            }
        }

        proto_payload = self._build_proto_payload_skeleton(
            method_name=self.METHOD,
            resource_name=subscription_resource,
            permission=self.PERMISSION,
            principal_email=principal,
            caller_ip=caller_ip,
            user_agent=user_agent,
            timestamp=timestamp,
            status=status,
            request=request_dict,
            response=response_dict,
            metadata=metadata,
            log_type="DATA_READ"
        )

        return self._build_log_entry(
            log_name_suffix=self.LOG_NAME_DATA,
            resource_type="pubsub_subscription",
            resource_labels={
                "project_id": self.project_id,
                "subscription_id": subscription_id
            },
            timestamp=timestamp,
            severity=severity,
            insert_id=insert_id,
            proto_payload=proto_payload,
            labels={
                "service": "pubsub.googleapis.com",
                "method": self.METHOD,
                "subscription_id": subscription_id,
                "topic_id": topic_id
            }
        )
