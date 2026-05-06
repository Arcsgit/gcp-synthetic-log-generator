"""Dataproc log generator service"""

import logging
from typing import List, Dict
from datetime import datetime
from pathlib import Path

from app.services.base_generator_service import BaseGeneratorService
from app.builders.dataproc_log_entry_builder import DataprocLogEntryBuilder
from app.models.common.log_entry import LogEntry
from app.models.enums.dataproc_event_type import DataprocEventType
from app.models.enums.timestamp_pattern import TimestampPattern
from app.dto.generation_request import GenerationRequest
from app.dto.generation_response import GenerationResponse, LogStatistics
from app.utils.json_writer import JsonWriter
from app.core.service_registry import service_registry
from app.utils.log_distributor import LogDistributor

logger = logging.getLogger(__name__)


class DataprocGeneratorService(BaseGeneratorService):
    """Service for generating Dataproc audit logs"""

    def __init__(self, output_directory: str = "./output"):
        """
        Initialize Dataproc generator service.

        Args:
            output_directory: Directory to save generated logs
        """
        super().__init__(service_id="DATAPROC", output_directory=output_directory)
        self.json_writer = JsonWriter()

    def generate_logs(self, request: GenerationRequest) -> GenerationResponse:
        """
        Generate Dataproc audit logs based on request parameters.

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
    #         getattr(request, 'enable_job_events', False),
    #         getattr(request, 'enable_cluster_events', False),
    #         getattr(request, 'enable_spark_events', False),
    #         getattr(request, 'enable_yarn_events', False),
    #         getattr(request, 'enable_hdfs_events', False),
    #         getattr(request, 'enable_autoscaler_events', False),
    #     ])

    def _is_legacy_request(self, request: GenerationRequest) -> bool:
        """
        Check if request uses legacy enable_* flags.

        ✅ FIXED: Only return True if at least one flag is explicitly True
        """
        legacy_flags_enabled = [
            getattr(request, 'enable_job_events', False),
            getattr(request, 'enable_cluster_events', False),
            getattr(request, 'enable_spark_events', False),
            getattr(request, 'enable_yarn_events', False),
            getattr(request, 'enable_hdfs_events', False),
            getattr(request, 'enable_autoscaler_events', False),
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
        logger.info("🚀 Generating Dataproc logs (MODERN MODE)")

        # Calculate effective total logs
        total_logs = request.get_effective_total_logs("DATAPROC")
        logger.info(f"📊 Target total logs: {total_logs}")
        logger.info(f"⚠️  Error rate: {request.error_rate * 100}%")
        logger.info(f"⚠️  Warning rate: {request.warning_rate * 100}%")
        logger.info(f"⏰ Timestamp pattern: {request.timestamp_pattern}")

        # Get log distribution
        distribution = LogDistributor.distribute_logs(
            service_id="DATAPROC",
            total_logs=total_logs,
            event_type_filter=request.event_types
        )

        # Parse timestamp pattern
        timestamp_pattern = self._parse_timestamp_pattern(request.timestamp_pattern)

        # Create builder
        builder = DataprocLogEntryBuilder(
            error_rate=request.error_rate,
            warning_rate=request.warning_rate,
            timestamp_pattern=timestamp_pattern,
            time_range_minutes=request.time_range_minutes,
            seed=request.seed
        )

        # Generate logs for each event type
        all_logs: List[LogEntry] = []

        # Map event type IDs from registry to enum values
        event_type_map = self._get_event_type_map()

        for event_type_id, count in distribution.items():
            if count == 0:
                continue

            event_type = event_type_map.get(event_type_id)
            if not event_type:
                logger.warning(f"⚠️  Unknown event type: {event_type_id}")
                continue

            logger.info(f"📝 Generating {count} {event_type.get_display_name()} logs...")
            logs = self._generate_for_type(builder, event_type, count)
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
        logger.info(f"✅ Successfully generated {len(all_logs)} Dataproc audit log entries")
        logger.info(f"📁 Output file: {output_file}")
        logger.info(f"⏱️  Execution time: {execution_time:.2f}s")
        logger.info("=" * 80)

        return GenerationResponse(
            message=f"Successfully generated {len(all_logs)} Dataproc audit logs",
            service_type="DATAPROC",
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
        logger.info("🚀 Generating Dataproc logs (LEGACY MODE)")
        logger.info(f"📊 Logs per type: {request.logs_per_type}")
        logger.info(f"⚠️  Error rate: {request.error_rate * 100}%")
        logger.info(f"⚠️  Warning rate: {request.warning_rate * 100}%")
        logger.info(f"⏰ Timestamp pattern: {request.timestamp_pattern}")

        try:
            # Create log entry builder
            builder = DataprocLogEntryBuilder(
                error_rate=request.error_rate,
                warning_rate=request.warning_rate,
                timestamp_pattern=self._parse_timestamp_pattern(request.timestamp_pattern),
                time_range_minutes=request.time_range_minutes,
                seed=request.seed
            )

            # Define event types to generate
            event_types_to_generate = self._get_event_types_to_generate(request)

            logger.info(f"Generating logs for {len(event_types_to_generate)} event types")

            # Generate logs for each event type
            all_logs: List[LogEntry] = []

            for event_type in event_types_to_generate:
                logger.info(f"📝 Generating {request.logs_per_type} {event_type.get_display_name()} logs...")
                logs = self._generate_for_type(builder, event_type, request.logs_per_type)
                all_logs.extend(logs)

            # Sort by timestamp for realistic ordering
            all_logs.sort(key=lambda log: log.timestamp)

            # Write to file
            output_file = self._determine_output_file_name(request)
            self.json_writer.write_to_file(all_logs, output_file)

            # Calculate statistics
            statistics = self._calculate_statistics(all_logs)

            execution_time = (datetime.now() - start_time).total_seconds()

            logger.info("=" * 80)
            logger.info(f"✅ Successfully generated {len(all_logs)} Dataproc audit log entries")
            logger.info(f"📊 Event types: {len(event_types_to_generate)}")
            logger.info(f"📁 Output file: {output_file}")
            logger.info(f"⏱️  Execution time: {execution_time:.2f}s")
            logger.info("=" * 80)

            return GenerationResponse(
                message="Successfully generated Dataproc audit logs",
                service_type="DATAPROC",
                total_logs_generated=len(all_logs),
                output_file=output_file,
                statistics=statistics,
                generated_at=datetime.now(),
                execution_time_ms=int(execution_time * 1000)
            )

        except Exception as e:
            logger.error(f"❌ Error generating Dataproc logs: {e}", exc_info=True)
            raise RuntimeError(f"Failed to generate Dataproc logs: {str(e)}") from e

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
        event_type_map = self._get_event_type_map()

        event_enum = event_type_map.get(event_type)
        if not event_enum:
            logger.warning(f"⚠️  Unknown event type: {event_type}")
            return []

        # Parse timestamp pattern
        timestamp_pattern = self._parse_timestamp_pattern(request.timestamp_pattern)

        # Create builder
        builder = DataprocLogEntryBuilder(
            error_rate=request.error_rate,
            warning_rate=request.warning_rate,
            timestamp_pattern=timestamp_pattern,
            time_range_minutes=request.time_range_minutes,
            seed=request.seed
        )

        return self._generate_for_type(builder, event_enum, count)

    def _get_event_type_map(self) -> Dict[str, DataprocEventType]:
        """
        ✅ NEW: Map event type IDs from service registry to enum values
        This mapping connects the registry to your actual enum
        """
        return {
            "JOB_SUBMIT": DataprocEventType.JOB_SUBMIT,
            "JOB_STATUS_UPDATE": DataprocEventType.JOB_START,  # Map to closest match
            "CLUSTER_CREATE": DataprocEventType.CLUSTER_CREATE,
            "CLUSTER_DELETE": DataprocEventType.CLUSTER_DELETE,
            "CLUSTER_UPDATE": DataprocEventType.CLUSTER_UPDATE,
            "SPARK_APPLICATION": DataprocEventType.SPARK_APPLICATION_START,

            # Additional mappings for all your event types
            "JOB_START": DataprocEventType.JOB_START,
            "JOB_COMPLETE": DataprocEventType.JOB_COMPLETE,
            "JOB_ERROR": DataprocEventType.JOB_ERROR,
            "SPARK_STAGE_COMPLETE": DataprocEventType.SPARK_STAGE_COMPLETE,
            "SPARK_EXECUTOR_ADDED": DataprocEventType.SPARK_EXECUTOR_ADDED,
            "YARN_RESOURCE_MANAGER": DataprocEventType.YARN_RESOURCE_MANAGER,
            "YARN_APPLICATION_SUBMIT": DataprocEventType.YARN_APPLICATION_SUBMIT,
            "HDFS_NAMENODE": DataprocEventType.HDFS_NAMENODE,
            "HDFS_BLOCK_REPORT": DataprocEventType.HDFS_BLOCK_REPORT,
            "AUTOSCALER_SCALE_UP": DataprocEventType.AUTOSCALER_SCALE_UP,
            "AUTOSCALER_SCALE_DOWN": DataprocEventType.AUTOSCALER_SCALE_DOWN,
        }

    def _get_event_types_to_generate(self, request: GenerationRequest) -> List[DataprocEventType]:
        """
        ✅ EXISTING: Your original implementation - unchanged
        Determine which Dataproc event types to generate based on request.
        """
        event_types = []

        # Check if request has Dataproc-specific toggles
        if getattr(request, 'enable_job_events', False):
            event_types.extend([
                DataprocEventType.JOB_SUBMIT,
                DataprocEventType.JOB_START,
                DataprocEventType.JOB_COMPLETE,
                DataprocEventType.JOB_ERROR,
            ])

        if getattr(request, 'enable_cluster_events', False):
            event_types.extend([
                DataprocEventType.CLUSTER_CREATE,
                DataprocEventType.CLUSTER_UPDATE,
                DataprocEventType.CLUSTER_DELETE,
            ])

        if getattr(request, 'enable_spark_events', False):
            event_types.extend([
                DataprocEventType.SPARK_APPLICATION_START,
                DataprocEventType.SPARK_STAGE_COMPLETE,
                DataprocEventType.SPARK_EXECUTOR_ADDED,
            ])

        if getattr(request, 'enable_yarn_events', False):
            event_types.extend([
                DataprocEventType.YARN_RESOURCE_MANAGER,
                DataprocEventType.YARN_APPLICATION_SUBMIT,
            ])

        if getattr(request, 'enable_hdfs_events', False):
            event_types.extend([
                DataprocEventType.HDFS_NAMENODE,
                DataprocEventType.HDFS_BLOCK_REPORT,
            ])

        if getattr(request, 'enable_autoscaler_events', False):
            event_types.extend([
                DataprocEventType.AUTOSCALER_SCALE_UP,
                DataprocEventType.AUTOSCALER_SCALE_DOWN,
            ])

        # If no specific toggles or all disabled, use default set
        if not event_types:
            logger.info("Using default Dataproc event types")
            event_types = [
                DataprocEventType.JOB_SUBMIT,
                DataprocEventType.JOB_START,
                DataprocEventType.JOB_COMPLETE,
                DataprocEventType.CLUSTER_CREATE,
                DataprocEventType.SPARK_APPLICATION_START,
                DataprocEventType.YARN_RESOURCE_MANAGER,
                DataprocEventType.HDFS_NAMENODE,
                DataprocEventType.AUTOSCALER_SCALE_UP,
            ]

        return event_types

    def _generate_for_type(
        self,
        builder: DataprocLogEntryBuilder,
        event_type: DataprocEventType,
        count: int
    ) -> List[LogEntry]:
        """
        ✅ EXISTING: Your original implementation - unchanged
        Generate logs for a specific event type.
        """
        logs = []
        for i in range(count):
            log_entry = builder.build_log_entry(event_type)
            logs.append(log_entry)

            # Log progress every 50 entries
            if (i + 1) % 50 == 0:
                logger.debug(f"Generated {i + 1}/{count} {event_type.get_display_name()} logs")

        return logs

    def _determine_output_file_name(self, request: GenerationRequest) -> str:
        """
        ✅ EXISTING: Your original implementation - unchanged
        Determine output file name.
        """
        if request.output_file_name:
            return str(Path(self.output_directory) / request.output_file_name)

        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        return str(Path(self.output_directory) / f"dataproc_audit_logs_{timestamp}.json")

    def _calculate_statistics(self, logs: List[LogEntry]) -> LogStatistics:
        """
        ✅ EXISTING: Your original implementation - unchanged
        Calculate log statistics.
        """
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
        """
        ✅ EXISTING: Your original implementation - unchanged
        Parse timestamp pattern from string.
        """
        try:
            return TimestampPattern(pattern.upper())
        except (ValueError, AttributeError):
            logger.warning(f"Invalid timestamp pattern '{pattern}', using STEADY_STREAM")
            return TimestampPattern.STEADY_STREAM
