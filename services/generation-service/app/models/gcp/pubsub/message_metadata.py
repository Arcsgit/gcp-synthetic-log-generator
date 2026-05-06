"""
Pub/Sub message metadata and audit metadata models.
"""

from typing import Dict, Any, Optional, List
from pydantic import BaseModel, Field

from app.models.gcp.pubsub.topic_reference import TopicReference
from app.models.gcp.pubsub.subscription_reference import SubscriptionReference


class PubSubMessageMetadata(BaseModel):
    """
    Metadata for a single Pub/Sub message.
    Includes payload summary, attributes, ordering, and delivery info.
    """
    message_id: str = Field(description="Pub/Sub-assigned message ID")
    data_size_bytes: int = Field(description="Encoded message payload size")
    attributes: Dict[str, str] = Field(
        default_factory=dict,
        description="User-supplied message attributes"
    )
    ordering_key: Optional[str] = Field(
        default=None,
        description="Message ordering key (if used)"
    )
    delivery_attempt: int = Field(
        default=1,
        description="Delivery attempt count"
    )


class PublishRequestMetadata(BaseModel):
    """
    Metadata captured during a PUBLISH request.
    """
    topic_ref: TopicReference
    message_count: int = Field(description="Number of messages in the batch")
    messages: List[PubSubMessageMetadata] = Field(
        default_factory=list,
        description="Per-message metadata"
    )
    total_message_size_bytes: int = Field(
        description="Total size of all messages in the batch"
    )


class SubscriptionPullMetadata(BaseModel):
    """
    Metadata captured during a SUBSCRIPTION_PULL request.
    """
    subscription_ref: SubscriptionReference
    max_messages: int = Field(
        description="Max messages requested in pull"
    )
    messages_returned: int = Field(
        description="Actual messages returned"
    )
    messages: List[PubSubMessageMetadata] = Field(
        default_factory=list,
        description="Per-message metadata"
    )


class AcknowledgeRequestMetadata(BaseModel):
    """
    Metadata captured during an ACK or NACK request.
    """
    subscription_ref: SubscriptionReference
    ack_ids: List[str] = Field(
        description="List of acknowledged message IDs"
    )
    ack_count: int = Field(description="Number of messages acknowledged")


class TopicCreateMetadata(BaseModel):
    """
    Metadata for a TOPIC_CREATE admin operation.
    """
    topic_ref: TopicReference
    labels: Dict[str, str] = Field(
        default_factory=dict,
        description="Labels applied to the topic"
    )
    message_retention_duration: Optional[str] = Field(
        default=None,
        description="Message retention duration (e.g., '604800s' for 7 days)"
    )


class SubscriptionCreateMetadata(BaseModel):
    """
    Metadata for a SUBSCRIPTION_CREATE admin operation.
    """
    subscription_ref: SubscriptionReference
    topic_ref: TopicReference
    labels: Dict[str, str] = Field(
        default_factory=dict,
        description="Labels applied to the subscription"
    )


class SubscriptionErrorMetadata(BaseModel):
    """
    Metadata for a SUBSCRIPTION_ERROR event.
    """
    subscription_ref: SubscriptionReference
    error: Dict[str, Any] = Field(
        description="gRPC error with code and message"
    )
    message_id: Optional[str] = Field(
        default=None,
        description="Message ID that caused the error"
    )
    delivery_attempt: int = Field(
        default=1,
        description="Attempt count when error occurred"
    )
