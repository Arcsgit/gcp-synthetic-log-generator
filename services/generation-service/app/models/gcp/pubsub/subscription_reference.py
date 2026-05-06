"""
Pub/Sub subscription reference model.
"""

from typing import Optional
from pydantic import BaseModel, Field


class SubscriptionReference(BaseModel):
    """Reference to a Pub/Sub subscription."""

    project_id: str = Field(description="GCP project ID")
    subscription_id: str = Field(description="Short subscription ID")
    full_name: str = Field(description="Full resource name")
    topic_full_name: str = Field(description="Full name of the associated topic")
    ack_deadline_seconds: int = Field(
        default=60,
        description="Acknowledgement deadline in seconds"
    )
    push_endpoint: Optional[str] = Field(
        default=None,
        description="Push endpoint URL if push delivery is configured"
    )
    enable_message_ordering: bool = Field(
        default=False,
        description="Whether message ordering is enabled"
    )
    enable_exactly_once_delivery: bool = Field(
        default=False,
        description="Whether exactly-once delivery is enabled"
    )

    class Config:
        json_schema_extra = {
            "example": {
                "project_id": "my-project",
                "subscription_id": "orders-prod-analytics-sink",
                "full_name": "projects/my-project/subscriptions/orders-prod-analytics-sink",
                "topic_full_name": "projects/my-project/topics/orders-prod",
                "ack_deadline_seconds": 60,
                "push_endpoint": None,
                "enable_message_ordering": False,
                "enable_exactly_once_delivery": False
            }
        }
