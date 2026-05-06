"""BigQuery log generator service"""

import logging
from typing import List, Dict
from datetime import datetime

from app.services.base_generator_service import BaseGeneratorService
from app.builders.bigquery_log_entry_builder import BigQueryLogEntryBuilder
from app.models.common.log_entry import LogEntry
from app.models.enums.bigquery_event_type import BigQueryEventType
from app.models.enums.timestamp_pattern import TimestampPattern
from app.dto.generation_request import GenerationRequest
from app.dto.generation_response import GenerationResponse, LogStatistics
from app.utils.json_writer import JsonWriter
from app.core.service_registry import service_registry
from app.utils.log_distributor import LogDistributor

logger = logging.getLogger(__name__)


class BigQueryGeneratorService(BaseGeneratorService):
    """Service for generating BigQuery audit logs"""

    def __init__(self, output_directory: str = "./output"):
        """
        Initialize BigQuery generator service.

        Args:
            output_directory: Directory to save generated logs
        """
        super().__init__(service_id="BIGQUERY", output_directory=output_directory)
        self.json_writer = JsonWriter()

    def generate_logs(self, request: GenerationRequest) -> GenerationResponse:
        """
        Generate BigQuery audit logs.

        ✅ Works for both:
        - Single service generation (direct API call)
        - Multi-service scenarios (called by orchestrator)
        """
        start_time = datetime.now()

        # Determine if this is legacy mode (with enable_* flags) or modern mode
        is_legacy_mode = self._is_legacy_request(request)

        if is_legacy_mode:
            # Use legacy generation (backward compatible)
            return self._generate_logs_legacy(request, start_time)
        else:
            # Use modern generation with smart distribution
            return self._generate_logs_modern(request, start_time)

    # def _is_legacy_request(self, request: GenerationRequest) -> bool:
    #     """Check if request uses legacy enable_* flags"""
    #     return any([
    #         request.enable_query_jobs if hasattr(request, 'enable_query_jobs') else False,
    #         request.enable_load_jobs if hasattr(request, 'enable_load_jobs') else False,
    #         request.enable_extract_jobs if hasattr(request, 'enable_extract_jobs') else False,
    #         request.enable_table_reads if hasattr(request, 'enable_table_reads') else False,
    #         request.enable_table_changes if hasattr(request, 'enable_table_changes') else False,
    #         request.enable_dataset_operations if hasattr(request, 'enable_dataset_operations') else False,
    #     ])
    def _is_legacy_request(self, request: GenerationRequest) -> bool:
        """
        Check if request uses legacy enable_* flags.

        ✅ FIXED: Only return True if at least one flag is explicitly True
        """
        # Check if ANY legacy flag is explicitly enabled
        legacy_flags_enabled = [
            getattr(request, 'enable_query_jobs', False),
            getattr(request, 'enable_load_jobs', False),
            getattr(request, 'enable_extract_jobs', False),
            getattr(request, 'enable_table_reads', False),
            getattr(request, 'enable_table_changes', False),
            getattr(request, 'enable_dataset_operations', False),
        ]

        # ✅ Legacy mode ONLY if at least one flag is True
        is_legacy = any(legacy_flags_enabled)

        # ✅ But if total_logs is set, always use modern mode
        if request.total_logs is not None and request.total_logs > 0:
            return False

        return is_legacy

    def _generate_logs_modern(self, request: GenerationRequest, start_time: datetime) -> GenerationResponse:
        """
        ✅ MODERN: Smart distribution across event types based on weights
        """
        logger.info("=" * 80)
        logger.info("🚀 Generating BigQuery logs (MODERN MODE)")

        # Calculate effective total logs
        total_logs = request.get_effective_total_logs("BIGQUERY")
        logger.info(f"📊 Target total logs: {total_logs}")

        # Get log distribution
        distribution = LogDistributor.distribute_logs(
            service_id="BIGQUERY",
            total_logs=total_logs,
            event_type_filter=request.event_types
        )

        # Parse timestamp pattern
        timestamp_pattern = self._parse_timestamp_pattern(request.timestamp_pattern)

        # Create builder
        builder = BigQueryLogEntryBuilder(
            error_rate=request.error_rate,
            warning_rate=request.warning_rate,
            timestamp_pattern=timestamp_pattern,
            time_range_minutes=request.time_range_minutes,
            seed=request.seed
        )

        # Generate logs for each event type
        all_logs: List[LogEntry] = []

        # Map event type IDs to enum values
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
            logs = self._generate_logs_for_type(builder, event_type, count)
            all_logs.extend(logs)
            logger.info(f"✅ Generated {len(logs)} {event_type.get_display_name()} logs")

        # Sort by timestamp
        all_logs.sort(key=lambda log: log.timestamp)

        # Write to file
        output_file = self._determine_output_file_name(request)
        self.json_writer.write_to_file(all_logs, output_file)

        # Calculate statistics
        statistics = self._calculate_statistics(all_logs)

        execution_time = (datetime.now() - start_time).total_seconds()

        logger.info("=" * 80)
        logger.info(f"✅ Successfully generated {len(all_logs)} BigQuery audit log entries")
        logger.info(f"📁 Output file: {output_file}")
        logger.info(f"⏱️  Execution time: {execution_time:.2f}s")
        logger.info("=" * 80)

        return GenerationResponse(
            message=f"Successfully generated {len(all_logs)} BigQuery audit logs",
            service_type="BIGQUERY",
            total_logs_generated=len(all_logs),
            output_file=output_file,
            statistics=statistics,
            generated_at=datetime.now(),
            execution_time_ms=int(execution_time * 1000)
        )

    def _generate_logs_legacy(self, request: GenerationRequest, start_time: datetime) -> GenerationResponse:
        """
        ✅ LEGACY: Original implementation with enable_* flags
        Kept for backward compatibility
        """
        logger.info("=" * 80)
        logger.info("🚀 Generating BigQuery logs (LEGACY MODE)")
        logger.info(f"📊 Logs per type: {request.logs_per_type}")

        try:
            # Parse timestamp pattern
            timestamp_pattern = self._parse_timestamp_pattern(request.timestamp_pattern)

            # Create log entry builder
            builder = BigQueryLogEntryBuilder(
                error_rate=request.error_rate,
                warning_rate=request.warning_rate,
                timestamp_pattern=timestamp_pattern,
                time_range_minutes=request.time_range_minutes,
                seed=request.seed
            )

            # Generate logs for each enabled event type
            all_logs: List[LogEntry] = []

            if getattr(request, 'enable_query_jobs', True):
                logger.info(f"📝 Generating {request.logs_per_type} Query Job logs...")
                all_logs.extend(
                    self._generate_logs_for_type(builder, BigQueryEventType.QUERY_JOB, request.logs_per_type)
                )

            if getattr(request, 'enable_load_jobs', True):
                logger.info(f"📝 Generating {request.logs_per_type} Load Job logs...")
                all_logs.extend(
                    self._generate_logs_for_type(builder, BigQueryEventType.LOAD_JOB, request.logs_per_type)
                )

            if getattr(request, 'enable_extract_jobs', True):
                logger.info(f"📝 Generating {request.logs_per_type} Extract Job logs...")
                all_logs.extend(
                    self._generate_logs_for_type(builder, BigQueryEventType.EXTRACT_JOB, request.logs_per_type)
                )

            if getattr(request, 'enable_table_reads', True):
                logger.info(f"📝 Generating {request.logs_per_type} Table Read logs...")
                all_logs.extend(
                    self._generate_logs_for_type(builder, BigQueryEventType.TABLE_READ, request.logs_per_type)
                )

            if getattr(request, 'enable_table_changes', True):
                logger.info(f"📝 Generating {request.logs_per_type} Table Change logs...")
                all_logs.extend(
                    self._generate_logs_for_type(builder, BigQueryEventType.TABLE_CHANGE, request.logs_per_type)
                )

            if getattr(request, 'enable_dataset_operations', True):
                logger.info(f"📝 Generating {request.logs_per_type} Dataset Operation logs...")
                all_logs.extend(
                    self._generate_logs_for_type(builder, BigQueryEventType.DATASET_OPERATION, request.logs_per_type)
                )

            # Sort by timestamp
            all_logs.sort(key=lambda log: log.timestamp)

            # Write to file
            output_file = self._determine_output_file_name(request)
            self.json_writer.write_to_file(all_logs, output_file)

            # Calculate statistics
            statistics = self._calculate_statistics(all_logs)

            execution_time = (datetime.now() - start_time).total_seconds()

            logger.info("=" * 80)
            logger.info(f"✅ Successfully generated {len(all_logs)} BigQuery audit log entries")
            logger.info(f"📁 Output file: {output_file}")
            logger.info(f"⏱️  Execution time: {execution_time:.2f}s")
            logger.info("=" * 80)

            return GenerationResponse(
                message="Successfully generated BigQuery audit logs",
                service_type="BIGQUERY",
                total_logs_generated=len(all_logs),
                output_file=output_file,
                statistics=statistics,
                generated_at=datetime.now(),
                execution_time_ms=int(execution_time * 1000)
            )

        except Exception as e:
            logger.error(f"❌ Error generating BigQuery logs: {e}", exc_info=True)
            raise RuntimeError(f"Failed to generate BigQuery logs: {str(e)}") from e

    def generate_logs_for_event_type(
        self,
        event_type: str,
        count: int,
        request: GenerationRequest
    ) -> List[LogEntry]:
        """
        ✅ NEW: Required by BaseGeneratorService
        Adapts to the common interface for multi-service scenarios
        """
        # Map event type string to enum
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

        # Parse timestamp pattern
        timestamp_pattern = self._parse_timestamp_pattern(request.timestamp_pattern)

        # Create builder
        builder = BigQueryLogEntryBuilder(
            error_rate=request.error_rate,
            warning_rate=request.warning_rate,
            timestamp_pattern=timestamp_pattern,
            time_range_minutes=request.time_range_minutes,
            seed=request.seed
        )

        return self._generate_logs_for_type(builder, event_enum, count)

    def _generate_logs_for_type(
        self,
        builder: BigQueryLogEntryBuilder,
        event_type: BigQueryEventType,
        count: int
    ) -> List[LogEntry]:
        """✅ EXISTING: Your original implementation - unchanged"""
        logs = []
        for i in range(count):
            log_entry = builder.build_log_entry(event_type)
            logs.append(log_entry)

            # Log progress every 50 entries
            if (i + 1) % 50 == 0:
                logger.debug(f"Generated {i + 1}/{count} {event_type.get_display_name()} logs")

        return logs

    def _determine_output_file_name(self, request: GenerationRequest) -> str:
        """✅ EXISTING: Your original implementation - unchanged"""
        if request.output_file_name:
            return f"{self.output_directory}/{request.output_file_name}"

        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        return f"{self.output_directory}/bigquery_audit_logs_{timestamp}.json"

    def _calculate_statistics(self, logs: List[LogEntry]) -> LogStatistics:
        """✅ EXISTING: Your original implementation - unchanged"""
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

    def _parse_timestamp_pattern(self, pattern: str) -> TimestampPattern:
        """✅ EXISTING: Your original implementation - unchanged"""
        try:
            return TimestampPattern(pattern.upper())
        except (ValueError, AttributeError):
            logger.warning(f"Invalid timestamp pattern '{pattern}', using STEADY_STREAM")
            return TimestampPattern.STEADY_STREAM
