"""
Pub/Sub V2 main log builder — routes event types to specific builders.
"""

from datetime import datetime, timedelta, timezone
from typing import List

from app.data.generators.identity_generator import IdentityGenerator
from app.data.generators.network_generator import NetworkGenerator
from app.data.generators.pubsub_data_generator import PubSubDataGenerator
from app.models.common.log_entry import LogEntry

from app.builders.pubsub.message_publish_builder import MessagePublishBuilder
from app.builders.pubsub.message_ack_builder import MessageAckBuilder
from app.builders.pubsub.subscription_pull_builder import SubscriptionPullBuilder
from app.builders.pubsub.subscription_create_builder import SubscriptionCreateBuilder
from app.builders.pubsub.topic_create_builder import TopicCreateBuilder
from app.builders.pubsub.subscription_error_builder import SubscriptionErrorBuilder


class PubSubLogBuilder:
    """
    High-level builder for Pub/Sub audit logs.
    Routes event_type strings to the correct builder,
    applies error injection based on error_rate, and
    returns fully populated LogEntry objects.
    """

    SUPPORTED_EVENT_TYPES = {
        "MESSAGE_PUBLISH",
        "MESSAGE_ACK",
        "SUBSCRIPTION_PULL",
        "SUBSCRIPTION_CREATE",
        "TOPIC_CREATE",
        "SUBSCRIPTION_ERROR"
    }

    def __init__(self, project_id: str):
        self.project_id = project_id

        self.identity_gen = IdentityGenerator(project_id)
        self.network_gen = NetworkGenerator()
        self.pubsub_gen = PubSubDataGenerator()

        # Shared builder args
        _args = (project_id, self.identity_gen, self.network_gen, self.pubsub_gen)

        self._builders = {
            "MESSAGE_PUBLISH":    MessagePublishBuilder(*_args),
            "MESSAGE_ACK":        MessageAckBuilder(*_args),
            "SUBSCRIPTION_PULL":  SubscriptionPullBuilder(*_args),
            "SUBSCRIPTION_CREATE": SubscriptionCreateBuilder(*_args),
            "TOPIC_CREATE":        TopicCreateBuilder(*_args),
            "SUBSCRIPTION_ERROR":  SubscriptionErrorBuilder(*_args)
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
        Build a list of LogEntry objects for the given Pub/Sub event type.
        """
        builder = self._builders.get(event_type)
        if builder is None:
            # Graceful fallback
            builder = self._builders["MESSAGE_PUBLISH"]

        base_time = datetime.now(timezone.utc)
        logs: List[LogEntry] = []

        # Cache topic/subscription names per batch for realism
        topic_id = self.pubsub_gen.generate_topic_id()
        subscription_id = self.pubsub_gen.generate_subscription_id(topic_id)

        for i in range(count):
            ts = base_time + timedelta(
                seconds=(i * time_range_minutes * 60) / max(count, 1)
            )
            should_fail = self.pubsub_gen.should_fail(error_rate)

            payload = builder.build(
                timestamp=ts,
                topic_id=topic_id,
                subscription_id=subscription_id,
                should_fail=should_fail
            )

            log_entry = LogEntry(
                timestamp=ts,
                receive_timestamp=ts + timedelta(milliseconds=120),
                log_name=payload["logName"],
                severity=payload["severity"],
                insert_id=payload["insertId"],
                resource=payload["resource"],
                proto_payload=payload["protoPayload"],
                trace=None,
                span_id=None,
                labels=payload.get("labels", {})
            )
            logs.append(log_entry)

        return logs
