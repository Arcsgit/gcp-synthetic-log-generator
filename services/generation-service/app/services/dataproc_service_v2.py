"""
Enhanced DataProc log generator service using new builder.

Drop-in replacement for dataproc_service.py with richer logs.
"""

import logging
from typing import List
from datetime import datetime

from app.services.base_generator_service import BaseGeneratorService
from app.builders.dataproc_adapter import DataProcBuilderAdapter
from app.models.common.log_entry import LogEntry
from app.models.enums.dataproc_event_type import DataprocEventType
from app.models.enums.timestamp_pattern import TimestampPattern
from app.dto.generation_request import GenerationRequest
from app.dto.generation_response import GenerationResponse, LogStatistics
from app.utils.json_writer import JsonWriter
from app.utils.log_distributor import LogDistributor

logger = logging.getLogger(__name__)


class DataprocGeneratorServiceV2(BaseGeneratorService):
    """
    Enhanced service for generating DataProc audit logs.

    Uses new builder with full GCP audit log structure.
    100% backward compatible with existing API.
    """

    def __init__(self, output_directory: str = "./output"):
        """
        Initialize enhanced DataProc generator service.

        Args:
            output_directory: Directory to save generated logs
        """
        super().__init__(service_id="DATAPROC", output_directory=output_directory)
        self.json_writer = JsonWriter()
        logger.info("✨ DataprocGeneratorServiceV2 initialized (Enhanced Logs)")

    def generate_logs(self, request: GenerationRequest) -> GenerationResponse:
        """
        Generate DataProc audit logs with enhanced realism.

        ✅ 100% backward compatible with old API
        ✅ Produces logs with full audit structure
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
            getattr(request, 'enable_job_events', False),
            getattr(request, 'enable_cluster_events', False),
            getattr(request, 'enable_spark_events', False),
            getattr(request, 'enable_yarn_events', False),
            getattr(request, 'enable_hdfs_events', False),
            getattr(request, 'enable_autoscaler_events', False),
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
        logger.info("🚀 Generating DataProc logs (MODERN MODE - ENHANCED)")

        total_logs = request.get_effective_total_logs("DATAPROC")
        logger.info(f"📊 Target total logs: {total_logs}")

        # Get distribution
        distribution = LogDistributor.distribute_logs(
            service_id="DATAPROC",
            total_logs=total_logs,
            event_type_filter=request.event_types
        )

        # Create adapter
        adapter = DataProcBuilderAdapter(
            project_id=getattr(request, 'project_id', 'my-gcp-project'),
            region=getattr(request, 'region', 'us-central1'),
            seed=request.seed
        )

        # Generate logs
        all_logs: List[LogEntry] = []

        event_type_map = {
            # Job events
            "JOB_SUBMIT": DataprocEventType.JOB_SUBMIT,
            "JOB_SETUP": DataprocEventType.JOB_SETUP,
            "JOB_START": DataprocEventType.JOB_START,
            "JOB_RUNNING": DataprocEventType.JOB_RUNNING,
            "JOB_COMPLETE": DataprocEventType.JOB_COMPLETE,
            "JOB_CANCEL": DataprocEventType.JOB_CANCEL,
            "JOB_ERROR": DataprocEventType.JOB_ERROR,
            "JOB_DELETE": DataprocEventType.JOB_DELETE,

            # Cluster events
            "CLUSTER_CREATE": DataprocEventType.CLUSTER_CREATE,
            "CLUSTER_UPDATE": DataprocEventType.CLUSTER_UPDATE,
            "CLUSTER_DELETE": DataprocEventType.CLUSTER_DELETE,
            "CLUSTER_START": DataprocEventType.CLUSTER_START,
            "CLUSTER_STOP": DataprocEventType.CLUSTER_STOP,
            "CLUSTER_DIAGNOSE": DataprocEventType.CLUSTER_DIAGNOSE,
            "CLUSTER_REPAIR": DataprocEventType.CLUSTER_REPAIR,

            # Spark events
            "SPARK_APPLICATION_START": DataprocEventType.SPARK_APPLICATION_START,
            "SPARK_STAGE_START": DataprocEventType.SPARK_STAGE_START,
            "SPARK_STAGE_COMPLETE": DataprocEventType.SPARK_STAGE_COMPLETE,
            "SPARK_TASK_START": DataprocEventType.SPARK_TASK_START,
            "SPARK_TASK_COMPLETE": DataprocEventType.SPARK_TASK_COMPLETE,
            "SPARK_EXECUTOR_ADDED": DataprocEventType.SPARK_EXECUTOR_ADDED,
            "SPARK_EXECUTOR_REMOVED": DataprocEventType.SPARK_EXECUTOR_REMOVED,
            "SPARK_SQL_QUERY": DataprocEventType.SPARK_SQL_QUERY,

            # YARN events
            "YARN_RESOURCE_MANAGER": DataprocEventType.YARN_RESOURCE_MANAGER,
            "YARN_NODE_MANAGER": DataprocEventType.YARN_NODE_MANAGER,
            "YARN_CONTAINER_ALLOCATED": DataprocEventType.YARN_CONTAINER_ALLOCATED,
            "YARN_CONTAINER_RELEASED": DataprocEventType.YARN_CONTAINER_RELEASED,
            "YARN_APPLICATION_SUBMIT": DataprocEventType.YARN_APPLICATION_SUBMIT,

            # HDFS events
            "HDFS_NAMENODE": DataprocEventType.HDFS_NAMENODE,
            "HDFS_DATANODE": DataprocEventType.HDFS_DATANODE,
            "HDFS_BLOCK_REPORT": DataprocEventType.HDFS_BLOCK_REPORT,
            "HDFS_FILE_CREATE": DataprocEventType.HDFS_FILE_CREATE,
            "HDFS_FILE_DELETE": DataprocEventType.HDFS_FILE_DELETE,

            # Autoscaler events
            "AUTOSCALER_SCALE_UP": DataprocEventType.AUTOSCALER_SCALE_UP,
            "AUTOSCALER_SCALE_DOWN": DataprocEventType.AUTOSCALER_SCALE_DOWN,
            "AUTOSCALER_POLICY_UPDATE": DataprocEventType.AUTOSCALER_POLICY_UPDATE,

            # Batch & workflow events
            "BATCH_CREATE": DataprocEventType.BATCH_CREATE,
            "BATCH_DELETE": DataprocEventType.BATCH_DELETE,
            "WORKFLOW_INSTANTIATE": DataprocEventType.WORKFLOW_INSTANTIATE,
            "WORKFLOW_COMPLETE": DataprocEventType.WORKFLOW_COMPLETE,

            # Session events
            "SESSION_CREATE": DataprocEventType.SESSION_CREATE,
            "SESSION_DELETE": DataprocEventType.SESSION_DELETE,
            "SESSION_TERMINATE": DataprocEventType.SESSION_TERMINATE,

            # Node group events
            "NODE_GROUP_CREATE": DataprocEventType.NODE_GROUP_CREATE,
            "NODE_GROUP_RESIZE": DataprocEventType.NODE_GROUP_RESIZE,
            "NODE_GROUP_REPAIR": DataprocEventType.NODE_GROUP_REPAIR,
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

        # Sort and save
        all_logs.sort(key=lambda log: log.timestamp)

        output_file = self._determine_output_file_name(request)
        self.json_writer.write_to_file(all_logs, output_file)

        statistics = self._calculate_statistics(all_logs)
        execution_time = (datetime.now() - start_time).total_seconds()

        logger.info("=" * 80)
        logger.info(f"✅ Successfully generated {len(all_logs)} ENHANCED DataProc logs")
        logger.info(f"📁 Output file: {output_file}")
        logger.info(f"⏱️  Execution time: {execution_time:.2f}s")
        logger.info("=" * 80)

        return GenerationResponse(
            message=f"Successfully generated {len(all_logs)} enhanced DataProc logs",
            service_type="DATAPROC",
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
        logger.info("🚀 Generating DataProc logs (LEGACY MODE - ENHANCED)")
        logger.info(f"📊 Logs per type: {request.logs_per_type}")

        adapter = DataProcBuilderAdapter(
            project_id=getattr(request, 'project_id', 'my-gcp-project'),
            region=getattr(request, 'region', 'us-central1'),
            seed=request.seed
        )

        all_logs: List[LogEntry] = []

        if getattr(request, 'enable_job_events', True):
            logger.info(f"📝 Generating {request.logs_per_type} Job Event logs...")
            all_logs.extend(
                self._generate_logs_for_type(
                    adapter,
                    DataprocEventType.JOB_SUBMIT,
                    request.logs_per_type
                )
            )

            # Cluster events
        if getattr(request, 'enable_cluster_events', True):
            logger.info(f"📝 Generating {request.logs_per_type} Cluster Event logs...")
            all_logs.extend(
                self._generate_logs_for_type(
                    adapter,
                    DataprocEventType.CLUSTER_CREATE,
                    request.logs_per_type
                )
            )

            # Spark events
        if getattr(request, 'enable_spark_events', True):
            logger.info(f"📝 Generating {request.logs_per_type} Spark Event logs...")
            all_logs.extend(
                self._generate_logs_for_type(
                    adapter,
                    DataprocEventType.SPARK_APPLICATION_START,
                    request.logs_per_type
                )
            )

            # YARN events
        if getattr(request, 'enable_yarn_events', True):
            logger.info(f"📝 Generating {request.logs_per_type} YARN Event logs...")
            all_logs.extend(
                self._generate_logs_for_type(
                    adapter,
                    DataprocEventType.YARN_APPLICATION_SUBMIT,
                    request.logs_per_type
                )
            )

            # HDFS events
        if getattr(request, 'enable_hdfs_events', True):
            logger.info(f"📝 Generating {request.logs_per_type} HDFS Event logs...")
            all_logs.extend(
                self._generate_logs_for_type(
                    adapter,
                    DataprocEventType.HDFS_FILE_CREATE,
                    request.logs_per_type
                )
            )

            # Autoscaler events
        if getattr(request, 'enable_autoscaler_events', True):
            logger.info(f"📝 Generating {request.logs_per_type} Autoscaler Event logs...")
            all_logs.extend(
                self._generate_logs_for_type(
                    adapter,
                    DataprocEventType.AUTOSCALER_SCALE_UP,
                    request.logs_per_type
                )
            )

        # Sort and save
        all_logs.sort(key=lambda log: log.timestamp)

        output_file = self._determine_output_file_name(request)
        self.json_writer.write_to_file(all_logs, output_file)

        statistics = self._calculate_statistics(all_logs)
        execution_time = (datetime.now() - start_time).total_seconds()

        logger.info("=" * 80)
        logger.info(f"✅ Successfully generated {len(all_logs)} enhanced logs")
        logger.info(f"📁 Output file: {output_file}")
        logger.info(f"⏱️  Execution time: {execution_time:.2f}s")
        logger.info("=" * 80)

        return GenerationResponse(
            message="Successfully generated enhanced DataProc logs",
            service_type="DATAPROC",
            total_logs_generated=len(all_logs),
            output_file=output_file,
            statistics=statistics,
            generated_at=datetime.now(),
            execution_time_ms=int(execution_time * 1000)
        )

    def _generate_logs_for_type(
            self,
            adapter: DataProcBuilderAdapter,
            event_type: DataprocEventType,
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
        return f"{self.output_directory}/dataproc_enhanced_logs_{timestamp}.json"

    def _calculate_statistics(self, logs: List[LogEntry]) -> LogStatistics:
        """Calculate log statistics"""
        if not logs:
            return LogStatistics(
                info_count=0, warning_count=0, error_count=0,
                info_percentage=0.0, warning_percentage=0.0, error_percentage=0.0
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
        """Required by BaseGeneratorService"""
        event_type_map = {
            # Job events
            "JOB_SUBMIT": DataprocEventType.JOB_SUBMIT,
            "JOB_SETUP": DataprocEventType.JOB_SETUP,
            "JOB_START": DataprocEventType.JOB_START,
            "JOB_RUNNING": DataprocEventType.JOB_RUNNING,
            "JOB_COMPLETE": DataprocEventType.JOB_COMPLETE,
            "JOB_CANCEL": DataprocEventType.JOB_CANCEL,
            "JOB_ERROR": DataprocEventType.JOB_ERROR,
            "JOB_DELETE": DataprocEventType.JOB_DELETE,

            # Cluster events
            "CLUSTER_CREATE": DataprocEventType.CLUSTER_CREATE,
            "CLUSTER_UPDATE": DataprocEventType.CLUSTER_UPDATE,
            "CLUSTER_DELETE": DataprocEventType.CLUSTER_DELETE,
            "CLUSTER_START": DataprocEventType.CLUSTER_START,
            "CLUSTER_STOP": DataprocEventType.CLUSTER_STOP,
            "CLUSTER_DIAGNOSE": DataprocEventType.CLUSTER_DIAGNOSE,
            "CLUSTER_REPAIR": DataprocEventType.CLUSTER_REPAIR,

            # Spark events
            "SPARK_APPLICATION_START": DataprocEventType.SPARK_APPLICATION_START,
            "SPARK_STAGE_START": DataprocEventType.SPARK_STAGE_START,
            "SPARK_STAGE_COMPLETE": DataprocEventType.SPARK_STAGE_COMPLETE,
            "SPARK_TASK_START": DataprocEventType.SPARK_TASK_START,
            "SPARK_TASK_COMPLETE": DataprocEventType.SPARK_TASK_COMPLETE,
            "SPARK_EXECUTOR_ADDED": DataprocEventType.SPARK_EXECUTOR_ADDED,
            "SPARK_EXECUTOR_REMOVED": DataprocEventType.SPARK_EXECUTOR_REMOVED,
            "SPARK_SQL_QUERY": DataprocEventType.SPARK_SQL_QUERY,

            # YARN events
            "YARN_RESOURCE_MANAGER": DataprocEventType.YARN_RESOURCE_MANAGER,
            "YARN_NODE_MANAGER": DataprocEventType.YARN_NODE_MANAGER,
            "YARN_CONTAINER_ALLOCATED": DataprocEventType.YARN_CONTAINER_ALLOCATED,
            "YARN_CONTAINER_RELEASED": DataprocEventType.YARN_CONTAINER_RELEASED,
            "YARN_APPLICATION_SUBMIT": DataprocEventType.YARN_APPLICATION_SUBMIT,

            # HDFS events
            "HDFS_NAMENODE": DataprocEventType.HDFS_NAMENODE,
            "HDFS_DATANODE": DataprocEventType.HDFS_DATANODE,
            "HDFS_BLOCK_REPORT": DataprocEventType.HDFS_BLOCK_REPORT,
            "HDFS_FILE_CREATE": DataprocEventType.HDFS_FILE_CREATE,
            "HDFS_FILE_DELETE": DataprocEventType.HDFS_FILE_DELETE,

            # Autoscaler events
            "AUTOSCALER_SCALE_UP": DataprocEventType.AUTOSCALER_SCALE_UP,
            "AUTOSCALER_SCALE_DOWN": DataprocEventType.AUTOSCALER_SCALE_DOWN,
            "AUTOSCALER_POLICY_UPDATE": DataprocEventType.AUTOSCALER_POLICY_UPDATE,

            # Batch & workflow events
            "BATCH_CREATE": DataprocEventType.BATCH_CREATE,
            "BATCH_DELETE": DataprocEventType.BATCH_DELETE,
            "WORKFLOW_INSTANTIATE": DataprocEventType.WORKFLOW_INSTANTIATE,
            "WORKFLOW_COMPLETE": DataprocEventType.WORKFLOW_COMPLETE,

            # Session events
            "SESSION_CREATE": DataprocEventType.SESSION_CREATE,
            "SESSION_DELETE": DataprocEventType.SESSION_DELETE,
            "SESSION_TERMINATE": DataprocEventType.SESSION_TERMINATE,

            # Node group events
            "NODE_GROUP_CREATE": DataprocEventType.NODE_GROUP_CREATE,
            "NODE_GROUP_RESIZE": DataprocEventType.NODE_GROUP_RESIZE,
            "NODE_GROUP_REPAIR": DataprocEventType.NODE_GROUP_REPAIR,
        }

        event_enum = event_type_map.get(event_type)
        if not event_enum:
            logger.warning(f"⚠️  Unknown event type: {event_type}")
            return []

        adapter = DataProcBuilderAdapter(
            project_id=getattr(request, 'project_id', 'my-gcp-project'),
            region=getattr(request, 'region', 'us-central1'),
            seed=request.seed
        )

        return self._generate_logs_for_type(adapter, event_enum, count)
