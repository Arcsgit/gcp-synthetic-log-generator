"""
Builder for Cloud Storage BUCKET_CREATE audit logs.
"""

from datetime import datetime, timedelta
from typing import Dict, Any

from app.builders.cloud_storage.object_builders.base_object_builder import BaseObjectBuilder
from app.models.gcp.cloud_storage.bucket_reference import BucketReference
from app.models.gcp.cloud_storage.storage_metadata import (
    BucketOperationMetadata,
    StorageAuditMetadata
)


class BucketCreateBuilder(BaseObjectBuilder):
    """Builds BUCKET_CREATE audit logs for Cloud Storage."""

    def build(
            self,
            timestamp: datetime,
            bucket_name: str,
            object_path: str,  # unused for bucket operations
            should_fail: bool = False
    ) -> Dict[str, Any]:
        user_email = self._get_principal()
        caller_ip = self._get_caller_ip()
        user_agent = self._get_user_agent()

        insert_id = self._get_insert_id()
        receive_timestamp = timestamp + timedelta(milliseconds=120)

        bucket_ref = BucketReference(
            name=bucket_name,
            location="US",
            project_id=self.project_id
        )

        bucket_metadata = BucketOperationMetadata(
            bucket_ref=bucket_ref,
            operation="CREATE",
            labels={
                "environment": "prod",
                "team": "data-platform"
            },
            retention_policy={
                "effectiveTime": self._format_timestamp(timestamp),
                "isLocked": False,
                "retentionPeriod": 60 * 60 * 24 * 365  # 1 year
            }
        )

        metadata = StorageAuditMetadata(bucket_operation=bucket_metadata)

        method_name = "storage.buckets.create"
        resource_name = f"projects/_/buckets/{bucket_name}"

        status = {"code": 0, "message": "OK"}
        severity = "INFO"

        if should_fail:
            status = {
                "code": 7,
                "message": self.storage_gen.generate_error_reason()
            }
            severity = "ERROR"

        return {
            "insertId": insert_id,
            "logName": f"projects/{self.project_id}/logs/cloudaudit.googleapis.com%2Factivity",
            "resource": {
                "type": "gcs_bucket",
                "labels": {
                    "project_id": self.project_id,
                    "bucket_name": bucket_name
                }
            },
            "timestamp": self._format_timestamp(timestamp),
            "receiveTimestamp": self._format_timestamp(receive_timestamp),
            "severity": severity,
            "protoPayload": {
                "@type": "type.googleapis.com/google.cloud.audit.AuditLog",
                "authenticationInfo": {
                    "principalEmail": user_email,
                    "principalSubject": f"user:{user_email}"
                },
                "requestMetadata": {
                    "callerIp": caller_ip,
                    "callerSuppliedUserAgent": user_agent,
                    "requestAttributes": {
                        "time": self._format_timestamp(timestamp),
                        "auth": {}
                    },
                    "destinationAttributes": {}
                },
                "serviceName": "storage.googleapis.com",
                "methodName": method_name,
                "resourceName": resource_name,
                "status": status,
                "metadata": {
                    "@type": metadata.type_url,
                    "bucketOperation": bucket_metadata.dict()
                }
            }
        }
