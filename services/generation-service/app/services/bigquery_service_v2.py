"""
Enhanced BigQuery log generator service using new builder.

Drop-in replacement for bigquery_service.py with richer logs.
"""

import logging
from typing import List
from datetime import datetime

from app.services.base_generator_service import BaseGeneratorService
from app.builders.bigquery_adapter import BigQueryBuilderAdapter
from app.models.common.log_entry import LogEntry
from app.models.enums.bigquery_event_type import BigQueryEventType
from app.models.enums.timestamp_pattern import TimestampPattern
from app.dto.generation_request import GenerationRequest
from app.dto.generation_response import GenerationResponse, LogStatistics
from app.utils.json_writer import JsonWriter
from app.utils.log_distributor import LogDistributor

logger = logging.getLogger(__name__)


class BigQueryGeneratorServiceV2(BaseGeneratorService):
    """
    Enhanced service for generating BigQuery audit logs.

    Uses new builder with 60+ fields and full GCP audit log structure.
    100% backward compatible with existing API.
    """

    def __init__(self, output_directory: str = "./output"):
        """
        Initialize enhanced BigQuery generator service.

        Args:
            output_directory: Directory to save generated logs
        """
        super().__init__(service_id="BIGQUERY", output_directory=output_directory)
        self.json_writer = JsonWriter()
        logger.info("✨ BigQueryGeneratorServiceV2 initialized (Enhanced Logs)")

    def generate_logs(self, request: GenerationRequest) -> GenerationResponse:
        """
        Generate BigQuery audit logs with enhanced realism.

        ✅ 100% backward compatible with old API
        ✅ Produces logs with 60+ fields vs 8 fields
        ✅ Supports both legacy and modern modes
        """
        start_time = datetime.now()

        # Determine mode
        is_legacy_mode = self._is_legacy_request(request)

        if is_legacy_mode:
            logger.info("📋 Using legacy mode (enable_* flags)")
            return self._generate_logs_legacy(request, start_time)
        else:
            logger.info("🚀 Using modern mode (smart distribution)")
            return self._generate_logs_modern(request, start_time)

    def _is_legacy_request(self, request: GenerationRequest) -> bool:
        """Check if request uses legacy enable_* flags"""
        legacy_flags_enabled = [
            getattr(request, 'enable_query_jobs', False),
            getattr(request, 'enable_load_jobs', False),
            getattr(request, 'enable_extract_jobs', False),
            getattr(request, 'enable_table_reads', False),
            getattr(request, 'enable_table_changes', False),
            getattr(request, 'enable_dataset_operations', False),
        ]

        is_legacy = any(legacy_flags_enabled)

        if request.total_logs is not None and request.total_logs > 0:
            return False

        return is_legacy

    def _generate_logs_modern(
            self,
            request: GenerationRequest,
            start_time: datetime
    ) -> GenerationResponse:
        """Modern mode with smart distribution"""
        logger.info("=" * 80)
        logger.info("🚀 Generating BigQuery logs (MODERN MODE - ENHANCED)")

        total_logs = request.get_effective_total_logs("BIGQUERY")
        logger.info(f"📊 Target total logs: {total_logs}")

        # Get distribution
        distribution = LogDistributor.distribute_logs(
            service_id="BIGQUERY",
            total_logs=total_logs,
            event_type_filter=request.event_types
        )

        # Create adapter (wraps new builder)
        adapter = BigQueryBuilderAdapter(
            project_id=getattr(request, 'project_id', 'my-gcp-project'),
            seed=request.seed
        )

        # Generate logs for each event type
        all_logs: List[LogEntry] = []

        event_type_map = {
            "QUERY_JOB": BigQueryEventType.QUERY_JOB,
            "LOAD_JOB": BigQueryEventType.LOAD_JOB,
            "EXTRACT_JOB": BigQueryEventType.EXTRACT_JOB,
            "TABLE_READ": BigQueryEventType.TABLE_READ,
            "TABLE_CHANGE": BigQueryEventType.TABLE_CHANGE,
            "DATASET_OPERATION": BigQueryEventType.DATASET_OPERATION,
        }

        for event_type_id, count in distribution.items():
            if count == 0:
                continue

            event_type = event_type_map.get(event_type_id)
            if not event_type:
                logger.warning(f"⚠️  Unknown event type: {event_type_id}")
                continue

            logger.info(f"📝 Generating {count} {event_type.get_display_name()} logs...")
            logs = self._generate_logs_for_type(adapter, event_type, count)
            all_logs.extend(logs)
            logger.info(f"✅ Generated {len(logs)} enhanced logs")

        # Sort by timestamp
        all_logs.sort(key=lambda log: log.timestamp)

        # Write to file
        output_file = self._determine_output_file_name(request)
        self.json_writer.write_to_file(all_logs, output_file)

        # Calculate statistics
        statistics = self._calculate_statistics(all_logs)

        execution_time = (datetime.now() - start_time).total_seconds()

        logger.info("=" * 80)
        logger.info(f"✅ Successfully generated {len(all_logs)} ENHANCED audit logs")
        logger.info(f"📁 Output file: {output_file}")
        logger.info(f"⏱️  Execution time: {execution_time:.2f}s")
        logger.info(f"✨ Logs contain 60+ fields (vs 8 in old version)")
        logger.info("=" * 80)

        return GenerationResponse(
            message=f"Successfully generated {len(all_logs)} enhanced BigQuery audit logs",
            service_type="BIGQUERY",
            total_logs_generated=len(all_logs),
            output_file=output_file,
            statistics=statistics,
            generated_at=datetime.now(),
            execution_time_ms=int(execution_time * 1000)
        )

    def _generate_logs_legacy(
            self,
            request: GenerationRequest,
            start_time: datetime
    ) -> GenerationResponse:
        """Legacy mode for backward compatibility"""
        logger.info("=" * 80)
        logger.info("🚀 Generating BigQuery logs (LEGACY MODE - ENHANCED)")
        logger.info(f"📊 Logs per type: {request.logs_per_type}")

        # Create adapter
        adapter = BigQueryBuilderAdapter(
            project_id=getattr(request, 'project_id', 'my-gcp-project'),
            seed=request.seed
        )

        all_logs: List[LogEntry] = []

        if getattr(request, 'enable_query_jobs', True):
            logger.info(f"📝 Generating {request.logs_per_type} Query Job logs...")
            all_logs.extend(
                self._generate_logs_for_type(adapter, BigQueryEventType.QUERY_JOB, request.logs_per_type)
            )

        if getattr(request, 'enable_load_jobs', True):
            logger.info(f"📝 Generating {request.logs_per_type} Load Job logs...")
            all_logs.extend(
                self._generate_logs_for_type(adapter, BigQueryEventType.LOAD_JOB, request.logs_per_type)
            )

        if getattr(request, 'enable_extract_jobs', True):
            logger.info(f"📝 Generating {request.logs_per_type} Extract Job logs...")
            all_logs.extend(
                self._generate_logs_for_type(adapter, BigQueryEventType.EXTRACT_JOB, request.logs_per_type)
            )

        if getattr(request, 'enable_table_reads', True):
            logger.info(f"📝 Generating {request.logs_per_type} Table Read logs...")
            all_logs.extend(
                self._generate_logs_for_type(adapter, BigQueryEventType.TABLE_READ, request.logs_per_type)
            )

        if getattr(request, 'enable_table_changes', True):
            logger.info(f"📝 Generating {request.logs_per_type} Table Change logs...")
            all_logs.extend(
                self._generate_logs_for_type(adapter, BigQueryEventType.TABLE_CHANGE, request.logs_per_type)
            )

        if getattr(request, 'enable_dataset_operations', True):
            logger.info(f"📝 Generating {request.logs_per_type} Dataset Operation logs...")
            all_logs.extend(
                self._generate_logs_for_type(adapter, BigQueryEventType.DATASET_OPERATION, request.logs_per_type)
            )

        # Sort and save
        all_logs.sort(key=lambda log: log.timestamp)

        output_file = self._determine_output_file_name(request)
        self.json_writer.write_to_file(all_logs, output_file)

        statistics = self._calculate_statistics(all_logs)
        execution_time = (datetime.now() - start_time).total_seconds()

        logger.info("=" * 80)
        logger.info(f"✅ Successfully generated {len(all_logs)} enhanced audit logs")
        logger.info(f"📁 Output file: {output_file}")
        logger.info(f"⏱️  Execution time: {execution_time:.2f}s")
        logger.info("=" * 80)

        return GenerationResponse(
            message="Successfully generated enhanced BigQuery audit logs",
            service_type="BIGQUERY",
            total_logs_generated=len(all_logs),
            output_file=output_file,
            statistics=statistics,
            generated_at=datetime.now(),
            execution_time_ms=int(execution_time * 1000)
        )

    def _generate_logs_for_type(
            self,
            adapter: BigQueryBuilderAdapter,
            event_type: BigQueryEventType,
            count: int
    ) -> List[LogEntry]:
        """Generate logs for specific event type"""
        logs = []
        for i in range(count):
            log_entry = adapter.build_log_entry(event_type)
            logs.append(log_entry)

            if (i + 1) % 50 == 0:
                logger.debug(f"Generated {i + 1}/{count} {event_type.get_display_name()} logs")

        return logs

    def _determine_output_file_name(self, request: GenerationRequest) -> str:
        """Determine output file name"""
        if request.output_file_name:
            return f"{self.output_directory}/{request.output_file_name}"

        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        return f"{self.output_directory}/bigquery_enhanced_logs_{timestamp}.json"

    def _calculate_statistics(self, logs: List[LogEntry]) -> LogStatistics:
        """Calculate log statistics"""
        if not logs:
            return LogStatistics(
                info_count=0,
                warning_count=0,
                error_count=0,
                info_percentage=0.0,
                warning_percentage=0.0,
                error_percentage=0.0
            )

        info_count = sum(1 for log in logs if log.severity == "INFO")
        warning_count = sum(1 for log in logs if log.severity == "WARNING")
        error_count = sum(1 for log in logs if log.severity == "ERROR")
        total = len(logs)

        return LogStatistics(
            info_count=info_count,
            warning_count=warning_count,
            error_count=error_count,
            info_percentage=round((info_count / total) * 100, 2),
            warning_percentage=round((warning_count / total) * 100, 2),
            error_percentage=round((error_count / total) * 100, 2)
        )

    def generate_logs_for_event_type(
            self,
            event_type: str,
            count: int,
            request: GenerationRequest
    ) -> List[LogEntry]:
        """Required by BaseGeneratorService - adapts to common interface"""
        event_type_map = {
            "QUERY_JOB": BigQueryEventType.QUERY_JOB,
            "LOAD_JOB": BigQueryEventType.LOAD_JOB,
            "EXTRACT_JOB": BigQueryEventType.EXTRACT_JOB,
            "TABLE_READ": BigQueryEventType.TABLE_READ,
            "TABLE_CHANGE": BigQueryEventType.TABLE_CHANGE,
            "DATASET_OPERATION": BigQueryEventType.DATASET_OPERATION,
        }

        event_enum = event_type_map.get(event_type)
        if not event_enum:
            logger.warning(f"⚠️  Unknown event type: {event_type}")
            return []

        adapter = BigQueryBuilderAdapter(
            project_id=getattr(request, 'project_id', 'my-gcp-project'),
            seed=request.seed
        )

        return self._generate_logs_for_type(adapter, event_enum, count)
