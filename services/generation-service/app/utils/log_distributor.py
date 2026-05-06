"""
Smart log distribution algorithm that works for any service.
Distributes total log count across event types based on weights.
"""

import logging
from typing import Dict, List, Tuple
from app.core.service_registry import ServiceMetadata, service_registry

logger = logging.getLogger(__name__)


class LogDistributor:
    """Distributes logs across event types intelligently"""

    @staticmethod
    def distribute_logs(
            service_id: str,
            total_logs: int,
            event_type_filter: List[str] = None
    ) -> Dict[str, int]:
        """
        Distribute total logs across event types based on weights.

        Args:
            service_id: Service identifier (e.g., "BIGQUERY")
            total_logs: Total number of logs to generate
            event_type_filter: Optional list of event types to include

        Returns:
            Dictionary mapping event_type_id to log count

        Example:
            distribute_logs("BIGQUERY", 1000)
            # Returns: {
            #   "QUERY_JOB": 316,
            #   "LOAD_JOB": 210,
            #   "EXTRACT_JOB": 105,
            #   "TABLE_READ": 210,
            #   "TABLE_CHANGE": 105,
            #   "DATASET_OPERATION": 54
            # }
        """
        service = service_registry.get_service(service_id)

        # Filter event types if specified
        event_types = service.event_types
        if event_type_filter:
            event_types = [et for et in event_types if et.event_id in event_type_filter]

        if not event_types:
            raise ValueError(f"No event types available for service {service_id}")

        # Calculate total weight
        total_weight = sum(et.weight for et in event_types)

        # Distribute logs proportionally
        distribution = {}
        allocated = 0

        for i, event_type in enumerate(event_types):
            if i == len(event_types) - 1:
                # Last event type gets remainder to ensure exact count
                count = total_logs - allocated
            else:
                # Proportional allocation
                proportion = event_type.weight / total_weight
                count = int(total_logs * proportion)

            distribution[event_type.event_id] = count
            allocated += count

        logger.debug(f"📊 Log distribution for {service_id} ({total_logs} total):")
        for event_id, count in distribution.items():
            percentage = (count / total_logs * 100) if total_logs > 0 else 0
            logger.debug(f"   {event_id}: {count} ({percentage:.1f}%)")

        return distribution

    @staticmethod
    def calculate_logs_per_type(
            service_id: str,
            logs_per_type: int,
            event_type_filter: List[str] = None
    ) -> Dict[str, int]:
        """
        Calculate total logs when given logs_per_type (backward compatibility).

        Args:
            service_id: Service identifier
            logs_per_type: Logs per event type (old parameter)
            event_type_filter: Optional event type filter

        Returns:
            Dictionary mapping event_type_id to log count
        """
        service = service_registry.get_service(service_id)

        event_types = service.event_types
        if event_type_filter:
            event_types = [et for et in event_types if et.event_id in event_type_filter]

        # Simply multiply by number of event types
        total_logs = logs_per_type * len(event_types)

        return LogDistributor.distribute_logs(
            service_id=service_id,
            total_logs=total_logs,
            event_type_filter=event_type_filter
        )
