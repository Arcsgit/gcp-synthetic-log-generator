"""
Cloud Functions V2 generator service.
"""

from typing import List

from app.services.base_generator_service import BaseGeneratorService
from app.dto.generation_request import GenerationRequest
from app.models.common.log_entry import LogEntry
from app.builders.cloud_functions.cloud_functions_log_builder import CloudFunctionsLogBuilder
from app.core.config import settings


class CloudFunctionsGeneratorServiceV2(BaseGeneratorService):
    """
    Cloud Functions V2 service: generates ultra-detailed Cloud Functions
    audit logs using CloudFunctionsLogBuilder (5 event types, full metrics).
    """

    def __init__(self, output_directory: str):
        super().__init__(
            service_id="CLOUD_FUNCTIONS",
            output_directory=output_directory
        )
        project_id = getattr(settings, "gcp_project_id", "demo-project")
        region = getattr(settings, "gcp_region", "us-central1")
        self.builder = CloudFunctionsLogBuilder(
            project_id=project_id,
            region=region
        )

    def generate_logs_for_event_type(
        self,
        event_type: str,
        count: int,
        request: GenerationRequest
    ) -> List[LogEntry]:
        extras = settings.get_service_extras("CLOUD_FUNCTIONS")
        return self.builder.build_logs(
            event_type=event_type,
            count=count,
            timestamp_pattern=request.timestamp_pattern,
            time_range_minutes=request.time_range_minutes,
            error_rate=request.error_rate or settings.default_error_rate,
            cold_start_rate=0.10
        )
