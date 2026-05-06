"""
Pub/Sub topic reference model.
"""

from pydantic import BaseModel, Field


class TopicReference(BaseModel):
    """Reference to a Pub/Sub topic."""

    project_id: str = Field(description="GCP project ID")
    topic_id: str = Field(description="Short topic ID (no full path)")
    full_name: str = Field(description="Full resource name: projects/{project}/topics/{topic}")

    class Config:
        json_schema_extra = {
            "example": {
                "project_id": "my-project",
                "topic_id": "orders-prod",
                "full_name": "projects/my-project/topics/orders-prod"
            }
        }
