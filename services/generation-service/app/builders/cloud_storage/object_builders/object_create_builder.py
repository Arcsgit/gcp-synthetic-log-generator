"""
Builder for Cloud Storage OBJECT_CREATE audit logs.
"""

from datetime import datetime, timedelta
from typing import Dict, Any

from app.builders.cloud_storage.object_builders.base_object_builder import BaseObjectBuilder
from app.data.generators.cloud_storage_data_generator import CloudStorageDataGenerator
from app.models.gcp.cloud_storage.object_reference import ObjectReference
from app.models.gcp.cloud_storage.bucket_reference import BucketReference
from app.models.gcp.cloud_storage.storage_metadata import (
    ObjectAccessMetadata,
    StorageAuditMetadata
)


class ObjectCreateBuilder(BaseObjectBuilder):
    """Builds OBJECT_CREATE (upload) audit logs for Cloud Storage."""

    def build(
            self,
            timestamp: datetime,
            bucket_name: str,
            object_path: str,
            should_fail: bool = False
    ) -> Dict[str, Any]:
        user_email = self._get_principal()
        caller_ip = self._get_caller_ip()
        user_agent = self._get_user_agent()

        insert_id = self._get_insert_id()
        receive_timestamp = timestamp + timedelta(milliseconds=100)

        # Generate object metadata
        size = self.storage_gen.generate_object_size()
        content_type = self.storage_gen.get_content_type(object_path)
        storage_class = self.storage_gen.generate_storage_class()
        etag = self.storage_gen.generate_etag()
        generation = self.storage_gen.generate_generation_id()
        metageneration = self.storage_gen.generate_metageneration_id()

        object_ref = ObjectReference(
            bucket=bucket_name,
            name=object_path,
            generation=generation,
            metageneration=metageneration
        )

        bucket_ref = BucketReference(
            name=bucket_name,
            location="US",  # could be parameterized
            project_id=self.project_id
        )

        access_metadata = ObjectAccessMetadata(
            object_ref=object_ref,
            bucket_ref=bucket_ref,
            storage_class=storage_class,
            size=size,
            content_type=content_type,
            etag=etag,
            requester_project_id=self.project_id
        )

        metadata = StorageAuditMetadata(object_access=access_metadata)

        # Permission and method
        method_name = "storage.objects.create"
        permission = "storage.objects.create"
        resource_name = self._build_resource_name(bucket_name, object_path)

        # Error handling
        status = {"code": 0, "message": "OK"}
        severity = "INFO"

        if should_fail:
            status = {
                "code": 7,  # PERMISSION_DENIED
                "message": self.storage_gen.generate_error_reason()
            }
            severity = "ERROR"

        return {
            "insertId": insert_id,
            "logName": f"projects/{self.project_id}/logs/cloudaudit.googleapis.com%2Fdata_access",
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
                    "objectAccess": access_metadata.dict()
                }
            }
        }
