"""
Cloud Storage bucket reference model.
"""

from pydantic import BaseModel, Field


class BucketReference(BaseModel):
    """Reference to a Cloud Storage bucket."""

    name: str = Field(description="Bucket name")
    location: str = Field(description="Bucket location / region")
    project_id: str = Field(description="Owning project ID")

    class Config:
        json_schema_extra = {
            "example": {
                "name": "data-lake-prod-us",
                "location": "US",
                "project_id": "my-gcp-project"
            }
        }
