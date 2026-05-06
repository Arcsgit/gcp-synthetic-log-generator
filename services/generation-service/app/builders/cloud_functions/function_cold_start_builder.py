"""
Builder for FUNCTION_COLD_START audit logs.
"""

import random
from datetime import datetime
from typing import Any, Dict

from app.builders.cloud_functions.base_function_builder import BaseFunctionBuilder
from app.models.gcp.cloud_functions.function_reference import FunctionReference
from app.models.gcp.cloud_functions.execution_metadata import (
    ExecutionMetrics,
    TriggerContext,
    FunctionColdStartMetadata
)


class FunctionColdStartBuilder(BaseFunctionBuilder):
    """
    Builds FUNCTION_COLD_START audit log entries.

    Includes full cold start analysis: init duration, cause,
    instance count snapshot at time of cold start, and runtime
    initialisation overhead breakdown.
    """

    METHOD = "google.cloud.functions.v2.FunctionService.InvokeFunction"
    PERMISSION = "cloudfunctions.functions.invoke"

    def build(
        self,
        timestamp: datetime,
        function_name: str,
        is_cold_start: bool = True,
        should_fail: bool = False,
        **kwargs: Any
    ) -> Dict[str, Any]:

        principal = self._principal()
        caller_ip = self._caller_ip()
        user_agent = self._user_agent()
        insert_id = self._insert_id()
        trace_id = self._trace_id()
        span_id = self._span_id()

        resource_name = self._function_resource(function_name)
        runtime = self.functions_gen.generate_runtime()
        trigger_type = self.functions_gen.generate_trigger_type()
        trigger_meta = self.functions_gen.generate_trigger_metadata(trigger_type)
        generation = 2

        memory_mb = self.functions_gen.generate_memory_mb(generation)
        cpu = self.functions_gen.generate_cpu()
        execution_id = self.functions_gen.generate_execution_id()
        instance_id = self.functions_gen.generate_instance_id()
        cold_start_cause = self.functions_gen.generate_cold_start_cause()
        instance_counts = self.functions_gen.generate_instance_count()

        # Cold start init time: 200ms – 8000ms
        init_duration_ms = random.randint(200, 8_000)

        # Total duration = init + actual execution
        actual_exec_ms = self.functions_gen.generate_execution_duration_ms(
            trigger_type=trigger_type,
            is_cold_start=False
        )
        total_duration_ms = init_duration_ms + actual_exec_ms

        memory_used_mb = self.functions_gen.generate_memory_used_mb(memory_mb)

        function_ref = FunctionReference(
            project_id=self.project_id,
            region=self.region,
            function_name=function_name,
            full_name=resource_name,
            generation=generation,
            runtime=runtime,
            trigger_type=trigger_type
        )

        execution = ExecutionMetrics(
            execution_id=execution_id,
            duration_ms=total_duration_ms,
            memory_limit_mb=memory_mb,
            memory_used_mb=memory_used_mb,
            cpu_allocation=cpu,
            instance_id=instance_id,
            cold_start=True,
            cold_start_duration_ms=init_duration_ms,
            concurrency=1
        )

        trigger = TriggerContext(
            trigger_type=trigger_type,
            trigger_metadata=trigger_meta
        )

        cold_start_meta = FunctionColdStartMetadata(
            function_ref=function_ref,
            execution=execution,
            trigger=trigger,
            cold_start_cause=cold_start_cause,
            init_duration_ms=init_duration_ms,
            instance_counts=instance_counts
        )

        status = self._ok_status()
        severity = "WARNING"  # Cold starts are noteworthy but not errors

        # Breakdown of init time
        download_ms = random.randint(10, min(200, init_duration_ms // 4))
        runtime_init_ms = random.randint(50, min(500, init_duration_ms // 2))
        user_init_ms = init_duration_ms - download_ms - runtime_init_ms

        metadata = {
            "@type": "type.googleapis.com/google.cloud.functions.v2.FunctionAuditMetadata",
            "functionColdStart": {
                **cold_start_meta.dict(),
                "initBreakdown": {
                    "imageDownloadMs":    download_ms,
                    "runtimeInitMs":      runtime_init_ms,
                    "userCodeInitMs":     max(0, user_init_ms),
                    "totalInitMs":        init_duration_ms
                },
                "runtimeInfo": self.functions_gen.get_runtime_info(runtime)
            }
        }

        response_dict = {
            "@type": "type.googleapis.com/google.cloud.functions.v2.InvokeFunctionResponse",
            "executionId": execution_id,
            "result": "ok",
            "coldStart": True,
            "initDurationMs": init_duration_ms
        }

        proto_payload = self._build_proto_payload(
            method_name=self.METHOD,
            resource_name=resource_name,
            permission=self.PERMISSION,
            principal_email=principal,
            caller_ip=caller_ip,
            user_agent=user_agent,
            timestamp=timestamp,
            status=status,
            request={
                "name": resource_name,
                "coldStart": True,
                "cause": cold_start_cause
            },
            response=response_dict,
            metadata=metadata
        )

        return self._build_log_entry(
            log_name_suffix=self.LOG_NAME_DATA,
            resource_type="cloud_function",
            resource_labels={
                "project_id":    self.project_id,
                "function_name": function_name,
                "region":        self.region
            },
            timestamp=timestamp,
            severity=severity,
            insert_id=insert_id,
            proto_payload=proto_payload,
            trace_id=trace_id,
            span_id=span_id,
            labels={
                "execution_id":    execution_id,
                "cold_start":      "true",
                "init_ms":         str(init_duration_ms),
                "trigger_type":    trigger_type,
                "runtime":         runtime,
                "cold_start_cause": cold_start_cause[:50]
            }
        )
