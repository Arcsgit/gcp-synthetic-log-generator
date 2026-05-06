"""
Cloud Storage object reference model.
"""

from pydantic import BaseModel, Field


class ObjectReference(BaseModel):
    """Reference to a Cloud Storage object."""

    bucket: str = Field(description="Bucket name")
    name: str = Field(description="Object name (path)")
    generation: str = Field(description="Object generation ID")
    metageneration: int = Field(description="Metadata generation ID")

    class Config:
        json_schema_extra = {
            "example": {
                "bucket": "data-lake-prod-us",
                "name": "orders/2026/02/18/orders_20260218.csv",
                "generation": "1739842345678900",
                "metageneration": 3
            }
        }
