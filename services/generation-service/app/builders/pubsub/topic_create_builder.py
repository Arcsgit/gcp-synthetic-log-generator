"""
Builder for Pub/Sub TOPIC_CREATE audit logs.
"""

import random
from datetime import datetime
from typing import Dict, Any, Optional

from app.builders.pubsub.base_pubsub_builder import BasePubSubBuilder
from app.models.gcp.pubsub.topic_reference import TopicReference
from app.models.gcp.pubsub.message_metadata import TopicCreateMetadata


class TopicCreateBuilder(BasePubSubBuilder):
    """
    Builds TOPIC_CREATE admin audit log entries.
    """

    METHOD = "google.pubsub.v1.Publisher.CreateTopic"
    PERMISSION = "pubsub.topics.create"

    def build(
        self,
        timestamp: datetime,
        topic_id: Optional[str] = None,
        should_fail: bool = False,
        **kwargs: Any
    ) -> Dict[str, Any]:

        principal = self._principal()
        caller_ip = self._caller_ip()
        user_agent = self._user_agent()
        insert_id = self._insert_id()

        if topic_id is None:
            topic_id = self.pubsub_gen.generate_topic_id()

        topic_resource = self._topic_resource(topic_id)

        topic_ref = TopicReference(
            project_id=self.project_id,
            topic_id=topic_id,
            full_name=topic_resource
        )

        retention_days = random.choice([1, 3, 7, None])
        retention_duration = f"{retention_days * 86400}s" if retention_days else None

        topic_create_meta = TopicCreateMetadata(
            topic_ref=topic_ref,
            labels={
                "environment": random.choice(["prod", "staging", "dev"]),
                "team": random.choice(["data-platform", "backend", "ml-team"]),
                "cost-center": f"cc-{random.randint(100, 999)}"
            },
            message_retention_duration=retention_duration
        )

        if should_fail:
            status = self._error_status("PERMISSION_DENIED")
            severity = "ERROR"
        else:
            status = self._ok_status()
            severity = "INFO"

        request_dict = {
            "name": topic_resource,
            "labels": topic_create_meta.labels,
            "messageStoragePolicy": {
                "allowedPersistenceRegions": random.sample(
                    ["us-central1", "us-east1", "europe-west1", "asia-east1"],
                    k=random.randint(1, 3)
                )
            },
            "messageRetentionDuration": retention_duration,
            "schemaSettings": {
                "schema": f"projects/{self.project_id}/schemas/{topic_id}-schema",
                "encoding": random.choice(["JSON", "BINARY"])
            } if random.random() < 0.3 else {}
        }

        response_dict = (
            {"name": topic_resource, "labels": topic_create_meta.labels}
            if not should_fail else {}
        )

        metadata = {
            "@type": "type.googleapis.com/google.pubsub.v1.PubsubAuditMetadata",
            "topicCreation": topic_create_meta.dict()
        }

        proto_payload = self._build_proto_payload_skeleton(
            method_name=self.METHOD,
            resource_name=topic_resource,
            permission=self.PERMISSION,
            principal_email=principal,
            caller_ip=caller_ip,
            user_agent=user_agent,
            timestamp=timestamp,
            status=status,
            request=request_dict,
            response=response_dict,
            metadata=metadata,
            log_type="ADMIN_WRITE"
        )

        return self._build_log_entry(
            log_name_suffix=self.LOG_NAME_ADMIN,
            resource_type="pubsub_topic",
            resource_labels={
                "project_id": self.project_id,
                "topic_id": topic_id
            },
            timestamp=timestamp,
            severity=severity,
            insert_id=insert_id,
            proto_payload=proto_payload,
            labels={
                "service": "pubsub.googleapis.com",
                "method": self.METHOD,
                "topic_id": topic_id
            }
        )
