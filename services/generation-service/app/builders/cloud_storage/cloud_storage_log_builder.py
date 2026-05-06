"""
Cloud Storage V2 log builder: routes event types to specific builders.
"""

import random
from datetime import datetime, timedelta, timezone
from typing import Dict, Any, List

from app.data.generators.identity_generator import IdentityGenerator
from app.data.generators.network_generator import NetworkGenerator
from app.data.generators.cloud_storage_data_generator import CloudStorageDataGenerator
from app.models.common.log_entry import LogEntry

from app.builders.cloud_storage.object_builders.object_create_builder import ObjectCreateBuilder
from app.builders.cloud_storage.object_builders.object_read_builder import ObjectReadBuilder
from app.builders.cloud_storage.object_builders.object_delete_builder import ObjectDeleteBuilder
from app.builders.cloud_storage.object_builders.bucket_create_builder import BucketCreateBuilder
from app.builders.cloud_storage.object_builders.access_denied_builder import AccessDeniedBuilder


class CloudStorageLogBuilder:
    """High-level builder for Cloud Storage audit logs (V2 enhanced)."""

    def __init__(self, project_id: str):
        self.project_id = project_id

        self.identity_gen = IdentityGenerator(project_id)
        self.network_gen = NetworkGenerator()
        self.storage_gen = CloudStorageDataGenerator()

        # Instantiate per-event-type builders
        self.object_create_builder = ObjectCreateBuilder(
            project_id, self.identity_gen, self.network_gen, self.storage_gen
        )
        self.object_read_builder = ObjectReadBuilder(
            project_id, self.identity_gen, self.network_gen, self.storage_gen
        )
        self.object_delete_builder = ObjectDeleteBuilder(
            project_id, self.identity_gen, self.network_gen, self.storage_gen
        )
        self.bucket_create_builder = BucketCreateBuilder(
            project_id, self.identity_gen, self.network_gen, self.storage_gen
        )
        self.access_denied_builder = AccessDeniedBuilder(
            project_id, self.identity_gen, self.network_gen, self.storage_gen
        )

    def _base_time(self, pattern: str, time_range_minutes: int) -> datetime:
        """Generate a base time for a sequence of logs (reuse your existing timestamp logic)."""
        # For now, just use now; your TimestampGenerator already exists, you can plug it later.
        return datetime.now(timezone.utc)

    def build_logs(
            self,
            event_type: str,
            count: int,
            timestamp_pattern: str,
            time_range_minutes: int
    ) -> List[LogEntry]:
        """Build multiple Cloud Storage logs for a given event type."""
        logs: List[LogEntry] = []

        base_time = self._base_time(timestamp_pattern, time_range_minutes)
        bucket_name = self.storage_gen.generate_bucket_name(self.project_id)

        for i in range(count):
            # Simple linear spread; you can plug in TimestampGenerator for richer patterns.
            ts = base_time + timedelta(
                seconds=(i * time_range_minutes * 60) / max(count, 1)
            )

            object_path = self.storage_gen.generate_object_path()

            # Error injection can be driven by outer error_rate; here we randomize lightly.
            should_fail = False

            if event_type == "OBJECT_CREATE":
                payload = self.object_create_builder.build(
                    timestamp=ts,
                    bucket_name=bucket_name,
                    object_path=object_path,
                    should_fail=should_fail
                )
            elif event_type == "OBJECT_READ":
                payload = self.object_read_builder.build(
                    timestamp=ts,
                    bucket_name=bucket_name,
                    object_path=object_path,
                    should_fail=should_fail
                )
            elif event_type == "OBJECT_DELETE":
                payload = self.object_delete_builder.build(
                    timestamp=ts,
                    bucket_name=bucket_name,
                    object_path=object_path,
                    should_fail=should_fail
                )
            elif event_type == "BUCKET_CREATE":
                payload = self.bucket_create_builder.build(
                    timestamp=ts,
                    bucket_name=bucket_name,
                    object_path="",  # not needed
                    should_fail=should_fail
                )
            elif event_type == "ACCESS_DENIED":
                payload = self.access_denied_builder.build(
                    timestamp=ts,
                    bucket_name=bucket_name,
                    object_path=object_path,
                    should_fail=True
                )
            else:
                # Fallback to OBJECT_READ
                payload = self.object_read_builder.build(
                    timestamp=ts,
                    bucket_name=bucket_name,
                    object_path=object_path,
                    should_fail=should_fail
                )

            log_entry = LogEntry(
                timestamp=ts,
                receive_timestamp=ts + timedelta(milliseconds=100),
                log_name=payload["logName"],
                severity=payload["severity"],
                insert_id=payload["insertId"],
                resource=payload["resource"],
                proto_payload=payload["protoPayload"],
                trace=None,
                span_id=None,
                labels={}
            )

            logs.append(log_entry)

        return logs
