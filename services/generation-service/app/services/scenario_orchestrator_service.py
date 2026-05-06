import logging
import uuid
from datetime import datetime, timedelta
from typing import Dict, List
from collections import defaultdict

from app.models.scenario.scenario_definition import (
    ScenarioDefinition,
    ScenarioStep,
    CorrelationContext
)
from app.models.common.log_entry import LogEntry
from app.services.log_generator_service import LogGeneratorService
from app.dto.generation_request import GenerationRequest
from app.utils.json_writer import JsonWriter
from app.core.config import settings

logger = logging.getLogger(__name__)


class ScenarioOrchestratorService:
    """
    Orchestrates multi-service log generation with correlation.

    ✅ V2 ENHANCED: Uses enhanced builders by default for all scenarios
    """

    def __init__(self, output_directory: str = None):
        self.output_directory = output_directory or settings.output_directory
        self.json_writer = JsonWriter()

        # ✅ FIXED: LogGeneratorService doesn't take output_directory
        # It uses settings.output_directory internally
        self.log_generator = LogGeneratorService(
            use_enhanced_by_default=True  # ✅ Force enhanced for scenarios
        )

    def _normalize_step_log_counts(
            self,
            steps: List[ScenarioStep],
            target_total: int
    ) -> List[ScenarioStep]:
        """
        Normalize step log counts to match target total.

        ✅ FIXES: Ensures sum(step.log_count) == target_total
        """
        if not steps:
            return steps

        # Calculate current total
        current_total = sum(step.log_count for step in steps)

        if current_total == target_total:
            return steps  # Already correct

        logger.warning(f"⚠️  Step log counts don't match target:")
        logger.warning(f"   Target: {target_total}")
        logger.warning(f"   Current sum: {current_total}")
        logger.warning(f"   Difference: {target_total - current_total}")

        # Calculate proportional adjustment
        normalized_steps = []
        allocated = 0

        for i, step in enumerate(steps):
            if i == len(steps) - 1:
                # Last step gets remainder
                adjusted_count = target_total - allocated
            else:
                # Proportional allocation
                proportion = step.log_count / current_total
                adjusted_count = int(target_total * proportion)

            # Create new step with adjusted count
            normalized_step = ScenarioStep(
                step_id=step.step_id,
                service_type=step.service_type,
                event_type=step.event_type,
                log_count=adjusted_count,  # ✅ Adjusted
                depends_on=step.depends_on,
                correlation_keys=step.correlation_keys,
                error_rate=step.error_rate,
                warning_rate=step.warning_rate,
                delay_from_previous_ms=step.delay_from_previous_ms,
                metadata=step.metadata
            )

            normalized_steps.append(normalized_step)
            allocated += adjusted_count

            if adjusted_count != step.log_count:
                logger.info(f"   ✅ Adjusted {step.step_id}: {step.log_count} → {adjusted_count}")

        # Verify
        final_total = sum(s.log_count for s in normalized_steps)
        logger.info(f"✅ Normalized total: {final_total}")

        return normalized_steps

    async def execute_scenario(
            self,
            scenario: ScenarioDefinition
    ) -> Dict:
        """
        Execute a multi-service scenario and generate correlated logs.

        ✅ V2 ENHANCED: Generates enhanced logs with full audit structure
        """
        logger.info("=" * 80)
        logger.info(f"🚀 Executing multi-service scenario: {scenario.name}")
        logger.info(f"📋 Total steps: {len(scenario.steps)}")
        logger.info(f"⏱️  Time range: {scenario.time_range_minutes} minutes")
        logger.info(f"🎯 Log quality: {scenario.log_quality.upper()}")
        logger.info("=" * 80)

        start_time = datetime.now()

        # ✅ NEW: Calculate target total from scenario request
        # (This should come from the planning request, but we'll calculate from steps)
        requested_total = sum(step.log_count for step in scenario.steps)

        # ✅ NEW: Normalize step log counts
        normalized_steps = self._normalize_step_log_counts(
            scenario.steps,
            requested_total
        )

        # Sort steps by dependencies (topological sort)
        sorted_steps = self._topological_sort(normalized_steps)  # ✅ Use normalized
        logger.info(f"📊 Step execution order: {[s.step_id for s in sorted_steps]}")

        # Create global correlation context
        global_trace_id = str(uuid.uuid4())
        correlation_context = CorrelationContext(
            trace_id=global_trace_id,
            business_keys=scenario.global_settings.copy()
        )

        logger.info(f"🔗 Global trace ID: {global_trace_id}")

        # Execute steps and collect logs
        all_logs: List[LogEntry] = []
        logs_by_service: Dict[str, int] = defaultdict(int)
        step_results = {}

        for step in sorted_steps:
            logger.info(f"\n{'=' * 60}")
            logger.info(f"🔧 Executing step: {step.step_id}")
            logger.info(f"   Service: {step.service_type}")
            logger.info(f"   Event: {step.event_type}")
            logger.info(f"   Count: {step.log_count}")
            logger.info(f"   Dependencies: {step.depends_on or 'None'}")

            # Generate logs for this step
            step_logs = await self._execute_step(
                step=step,
                scenario=scenario,
                correlation=correlation_context,
                previous_results=step_results
            )

            # Update correlation context with generated IDs
            for log in step_logs:
                if hasattr(log, 'proto_payload') and isinstance(log.proto_payload, dict):
                    metadata = log.proto_payload.get('metadata', {})

                    # Extract job IDs from different services
                    if 'jobChange' in metadata:
                        job_name = metadata['jobChange'].get('job', {}).get('jobName', '')
                        if job_name:
                            correlation_context.add_service_id(step.service_type, job_name)

                    if 'jobCompletion' in metadata:
                        job_ref = metadata['jobCompletion'].get('job', {}).get('reference', {})
                        job_id = job_ref.get('jobId', '')
                        if job_id:
                            correlation_context.add_service_id(step.service_type, job_id)

            # Store step results
            step_results[step.step_id] = {
                "logs": step_logs,
                "count": len(step_logs),
                "service": step.service_type
            }

            # Aggregate
            all_logs.extend(step_logs)
            logs_by_service[step.service_type] += len(step_logs)

            logger.info(f"✅ Step completed: {len(step_logs)} logs generated")

        # Sort all logs by timestamp
        all_logs.sort(key=lambda log: log.timestamp)

        # Write combined output
        output_file = self._generate_output_filename(scenario.name)
        self.json_writer.write_to_file(all_logs, output_file)

        execution_time = int((datetime.now() - start_time).total_seconds() * 1000)

        logger.info("\n" + "=" * 80)
        logger.info(f"✅ Scenario execution completed!")
        logger.info(f"📊 Total logs: {len(all_logs)}")
        logger.info(f"📁 Output: {output_file}")
        logger.info(f"⏱️  Execution time: {execution_time}ms")
        logger.info(f"🔗 Trace ID: {global_trace_id}")
        logger.info(f"🎯 Log quality: {scenario.log_quality.upper()}")
        logger.info(f"📈 Logs by service:")
        for service, count in sorted(logs_by_service.items()):
            logger.info(f"   - {service}: {count}")

        # ✅ NEW: Show accuracy
        accuracy = (len(all_logs) / requested_total * 100) if requested_total > 0 else 100
        logger.info(f"🎯 Accuracy: {accuracy:.1f}% ({len(all_logs)}/{requested_total})")
        logger.info("=" * 80)

        return {
            "message": f"Successfully generated {len(all_logs)} enhanced logs for scenario: {scenario.name}",
            "scenario_name": scenario.name,
            "total_logs_generated": len(all_logs),
            "logs_by_service": dict(logs_by_service),
            "output_file": output_file,
            "execution_time_ms": execution_time,
            "generated_at": datetime.now(),
            "log_quality": scenario.log_quality,
            "trace_id": global_trace_id
        }

    async def _execute_step(
            self,
            step: ScenarioStep,
            scenario: ScenarioDefinition,
            correlation: CorrelationContext,
            previous_results: Dict
    ) -> List[LogEntry]:
        """
        Execute a single step and generate logs.

        ✅ V2 ENHANCED: Uses enhanced builders automatically
        """
        # Build generation request
        request = self._build_generation_request(step, scenario, correlation)

        logger.info(f"📊 Request details:")
        logger.info(f"   total_logs: {request.total_logs}")
        logger.info(f"   Service: {step.service_type}")
        logger.info(f"   Quality: {scenario.log_quality}")

        # Generate logs using unified service
        try:
            response = self.log_generator.generate_logs(request)

            # Read from the generated file
            generated_logs = self.json_writer.read_from_file(response.output_file)

            logger.info(f"✅ Generated {len(generated_logs)} enhanced logs for step {step.step_id}")

            # Inject correlation data
            enhanced_logs = self._inject_correlation(
                logs=generated_logs,
                correlation=correlation,
                step=step
            )

            return enhanced_logs

        except Exception as e:
            logger.error(f"❌ Error executing step {step.step_id}: {e}", exc_info=True)
            return []

    def _build_generation_request(
            self,
            step: ScenarioStep,
            scenario: ScenarioDefinition,
            correlation: CorrelationContext
    ) -> GenerationRequest:
        """
        Build GenerationRequest from scenario step.

        ✅ V2 ENHANCED: Uses modern mode (total_logs) by default
        """
        # ✅ Create request with total_logs (modern mode - triggers V2)
        request = GenerationRequest(
            service_type=step.service_type,
            total_logs=step.log_count,  # ✅ Modern mode
            logs_per_type=None,  # ✅ Don't set legacy mode
            event_types=None,  # Generate all event types
            error_rate=step.error_rate,
            warning_rate=step.warning_rate,
            timestamp_pattern=scenario.timestamp_pattern,
            time_range_minutes=scenario.time_range_minutes,
            output_file_name=f"temp_{step.step_id}.json",
            seed=None,

            # ✅ CRITICAL: Explicitly disable all legacy flags
            enable_query_jobs=False,
            enable_load_jobs=False,
            enable_extract_jobs=False,
            enable_table_reads=False,
            enable_table_changes=False,
            enable_dataset_operations=False,

            enable_job_events=False,
            enable_cluster_events=False,
            enable_spark_events=False,
            enable_yarn_events=False,
            enable_hdfs_events=False,
            enable_autoscaler_events=False,
        )

        logger.debug(f"Built request for {step.service_type}: total_logs={request.total_logs}")

        return request

    def _inject_correlation(
            self,
            logs: List[LogEntry],
            correlation: CorrelationContext,
            step: ScenarioStep
    ) -> List[LogEntry]:
        """
        Inject correlation IDs into logs.

        ✅ V2 ENHANCED: Preserves all enhanced fields while adding correlation
        """
        enhanced_logs = []

        for log in logs:
            # Update trace ID
            log.trace = correlation.trace_id

            # Add correlation labels
            if not log.labels:
                log.labels = {}

            # Add business keys from correlation context
            for key, value in correlation.business_keys.items():
                if isinstance(value, str):
                    log.labels[key] = value

            # Add step-specific correlation keys
            for key, value in step.correlation_keys.items():
                if value == "generated":
                    # Generate a new ID
                    log.labels[key] = str(uuid.uuid4())
                elif value == "inherited":
                    # Use from context
                    if key in correlation.business_keys:
                        log.labels[key] = str(correlation.business_keys[key])

            enhanced_logs.append(log)

        return enhanced_logs

    def _topological_sort(self, steps: List[ScenarioStep]) -> List[ScenarioStep]:
        """
        Sort steps by dependencies (topological sort).

        Args:
            steps: List of scenario steps

        Returns:
            Sorted list of steps
        """
        # Build dependency graph
        graph = {step.step_id: step for step in steps}
        in_degree = {step.step_id: len(step.depends_on) for step in steps}

        # Find steps with no dependencies
        queue = [step for step in steps if not step.depends_on]
        result = []

        while queue:
            # Process step with no dependencies
            current = queue.pop(0)
            result.append(current)

            # Reduce in-degree for dependent steps
            for step in steps:
                if current.step_id in step.depends_on:
                    in_degree[step.step_id] -= 1
                    if in_degree[step.step_id] == 0:
                        queue.append(step)

        # Check for cycles
        if len(result) != len(steps):
            logger.warning("⚠️  Circular dependencies detected, using original order")
            return steps

        return result

    def _generate_output_filename(self, scenario_name: str) -> str:
        """Generate output filename for scenario"""
        # Sanitize scenario name
        safe_name = "".join(
            c if c.isalnum() or c in (' ', '_', '-') else '_'
            for c in scenario_name
        ).strip().replace(' ', '_').lower()

        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        return f"{self.output_directory}/scenario_{safe_name}_{timestamp}.json"
