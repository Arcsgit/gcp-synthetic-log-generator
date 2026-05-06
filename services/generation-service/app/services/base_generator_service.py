"""Base interface for all service generators"""

from abc import ABC, abstractmethod
from typing import Dict, List, Optional
import logging

from app.dto.generation_request import GenerationRequest
from app.dto.generation_response import GenerationResponse
from app.models.common.log_entry import LogEntry
from app.core.service_registry import service_registry
from app.utils.log_distributor import LogDistributor

logger = logging.getLogger(__name__)


class BaseGeneratorService(ABC):
    """
    Abstract base class for all GCP service log generators.

    All service generators must inherit from this and implement generate_logs_for_event_type.
    """

    def __init__(self, service_id: str, output_directory: str):
        self.service_id = service_id
        self.output_directory = output_directory
        self.service_metadata = service_registry.get_service(service_id)

        logger.info(f"✅ Initialized {self.service_id} generator")
        logger.info(f"   Event types: {self.service_metadata.get_event_type_ids()}")

    def generate_logs(self, request: GenerationRequest) -> GenerationResponse:
        """
        Main entry point for log generation.
        Works for both single-service and multi-service scenarios.
        """
        logger.info("=" * 80)
        logger.info(f"🚀 Generating logs for {self.service_id}")

        # Calculate effective total logs
        total_logs = request.get_effective_total_logs(self.service_id)
        logger.info(f"📊 Target total logs: {total_logs}")

        # Distribute logs across event types
        distribution = LogDistributor.distribute_logs(
            service_id=self.service_id,
            total_logs=total_logs,
            event_type_filter=request.event_types
        )

        # Generate logs for each event type
        all_logs: List[LogEntry] = []

        for event_type_id, count in distribution.items():
            if count == 0:
                continue

            logger.info(f"📝 Generating {count} logs for {event_type_id}")

            event_logs = self.generate_logs_for_event_type(
                event_type=event_type_id,
                count=count,
                request=request
            )

            all_logs.extend(event_logs)
            logger.info(f"✅ Generated {len(event_logs)} logs for {event_type_id}")

        # Sort by timestamp
        all_logs.sort(key=lambda log: log.timestamp)

        # Write to file
        from app.utils.json_writer import JsonWriter
        json_writer = JsonWriter()

        output_file = self._generate_output_filename(request.output_file_name)
        json_writer.write_to_file(all_logs, output_file)

        # Calculate statistics
        from app.dto.generation_response import LogStatistics
        stats = self._calculate_statistics(all_logs)

        logger.info(f"✅ {self.service_id} generation complete: {len(all_logs)} logs")
        logger.info("=" * 80)

        return GenerationResponse(
            message=f"Successfully generated {len(all_logs)} {self.service_id} logs",
            service_type=self.service_id,
            total_logs_generated=len(all_logs),
            output_file=output_file,
            statistics=stats
        )

    @abstractmethod
    def generate_logs_for_event_type(
            self,
            event_type: str,
            count: int,
            request: GenerationRequest
    ) -> List[LogEntry]:
        """
        Generate logs for a specific event type.

        This MUST be implemented by each service generator.

        Args:
            event_type: Event type ID (e.g., "QUERY_JOB", "JOB_SUBMIT")
            count: Number of logs to generate for this event type
            request: Original generation request for context

        Returns:
            List of LogEntry objects
        """
        pass

    def _generate_output_filename(self, custom_name: Optional[str] = None) -> str:
        """Generate output filename"""
        from datetime import datetime

        if custom_name:
            filename = custom_name if custom_name.endswith('.json') else f"{custom_name}.json"
        else:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"{self.service_id.lower()}_audit_logs_{timestamp}.json"

        return f"{self.output_directory}/{filename}"

    def _calculate_statistics(self, logs: List[LogEntry]) -> Dict:
        """Calculate log statistics"""
        error_count = sum(1 for log in logs if log.severity == "ERROR")
        warning_count = sum(1 for log in logs if log.severity == "WARNING")
        info_count = len(logs) - error_count - warning_count

        total = len(logs) or 1

        return {
            "info_count": info_count,
            "warning_count": warning_count,
            "error_count": error_count,
            "info_percentage": round(info_count / total * 100, 2),
            "warning_percentage": round(warning_count / total * 100, 2),
            "error_percentage": round(error_count / total * 100, 2),
        }
