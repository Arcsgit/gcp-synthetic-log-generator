"""
Builder for Pub/Sub MESSAGE_PUBLISH audit logs.
"""

import random
from datetime import datetime
from typing import Dict, Any, Optional, List

from app.builders.pubsub.base_pubsub_builder import BasePubSubBuilder
from app.models.gcp.pubsub.topic_reference import TopicReference
from app.models.gcp.pubsub.message_metadata import (
    PubSubMessageMetadata,
    PublishRequestMetadata
)


class MessagePublishBuilder(BasePubSubBuilder):
    """
    Builds ultra-detailed MESSAGE_PUBLISH audit log entries.

    Each entry contains:
    - Full AuditLog protoPayload with publish request + response
    - Per-message metadata (ID, size, attributes, ordering key)
    - Batch statistics (message count, total bytes)
    - Topic reference with full configuration
    - Error injection for failed publishes
    """

    METHOD = "google.pubsub.v1.Publisher.Publish"
    PERMISSION = "pubsub.topics.publish"

    def build(
        self,
        timestamp: datetime,
        topic_id: Optional[str] = None,
        message_count: Optional[int] = None,
        domain: Optional[str] = None,
        should_fail: bool = False,
        **kwargs: Any
    ) -> Dict[str, Any]:

        # ── Participants ──────────────────────────────────────────────────────
        principal = self._principal()
        caller_ip = self._caller_ip()
        user_agent = self._user_agent()
        insert_id = self._insert_id()

        # ── Topic ──────────────────────────────────────────────────────────────
        if topic_id is None:
            topic_id = self.pubsub_gen.generate_topic_id()
        resource_name = self._topic_resource(topic_id)

        topic_ref = TopicReference(
            project_id=self.project_id,
            topic_id=topic_id,
            full_name=resource_name
        )

        # ── Messages ──────────────────────────────────────────────────────────
        if message_count is None:
            message_count = random.randint(1, 50)

        total_size = 0
        messages_meta: List[PubSubMessageMetadata] = []
        message_ids: List[str] = []

        for _ in range(message_count):
            msg_domain = domain or random.choice(
                list(self.pubsub_gen.MESSAGE_TEMPLATES.keys())
            )
            payload = self.pubsub_gen.generate_message_payload(msg_domain)
            encoded_data = self.pubsub_gen.encode_message_data(payload)
            size = len(encoded_data)
            total_size += size

            msg_id = self.pubsub_gen.generate_message_id()
            ordering_key = self.pubsub_gen.generate_message_ordering_key()
            attrs = self.pubsub_gen.generate_message_attributes(msg_domain)
            delivery_attempt = self.pubsub_gen.generate_delivery_attempt()

            message_ids.append(msg_id)
            messages_meta.append(PubSubMessageMetadata(
                message_id=msg_id,
                data_size_bytes=size,
                attributes=attrs,
                ordering_key=ordering_key,
                delivery_attempt=delivery_attempt
            ))

        publish_req_meta = PublishRequestMetadata(
            topic_ref=topic_ref,
            message_count=message_count,
            messages=messages_meta,
            total_message_size_bytes=total_size
        )

        # ── Status / severity ─────────────────────────────────────────────────
        if should_fail:
            status = self._error_status("PERMISSION_DENIED")
            severity = "ERROR"
            response = {}
        else:
            status = self._ok_status()
            severity = "INFO"
            response = {"messageIds": message_ids}

        # ── Request dict ──────────────────────────────────────────────────────
        request_dict = {
            "topic": resource_name,
            "messages": [
                {
                    "data": self.pubsub_gen.encode_message_data(
                        self.pubsub_gen.generate_message_payload(
                            domain or random.choice(
                                list(self.pubsub_gen.MESSAGE_TEMPLATES.keys())
                            )
                        )
                    ),
                    "attributes": m.attributes,
                    "messageId": m.message_id,
                    "orderingKey": m.ordering_key or "",
                    "publishTime": self._fmt(timestamp)
                }
                for m in messages_meta
            ]
        }

        # ── Metadata ──────────────────────────────────────────────────────────
        metadata = {
            "@type": "type.googleapis.com/google.pubsub.v1.PubsubAuditMetadata",
            "topicPublish": {
                "topic": topic_ref.dict(),
                "messageCount": message_count,
                "totalMessageSizeBytes": total_size,
                "avgMessageSizeBytes": total_size // max(message_count, 1),
                "messages": [m.dict() for m in messages_meta],
                "deliveryType": "PUSH" if random.random() < 0.3 else "PULL"
            }
        }

        # ── protoPayload ──────────────────────────────────────────────────────
        proto_payload = self._build_proto_payload_skeleton(
            method_name=self.METHOD,
            resource_name=resource_name,
            permission=self.PERMISSION,
            principal_email=principal,
            caller_ip=caller_ip,
            user_agent=user_agent,
            timestamp=timestamp,
            status=status,
            request=request_dict,
            response=response,
            metadata=metadata,
            log_type="DATA_WRITE"
        )
        # ── Outer LogEntry ────────────────────────────────────────────────────

        return self._build_log_entry(
            log_name_suffix=self.LOG_NAME_DATA,
            resource_type="pubsub_topic",
            resource_labels={
                "project_id": self.project_id,
                "topic_id": topic_id
            },
            timestamp=timestamp,
            severity=severity,
            insert_id=insert_id,
            proto_payload=proto_payload,
            labels={
                "service": "pubsub.googleapis.com",
                "method": self.METHOD,
                "topic_id": topic_id
            }
        )
