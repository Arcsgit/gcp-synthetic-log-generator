"""
Cloud Functions function reference model.
"""

from typing import Optional
from pydantic import BaseModel, Field


class FunctionReference(BaseModel):
    """Reference to a Cloud Functions function (Gen 1 or Gen 2)."""

    project_id: str = Field(description="GCP project ID")
    region: str = Field(description="Deployment region")
    function_name: str = Field(description="Short function name")
    full_name: str = Field(description="Full resource name")
    generation: int = Field(default=2, description="Cloud Functions generation: 1 or 2")
    runtime: str = Field(description="Runtime ID e.g. python311, nodejs20")
    trigger_type: str = Field(description="Trigger type: HTTP, PUBSUB, STORAGE, etc.")

    class Config:
        json_schema_extra = {
            "example": {
                "project_id": "my-project",
                "region": "us-central1",
                "function_name": "process-orders-prod",
                "full_name": "projects/my-project/locations/us-central1/functions/process-orders-prod",
                "generation": 2,
                "runtime": "python311",
                "trigger_type": "HTTP"
            }
        }
