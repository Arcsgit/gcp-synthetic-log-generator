"""
Base builder for Cloud Storage object-level audit logs.
"""

import uuid
from abc import ABC, abstractmethod
from datetime import datetime, timezone
from typing import Dict, Any

from app.data.generators.identity_generator import IdentityGenerator
from app.data.generators.network_generator import NetworkGenerator
from app.data.generators.cloud_storage_data_generator import CloudStorageDataGenerator


class BaseObjectBuilder(ABC):
    """Base class for Cloud Storage object operation log builders."""

    def __init__(
        self,
        project_id: str,
        identity_gen: IdentityGenerator,
        network_gen: NetworkGenerator,
        storage_gen: CloudStorageDataGenerator
    ):
        self.project_id = project_id
        self.identity_gen = identity_gen
        self.network_gen = network_gen
        self.storage_gen = storage_gen

    @abstractmethod
    def build(
        self,
        timestamp: datetime,
        bucket_name: str,
        object_path: str,
        should_fail: bool = False
    ) -> Dict[str, Any]:
        """Build a specific operation log entry."""
        raise NotImplementedError

    def _format_timestamp(self, dt: datetime) -> str:
        """Format datetime to RFC3339 with Z."""
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return dt.replace(tzinfo=None).isoformat() + "Z"

    def _build_resource_name(self, bucket_name: str, object_path: str) -> str:
        return f"projects/_/buckets/{bucket_name}/objects/{object_path}"

    def _get_principal(self) -> str:
        """Generate a realistic principal email."""
        return self.identity_gen.generate_user_email()

    def _get_caller_ip(self) -> str:
        return self.network_gen.generate_ip_address(internal=False)   # ✅ now exists

    def _get_user_agent(self) -> str:
        return self.network_gen.generate_user_agent(source="gcloud")  # ✅ already existed

    def _get_insert_id(self) -> str:
        return uuid.uuid4().hex
