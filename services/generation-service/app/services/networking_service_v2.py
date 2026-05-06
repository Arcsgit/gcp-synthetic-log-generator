"""
Networking V2 generator service.
"""

from typing import List

from app.services.base_generator_service import BaseGeneratorService
from app.dto.generation_request import GenerationRequest
from app.models.common.log_entry import LogEntry
from app.builders.networking.networking_log_builder import NetworkingLogBuilder
from app.core.config import settings


class NetworkingGeneratorServiceV2(BaseGeneratorService):
    """
    Networking V2 service: generates ultra-detailed GCP Networking logs
    using NetworkingLogBuilder (4 event types: VPC Flow, Firewall,
    Load Balancer, VPN).
    """

    def __init__(self, output_directory: str):
        super().__init__(
            service_id="NETWORKING",
            output_directory=output_directory
        )
        project_id = getattr(settings, "gcp_project_id", "demo-project")
        region = getattr(settings, "gcp_region", "us-central1")
        self.builder = NetworkingLogBuilder(
            project_id=project_id,
            region=region
        )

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
            error_rate=request.error_rate or settings.default_error_rate
        )
