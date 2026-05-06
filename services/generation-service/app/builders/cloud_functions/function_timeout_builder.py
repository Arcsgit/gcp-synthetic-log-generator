"""
Builder for FUNCTION_TIMEOUT audit logs.
"""

import random
from datetime import datetime
from typing import Any, Dict

from app.builders.cloud_functions.base_function_builder import BaseFunctionBuilder
from app.models.gcp.cloud_functions.function_reference import FunctionReference
from app.models.gcp.cloud_functions.execution_metadata import (
    ExecutionMetrics,
    TriggerContext,
    FunctionTimeoutMetadata
)


class FunctionTimeoutBuilder(BaseFunctionBuilder):
    """
    Builds FUNCTION_TIMEOUT audit log entries.

    Generates entries where the function ran past its timeout with
    realistic metrics showing duration > timeout threshold.
    """

    METHOD = "google.cloud.functions.v2.FunctionService.RunFunction"
    PERMISSION = "cloudfunctions.functions.invoke"

    def build(
        self,
        timestamp: datetime,
        function_name: str,
        is_cold_start: bool = False,
        should_fail: bool = True,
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

        # Duration MUST exceed timeout
        duration_ms = self.functions_gen.generate_execution_duration_ms(
            trigger_type=trigger_type,
            is_timeout=True,
            timeout_seconds=timeout_seconds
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
            concurrency=1
        )

        trigger = TriggerContext(
            trigger_type=trigger_type,
            trigger_metadata=trigger_meta
        )

        timeout_meta = FunctionTimeoutMetadata(
            function_ref=function_ref,
            execution=execution,
            trigger=trigger,
            timeout_seconds=timeout_seconds
        )

        error = self.functions_gen.generate_error(
            error_type="TIMEOUT",
            timeout_seconds=timeout_seconds
        )

        status = self._error_status(4, f"DEADLINE_EXCEEDED: {error['message']}")
        severity = "ERROR"

        response_dict = {
            "@type": "type.googleapis.com/google.cloud.functions.v2.RunFunctionResponse",
            "executionId": execution_id,
            "status": "TIMEOUT",
            "error": error,
            "actualDurationMs": duration_ms,
            "configuredTimeoutSeconds": timeout_seconds
        }

        metadata = {
            "@type": "type.googleapis.com/google.cloud.functions.v2.FunctionAuditMetadata",
            "functionTimeout": {
                **timeout_meta.dict(),
                "exceededByMs": duration_ms - (timeout_seconds * 1000),
                "triggerType": trigger_type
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
                "execution_id":        execution_id,
                "trigger_type":        trigger_type,
                "runtime":             runtime,
                "timeout_seconds":     str(timeout_seconds),
                "exceeded_by_ms":      str(duration_ms - timeout_seconds * 1000)
            }
        )
