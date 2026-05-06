"""
Builder for FUNCTION_COMPLETE audit logs.
"""

import random
from datetime import datetime
from typing import Any, Dict

from app.builders.cloud_functions.base_function_builder import BaseFunctionBuilder
from app.models.gcp.cloud_functions.function_reference import FunctionReference
from app.models.gcp.cloud_functions.execution_metadata import (
    ExecutionMetrics,
    TriggerContext,
    FunctionCompleteMetadata
)


class FunctionCompleteBuilder(BaseFunctionBuilder):
    """
    Builds FUNCTION_COMPLETE audit log entries.

    Represents a successfully completed function execution with
    full metrics: duration, memory usage, CPU, instance stats.
    """

    METHOD = "google.cloud.functions.v2.FunctionService.RunFunction"
    PERMISSION = "cloudfunctions.functions.invoke"

    def build(
        self,
        timestamp: datetime,
        function_name: str,
        is_cold_start: bool = False,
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
        timeout_seconds = self.functions_gen.generate_timeout_seconds(generation)
        duration_ms = self.functions_gen.generate_execution_duration_ms(
            trigger_type=trigger_type,
            is_cold_start=is_cold_start
        )
        memory_used_mb = self.functions_gen.generate_memory_used_mb(memory_mb)
        execution_id = self.functions_gen.generate_execution_id()
        instance_id = self.functions_gen.generate_instance_id()
        cpu = self.functions_gen.generate_cpu()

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
            duration_ms=duration_ms,
            memory_limit_mb=memory_mb,
            memory_used_mb=memory_used_mb,
            cpu_allocation=cpu,
            instance_id=instance_id,
            cold_start=is_cold_start,
            concurrency=random.randint(1, 10)
        )

        trigger = TriggerContext(
            trigger_type=trigger_type,
            trigger_metadata=trigger_meta
        )

        log_lines = self.functions_gen.generate_log_output_lines(runtime, function_name)

        complete_meta = FunctionCompleteMetadata(
            function_ref=function_ref,
            execution=execution,
            trigger=trigger,
            exit_code=0,
            log_lines=log_lines
        )

        status = self._ok_status()
        severity = "INFO"

        response_dict = {
            "@type": "type.googleapis.com/google.cloud.functions.v2.RunFunctionResponse",
            "executionId": execution_id,
            "status": "OK",
            "result": "ok",
            "executionDurationMs": duration_ms,
            "memoryUsedMb": memory_used_mb,
            "instanceId": instance_id
        }

        metadata = {
            "@type": "type.googleapis.com/google.cloud.functions.v2.FunctionAuditMetadata",
            "functionComplete": {
                **complete_meta.dict(),
                "billedDurationMs": max(100, round(duration_ms / 100) * 100),
                "functionBilledGbMs": round(
                    (memory_mb / 1024) * (duration_ms / 1000), 6
                )
            }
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
            request={"name": resource_name, "executionId": execution_id},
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
                "execution_id":       execution_id,
                "trigger_type":       trigger_type,
                "runtime":            runtime,
                "billed_duration_ms": str(max(100, round(duration_ms / 100) * 100))
            }
        )
