"""
Cloud Storage V2 generator service using CloudStorageLogBuilder.
"""

from typing import List

from app.services.base_generator_service import BaseGeneratorService
from app.dto.generation_request import GenerationRequest
from app.models.common.log_entry import LogEntry
from app.builders.cloud_storage.cloud_storage_log_builder import CloudStorageLogBuilder


class CloudStorageGeneratorServiceV2(BaseGeneratorService):
    """
    Cloud Storage V2 service.

    Generates enhanced Cloud Storage audit logs using CloudStorageLogBuilder.
    """

    def __init__(self, output_directory: str):
        super().__init__(service_id="CLOUD_STORAGE", output_directory=output_directory)
        self.builder = CloudStorageLogBuilder(project_id="demo-project")  # TODO: project_id from settings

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
        )
