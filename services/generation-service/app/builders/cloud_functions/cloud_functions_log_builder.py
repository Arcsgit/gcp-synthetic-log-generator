"""
Cloud Functions V2 main log builder — routes event types to builders.
"""

import random
from datetime import datetime, timedelta, timezone
from typing import List

from app.data.generators.identity_generator import IdentityGenerator
from app.data.generators.network_generator import NetworkGenerator
from app.data.generators.cloud_functions_data_generator import CloudFunctionsDataGenerator
from app.models.common.log_entry import LogEntry
from app.core.config import settings

from app.builders.cloud_functions.function_invoke_builder import FunctionInvokeBuilder
from app.builders.cloud_functions.function_complete_builder import FunctionCompleteBuilder
from app.builders.cloud_functions.function_error_builder import FunctionErrorBuilder
from app.builders.cloud_functions.function_timeout_builder import FunctionTimeoutBuilder
from app.builders.cloud_functions.function_cold_start_builder import FunctionColdStartBuilder


class CloudFunctionsLogBuilder:
    """
    High-level builder for Cloud Functions audit logs.

    Routes event_type strings to the correct per-event builder,
    injects cold starts and errors based on configurable rates,
    and returns fully populated LogEntry objects.
    """

    SUPPORTED_EVENT_TYPES = {
        "FUNCTION_INVOKE",
        "FUNCTION_COMPLETE",
        "FUNCTION_ERROR",
        "FUNCTION_TIMEOUT",
        "FUNCTION_COLD_START"
    }

    # Realistic cold start rate per trigger type
    COLD_START_RATES = {
        "HTTP":      0.08,
        "PUBSUB":    0.05,
        "STORAGE":   0.10,
        "FIRESTORE": 0.07,
        "SCHEDULER": 0.25,   # Scheduled functions scale to zero often
        "EVENTARC":  0.12
    }

    def __init__(self, project_id: str, region: str):
        self.project_id = project_id
        self.region = region

        self.identity_gen = IdentityGenerator(project_id)
        self.network_gen = NetworkGenerator()
        self.functions_gen = CloudFunctionsDataGenerator()

        _args = (project_id, region, self.identity_gen, self.network_gen, self.functions_gen)

        self._builders = {
            "FUNCTION_INVOKE":     FunctionInvokeBuilder(*_args),
            "FUNCTION_COMPLETE":   FunctionCompleteBuilder(*_args),
            "FUNCTION_ERROR":      FunctionErrorBuilder(*_args),
            "FUNCTION_TIMEOUT":    FunctionTimeoutBuilder(*_args),
            "FUNCTION_COLD_START": FunctionColdStartBuilder(*_args)
        }

    def build_logs(
        self,
        event_type: str,
        count: int,
        timestamp_pattern: str,
        time_range_minutes: int,
        error_rate: float = 0.05,
        cold_start_rate: float = 0.10
    ) -> List[LogEntry]:
        """
        Build a list of LogEntry objects for the given Cloud Functions event type.

        Args:
            event_type:          One of SUPPORTED_EVENT_TYPES
            count:               Number of log entries to generate
            timestamp_pattern:   Timestamp spread pattern
            time_range_minutes:  Time range for timestamps
            error_rate:          Fraction of invocations that fail
            cold_start_rate:     Fraction of invocations that cold start
        """
        builder = self._builders.get(event_type, self._builders["FUNCTION_INVOKE"])

        base_time = datetime.now(timezone.utc)
        logs: List[LogEntry] = []

        # Keep a stable function name per batch for correlation realism
        function_name = self.functions_gen.generate_function_name()

        for i in range(count):
            ts = base_time + timedelta(
                seconds=(i * time_range_minutes * 60) / max(count, 1)
            )

            # Determine cold start and error flags
            is_cold_start = self.functions_gen.should_cold_start(cold_start_rate)
            should_fail = (
                True
                if event_type in ("FUNCTION_ERROR", "FUNCTION_TIMEOUT")
                else self.functions_gen.should_fail(error_rate)
            )

            payload = builder.build(
                timestamp=ts,
                function_name=function_name,
                is_cold_start=is_cold_start,
                should_fail=should_fail
            )

            log_entry = LogEntry(
                timestamp=ts,
                receive_timestamp=ts + timedelta(milliseconds=random.randint(50, 300)),
                log_name=payload["logName"],
                severity=payload["severity"],
                insert_id=payload["insertId"],
                resource=payload["resource"],
                proto_payload=payload["protoPayload"],
                trace=payload.get("trace"),
                span_id=payload.get("spanId"),
                labels=payload.get("labels", {})
            )
            logs.append(log_entry)

        return logs
