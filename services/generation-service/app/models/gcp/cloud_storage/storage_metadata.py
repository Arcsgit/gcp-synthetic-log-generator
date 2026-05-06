"""
Cloud Storage audit metadata models (subset, synthetic but realistic).
"""

from typing import Optional, Dict, Any
from pydantic import BaseModel, Field

from app.models.gcp.cloud_storage.object_reference import ObjectReference
from app.models.gcp.cloud_storage.bucket_reference import BucketReference


class ObjectAccessMetadata(BaseModel):
    """Metadata for object access (create/read/delete)."""

    object_ref: ObjectReference = Field(description="Object reference")
    bucket_ref: BucketReference = Field(description="Bucket reference")

    storage_class: str = Field(description="Storage class of the object")
    size: int = Field(description="Size in bytes")
    content_type: str = Field(description="MIME content type")
    etag: str = Field(description="ETag value")

    requester_project_id: Optional[str] = Field(
        default=None,
        description="Project ID of the requester if different from bucket project"
    )


class BucketOperationMetadata(BaseModel):
    """Metadata for bucket-level operations."""

    bucket_ref: BucketReference = Field(description="Bucket reference")
    operation: str = Field(description="Bucket operation type, e.g., CREATE, DELETE")
    labels: Dict[str, str] = Field(default_factory=dict, description="Bucket labels")
    retention_policy: Optional[Dict[str, Any]] = Field(
        default=None,
        description="Retention policy configuration"
    )


class StorageAuditMetadata(BaseModel):
    """
    Top-level Cloud Storage audit metadata container.
    Mimics a type like google.cloud.audit.StorageAuditMetadata (synthetic).
    """

    @property
    def type_url(self) -> str:
        return "type.googleapis.com/google.cloud.audit.StorageAuditMetadata"

    object_access: Optional[ObjectAccessMetadata] = None
    bucket_operation: Optional[BucketOperationMetadata] = None
