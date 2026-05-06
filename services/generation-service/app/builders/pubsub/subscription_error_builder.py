"""
Builder for Pub/Sub SUBSCRIPTION_ERROR audit logs.
"""

import random
from datetime import datetime
from typing import Dict, Any, Optional

from app.builders.pubsub.base_pubsub_builder import BasePubSubBuilder
from app.models.gcp.pubsub.subscription_reference import SubscriptionReference
from app.models.gcp.pubsub.message_metadata import SubscriptionErrorMetadata


class SubscriptionErrorBuilder(BasePubSubBuilder):
    """
    Builds SUBSCRIPTION_ERROR audit log entries.

    Covers nack, dead-letter, delivery failure, and expired ack events
    with full error context.
    """

    METHOD = "google.pubsub.v1.Subscriber.ModifyAckDeadline"
    PERMISSION = "pubsub.subscriptions.consume"

    def build(
        self,
        timestamp: datetime,
        subscription_id: Optional[str] = None,
        topic_id: Optional[str] = None,
        should_fail: bool = True,  # always an error event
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

        subscription_resource = self._subscription_resource(subscription_id)
        topic_resource = self._topic_resource(topic_id)

        subscription_ref = SubscriptionReference(
            project_id=self.project_id,
            subscription_id=subscription_id,
            full_name=subscription_resource,
            topic_full_name=topic_resource,
            ack_deadline_seconds=self.pubsub_gen.generate_ack_deadline(),
            push_endpoint=None,
            enable_message_ordering=False,
            enable_exactly_once_delivery=False
        )

        error = self.pubsub_gen.generate_error(
            random.choice(["PERMISSION_DENIED", "RESOURCE_EXHAUSTED", "INTERNAL"])
        )
        msg_id = self.pubsub_gen.generate_message_id()
        delivery_attempt = self.pubsub_gen.generate_delivery_attempt()

        error_meta = SubscriptionErrorMetadata(
            subscription_ref=subscription_ref,
            error=error,
            message_id=msg_id,
            delivery_attempt=delivery_attempt
        )

        status = error
        severity = "ERROR"

        error_scenario = random.choice([
            "NACK", "DEAD_LETTER", "ACK_DEADLINE_EXPIRED", "DELIVERY_FAILURE"
        ])

        request_dict = {
            "subscription": subscription_resource,
            "ackIds": [self.pubsub_gen.generate_ack_id()],
            "ackDeadlineSeconds": 0  # 0 = NACK immediately
        }
        response_dict = {}

        metadata = {
            "@type": "type.googleapis.com/google.pubsub.v1.PubsubAuditMetadata",
            "subscriptionError": {
                **error_meta.dict(),
                "errorScenario": error_scenario,
                "deadLetterTopicMessageCount": random.randint(1, 100),
                "maxDeliveryAttempts": random.randint(5, 20),
                "messagePublishTime": self._fmt(timestamp)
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
                "topic_id": topic_id,
                "error_scenario": error_scenario
            }
        )
