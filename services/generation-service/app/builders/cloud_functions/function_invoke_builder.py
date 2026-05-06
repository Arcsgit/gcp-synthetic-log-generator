"""
Builder for FUNCTION_INVOKE audit logs.
"""

import random
from datetime import datetime
from typing import Any, Dict, Optional

from app.builders.cloud_functions.base_function_builder import BaseFunctionBuilder
from app.models.gcp.cloud_functions.function_reference import FunctionReference
from app.models.gcp.cloud_functions.execution_metadata import (
    ExecutionMetrics,
    TriggerContext,
    FunctionInvokeMetadata
)


class FunctionInvokeBuilder(BaseFunctionBuilder):
    """
    Builds FUNCTION_INVOKE audit log entries.

    Covers HTTP, Pub/Sub, Storage, Firestore, Scheduler, and Eventarc triggers.
    Includes full execution metrics, trigger metadata, cold start detection,
    and realistic log output lines.
    """

    METHOD = "google.cloud.functions.v2.FunctionService.InvokeFunction"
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
        concurrency = self.functions_gen.generate_concurrency()

        cold_start_duration_ms = None
        if is_cold_start:
            cold_start_duration_ms = random.randint(200, 8_000)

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
            cold_start_duration_ms=cold_start_duration_ms,
            concurrency=concurrency
        )

        trigger = TriggerContext(
            trigger_type=trigger_type,
            trigger_metadata=trigger_meta
        )

        log_lines = self.functions_gen.generate_log_output_lines(runtime, function_name)

        invoke_meta = FunctionInvokeMetadata(
            function_ref=function_ref,
            execution=execution,
            trigger=trigger,
            log_lines=log_lines
        )

        if should_fail:
            status = self._error_status(7, "PERMISSION_DENIED: Caller lacks invoke permission.")
            severity = "ERROR"
        else:
            status = self._ok_status()
            severity = "INFO"

        request_dict = {
            "name": resource_name,
            "data": f"<trigger-payload-{trigger_type.lower()}>",
            "gcfContext": {
                "eventId": execution_id,
                "timestamp": self._fmt(timestamp),
                "eventType": trigger_meta.get(
                    "eventType", f"google.cloud.functions.{trigger_type.lower()}.v1"
                ),
                "resource": trigger_meta
            }
        }

        response_dict = {
            "@type": "type.googleapis.com/google.cloud.functions.v2.InvokeFunctionResponse",
            "executionId": execution_id,
            "result": "ok" if not should_fail else "error"
        }

        metadata = {
            "@type": "type.googleapis.com/google.cloud.functions.v2.FunctionAuditMetadata",
            "functionInvoke": {
                **invoke_meta.dict(),
                "labels": {
                    "execution_id": execution_id,
                    "instance_id": instance_id,
                    "trigger_type": trigger_type
                }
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
            request=request_dict,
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
                "execution_id":  execution_id,
                "trigger_type":  trigger_type,
                "runtime":       runtime,
                "cold_start":    str(is_cold_start).lower()
            }
        )
