"""
Pub/Sub V2 generator service.
"""

from typing import List

from app.services.base_generator_service import BaseGeneratorService
from app.dto.generation_request import GenerationRequest
from app.models.common.log_entry import LogEntry
from app.builders.pubsub.pubsub_log_builder import PubSubLogBuilder
from app.core.config import settings


class PubSubGeneratorServiceV2(BaseGeneratorService):
    """
    Pub/Sub V2 service: generates ultra-detailed Pub/Sub audit logs
    using PubSubLogBuilder (all builders, full field coverage).
    """

    def __init__(self, output_directory: str):
        super().__init__(
            service_id="PUBSUB",
            output_directory=output_directory
        )
        project_id = getattr(settings, "gcp_project_id", "demo-project")
        self.builder = PubSubLogBuilder(project_id=project_id)

    def generate_logs_for_event_type(
        self,
        event_type: str,
        count: int,
        request: GenerationRequest
    ) -> List[LogEntry]:
        return self.builder.build_logs(
            event_type=event_type,
            count=count,
            timestamp_pattern=request.timestamp_pattern,
            time_range_minutes=request.time_range_minutes,
            error_rate=request.error_rate or 0.05
        )
