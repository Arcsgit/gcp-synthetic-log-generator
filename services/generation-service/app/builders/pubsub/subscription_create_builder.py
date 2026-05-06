"""
Builder for Pub/Sub SUBSCRIPTION_CREATE audit logs.
"""

import random
from datetime import datetime
from typing import Dict, Any, Optional

from app.builders.pubsub.base_pubsub_builder import BasePubSubBuilder
from app.models.gcp.pubsub.topic_reference import TopicReference
from app.models.gcp.pubsub.subscription_reference import SubscriptionReference
from app.models.gcp.pubsub.message_metadata import SubscriptionCreateMetadata


class SubscriptionCreateBuilder(BasePubSubBuilder):
    """
    Builds SUBSCRIPTION_CREATE admin audit log entries.

    Covers both pull and push subscription creation with full config.
    """

    METHOD = "google.pubsub.v1.Subscriber.CreateSubscription"
    PERMISSION = "pubsub.subscriptions.create"

    def build(
        self,
        timestamp: datetime,
        subscription_id: Optional[str] = None,
        topic_id: Optional[str] = None,
        should_fail: bool = False,
        **kwargs: Any
    ) -> Dict[str, Any]:

        principal = self._principal()
        caller_ip = self._caller_ip()
        user_agent = self._user_agent()
        insert_id = self._insert_id()

        if topic_id is None:
            topic_id = self.pubsub_gen.generate_topic_id()
        if subscription_id is None:
            subscription_id = self.pubsub_gen.generate_subscription_id(topic_id)

        topic_resource = self._topic_resource(topic_id)
        subscription_resource = self._subscription_resource(subscription_id)

        is_push = random.random() < 0.25
        push_endpoint = self.pubsub_gen.generate_push_endpoint() if is_push else None
        ack_deadline = self.pubsub_gen.generate_ack_deadline()
        enable_ordering = random.random() < 0.2
        exactly_once = random.random() < 0.1

        topic_ref = TopicReference(
            project_id=self.project_id,
            topic_id=topic_id,
            full_name=topic_resource
        )
        subscription_ref = SubscriptionReference(
            project_id=self.project_id,
            subscription_id=subscription_id,
            full_name=subscription_resource,
            topic_full_name=topic_resource,
            ack_deadline_seconds=ack_deadline,
            push_endpoint=push_endpoint,
            enable_message_ordering=enable_ordering,
            enable_exactly_once_delivery=exactly_once
        )

        sub_create_meta = SubscriptionCreateMetadata(
            subscription_ref=subscription_ref,
            topic_ref=topic_ref,
            labels={
                "environment": random.choice(["prod", "staging", "dev"]),
                "team": random.choice(["data-platform", "backend", "ml-team"])
            }
        )

        if should_fail:
            status = self._error_status("PERMISSION_DENIED")
            severity = "ERROR"
        else:
            status = self._ok_status()
            severity = "INFO"

        request_dict = {
            "name": subscription_resource,
            "topic": topic_resource,
            "pushConfig": {"pushEndpoint": push_endpoint} if is_push else {},
            "ackDeadlineSeconds": ack_deadline,
            "retainAckedMessages": random.random() < 0.3,
            "messageRetentionDuration": f"{random.choice([86400, 259200, 604800])}s",
            "enableMessageOrdering": enable_ordering,
            "enableExactlyOnceDelivery": exactly_once,
            "deadLetterPolicy": {
                "deadLetterTopic": self._topic_resource(
                    f"{topic_id}-dead-letter"
                ),
                "maxDeliveryAttempts": random.randint(5, 20)
            } if random.random() < 0.3 else {},
            "retryPolicy": {
                "minimumBackoff": f"{random.randint(1, 10)}s",
                "maximumBackoff": f"{random.randint(60, 600)}s"
            }
        }
        response_dict = (
            {
                "name": subscription_resource,
                "topic": topic_resource,
                "ackDeadlineSeconds": ack_deadline
            }
            if not should_fail else {}
        )

        metadata = {
            "@type": "type.googleapis.com/google.pubsub.v1.PubsubAuditMetadata",
            "subscriptionCreation": sub_create_meta.dict()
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
            log_type="ADMIN_WRITE"
        )

        return self._build_log_entry(
            log_name_suffix=self.LOG_NAME_ADMIN,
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
