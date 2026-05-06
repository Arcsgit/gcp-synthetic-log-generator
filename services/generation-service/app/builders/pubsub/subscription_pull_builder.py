"""
Builder for Pub/Sub SUBSCRIPTION_PULL audit logs.
"""

import random
from datetime import datetime
from typing import Dict, Any, Optional, List

from app.builders.pubsub.base_pubsub_builder import BasePubSubBuilder
from app.models.gcp.pubsub.subscription_reference import SubscriptionReference
from app.models.gcp.pubsub.message_metadata import (
    PubSubMessageMetadata,
    SubscriptionPullMetadata
)


class SubscriptionPullBuilder(BasePubSubBuilder):
    """
    Builds ultra-detailed SUBSCRIPTION_PULL audit log entries.

    Each entry contains:
    - Full AuditLog protoPayload with pull request and response
    - Subscription reference with full config
    - Per-message metadata (ID, size, attributes, delivery attempt)
    - Pull statistics (requested vs returned, latency)
    - Error injection for failed pulls
    """

    METHOD = "google.pubsub.v1.Subscriber.Pull"
    PERMISSION = "pubsub.subscriptions.consume"

    def build(
        self,
        timestamp: datetime,
        subscription_id: Optional[str] = None,
        topic_id: Optional[str] = None,
        max_messages: Optional[int] = None,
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

        # ── Pull mechanics ────────────────────────────────────────────────────
        if max_messages is None:
            max_messages = random.choice([1, 10, 50, 100, 500, 1000])

        # Messages actually returned: 0 → max_messages
        messages_returned = (
            0 if should_fail
            else random.randint(0, max_messages)
        )

        messages_meta: List[PubSubMessageMetadata] = []
        for _ in range(messages_returned):
            msg_domain = random.choice(
                list(self.pubsub_gen.MESSAGE_TEMPLATES.keys())
            )
            size = self.pubsub_gen.generate_message_size()
            messages_meta.append(PubSubMessageMetadata(
                message_id=self.pubsub_gen.generate_message_id(),
                data_size_bytes=size,
                attributes=self.pubsub_gen.generate_message_attributes(msg_domain),
                ordering_key=self.pubsub_gen.generate_message_ordering_key(),
                delivery_attempt=self.pubsub_gen.generate_delivery_attempt()
            ))

        pull_meta = SubscriptionPullMetadata(
            subscription_ref=subscription_ref,
            max_messages=max_messages,
            messages_returned=messages_returned,
            messages=messages_meta
        )

        # ── Status / severity ─────────────────────────────────────────────────
        if should_fail:
            status = self._error_status()
            severity = "ERROR"
        elif messages_returned == 0:
            status = self._ok_status()
            severity = "INFO"  # empty pull is normal
        else:
            status = self._ok_status()
            severity = "INFO"

        pull_latency_ms = random.randint(5, 2000)

        # ── Request / response ────────────────────────────────────────────────
        request_dict = {
            "subscription": subscription_resource,
            "maxMessages": max_messages,
            "returnImmediately": random.random() < 0.3
        }
        response_dict = {
            "receivedMessages": [
                {
                    "ackId": self.pubsub_gen.generate_ack_id(),
                    "message": {
                        "messageId": m.message_id,
                        "attributes": m.attributes,
                        "publishTime": self._fmt(timestamp),
                        "data": "...<base64-payload>...",
                        "orderingKey": m.ordering_key or ""
                    },
                    "deliveryAttempt": m.delivery_attempt
                }
                for m in messages_meta
            ]
        }

        # ── Metadata ──────────────────────────────────────────────────────────
        metadata = {
            "@type": "type.googleapis.com/google.pubsub.v1.PubsubAuditMetadata",
            "subscriptionPull": {
                "subscription": subscription_ref.dict(),
                "maxMessagesRequested": max_messages,
                "messagesReturned": messages_returned,
                "pullLatencyMs": pull_latency_ms,
                "totalReceivedBytes": sum(m.data_size_bytes for m in messages_meta),
                "undeliveredMessagesCount": random.randint(0, 10_000),
                "oldestUnackedMessageAgeSeconds": random.randint(0, 3600)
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
