from typing import Dict, List
from dataclasses import dataclass

@dataclass
class ServiceEventType:
    """Metadata for a specific event type within a GCP service."""

    event_id: str
    display_name: str
    description: str
    typical_frequency: str  # "high" | "medium" | "low"
    weight: float = 1.0     # Relative weight used by LogDistributor


@dataclass
class ServiceMetadata:
    """Complete metadata for a GCP service."""

    service_id: str
    display_name: str
    description: str
    event_types: List[ServiceEventType]
    enabled: bool = True

    def get_event_type_count(self) -> int:
        """Total number of event types registered for this service."""
        return len(self.event_types)

    def get_total_weight(self) -> float:
        """Sum of all event type weights (used for proportional distribution)."""
        return sum(et.weight for et in self.event_types)

    def get_event_type_ids(self) -> List[str]:
        """List of all event type IDs."""
        return [et.event_id for et in self.event_types]

    def get_event_type(self, event_id: str) -> ServiceEventType:
        """Look up a single event type by ID. Raises ValueError if not found."""
        for et in self.event_types:
            if et.event_id == event_id:
                return et
        raise ValueError(
            f"Event type '{event_id}' not found in service '{self.service_id}'. "
            f"Available: {self.get_event_type_ids()}"
        )


# ── BigQuery ──────────────────────────────────────────────────────────────────

BIGQUERY_SERVICE = ServiceMetadata(
    service_id="BIGQUERY",
    display_name="BigQuery",
    description="BigQuery audit logs — queries, load/extract jobs, table and dataset operations.",
    enabled=True,
    event_types=[
        ServiceEventType(
            event_id="QUERY_JOB",
            display_name="Query Job",
            description="SQL query execution via jobs.query or jobs.insert.",
            typical_frequency="high",
            weight=3.0
        ),
        ServiceEventType(
            event_id="LOAD_JOB",
            display_name="Load Job",
            description="Data loading from Cloud Storage or inline data into a table.",
            typical_frequency="medium",
            weight=2.0
        ),
        ServiceEventType(
            event_id="EXTRACT_JOB",
            display_name="Extract Job",
            description="Table export to Cloud Storage.",
            typical_frequency="low",
            weight=1.0
        ),
        ServiceEventType(
            event_id="TABLE_READ",
            display_name="Table Read",
            description="Direct table read (tabledata.list or Storage Read API).",
            typical_frequency="medium",
            weight=2.0
        ),
        ServiceEventType(
            event_id="TABLE_CHANGE",
            display_name="Table Change",
            description="DDL operations: CREATE, ALTER, DROP table.",
            typical_frequency="low",
            weight=1.0
        ),
        ServiceEventType(
            event_id="DATASET_OPERATION",
            display_name="Dataset Operation",
            description="Dataset-level operations: create, update, delete, list.",
            typical_frequency="low",
            weight=0.5
        ),
    ]
)


# ── Dataproc ──────────────────────────────────────────────────────────────────

DATAPROC_SERVICE = ServiceMetadata(
    service_id="DATAPROC",
    display_name="Dataproc",
    description="Dataproc cluster lifecycle and job execution logs.",
    enabled=True,
    event_types=[
        ServiceEventType(
            event_id="JOB_SUBMIT",
            display_name="Job Submit",
            description="Job submission to a Dataproc cluster.",
            typical_frequency="high",
            weight=3.0
        ),
        ServiceEventType(
            event_id="JOB_STATUS_UPDATE",
            display_name="Job Status Update",
            description="In-progress job state transitions (RUNNING → DONE / FAILED).",
            typical_frequency="high",
            weight=3.5
        ),
        ServiceEventType(
            event_id="CLUSTER_CREATE",
            display_name="Cluster Create",
            description="New cluster provisioning.",
            typical_frequency="low",
            weight=1.0
        ),
        ServiceEventType(
            event_id="CLUSTER_DELETE",
            display_name="Cluster Delete",
            description="Cluster teardown.",
            typical_frequency="low",
            weight=1.0
        ),
        ServiceEventType(
            event_id="CLUSTER_UPDATE",
            display_name="Cluster Update",
            description="Cluster configuration change (resize, patch).",
            typical_frequency="low",
            weight=0.5
        ),
        ServiceEventType(
            event_id="SPARK_APPLICATION",
            display_name="Spark Application",
            description="Spark driver / executor application-level logs.",
            typical_frequency="medium",
            weight=2.0
        ),
    ]
)


# ── Pub/Sub ───────────────────────────────────────────────────────────────────

PUBSUB_SERVICE = ServiceMetadata(
    service_id="PUBSUB",
    display_name="Pub/Sub",
    description="Cloud Pub/Sub messaging audit logs — publish, pull, ack, admin operations.",
    enabled=True,
    event_types=[
        ServiceEventType(
            event_id="MESSAGE_PUBLISH",
            display_name="Message Publish",
            description="Batch or single message published to a topic.",
            typical_frequency="high",
            weight=4.0
        ),
        ServiceEventType(
            event_id="MESSAGE_ACK",
            display_name="Message Acknowledge",
            description="Subscriber acknowledges one or more messages.",
            typical_frequency="high",
            weight=4.0
        ),
        ServiceEventType(
            event_id="SUBSCRIPTION_PULL",
            display_name="Subscription Pull",
            description="Subscriber issues a pull request to fetch messages.",
            typical_frequency="medium",
            weight=2.0
        ),
        ServiceEventType(
            event_id="SUBSCRIPTION_CREATE",
            display_name="Subscription Create",
            description="Admin creates a new subscription (pull or push).",
            typical_frequency="low",
            weight=0.5
        ),
        ServiceEventType(
            event_id="TOPIC_CREATE",
            display_name="Topic Create",
            description="Admin creates a new topic.",
            typical_frequency="low",
            weight=0.5
        ),
        ServiceEventType(
            event_id="SUBSCRIPTION_ERROR",
            display_name="Subscription Error",
            description="Delivery failure, nack, dead-letter, or expired ack.",
            typical_frequency="low",
            weight=1.0
        ),
    ]
)


# ── Cloud Functions ───────────────────────────────────────────────────────────

CLOUD_FUNCTIONS_SERVICE = ServiceMetadata(
    service_id="CLOUD_FUNCTIONS",
    display_name="Cloud Functions",
    description="Cloud Functions (Gen 1 and Gen 2) execution audit logs.",
    enabled=True,
    event_types=[
        ServiceEventType(
            event_id="FUNCTION_INVOKE",
            display_name="Function Invoke",
            description="HTTP or event-triggered function invocation starts.",
            typical_frequency="high",
            weight=4.0
        ),
        ServiceEventType(
            event_id="FUNCTION_COMPLETE",
            display_name="Function Complete",
            description="Function execution finishes successfully.",
            typical_frequency="high",
            weight=3.5
        ),
        ServiceEventType(
            event_id="FUNCTION_ERROR",
            display_name="Function Error",
            description="Function execution terminates with an unhandled error.",
            typical_frequency="medium",
            weight=1.5
        ),
        ServiceEventType(
            event_id="FUNCTION_TIMEOUT",
            display_name="Function Timeout",
            description="Function execution exceeds its configured timeout.",
            typical_frequency="low",
            weight=0.5
        ),
        ServiceEventType(
            event_id="FUNCTION_COLD_START",
            display_name="Cold Start",
            description="New function instance initialised from cold state.",
            typical_frequency="medium",
            weight=1.0
        ),
    ]
)


# ── Cloud Storage ─────────────────────────────────────────────────────────────

CLOUD_STORAGE_SERVICE = ServiceMetadata(
    service_id="CLOUD_STORAGE",
    display_name="Cloud Storage",
    description="Cloud Storage data-access and admin audit logs.",
    enabled=True,
    event_types=[
        ServiceEventType(
            event_id="OBJECT_CREATE",
            display_name="Object Create",
            description="Object upload, copy, compose, or rewrite.",
            typical_frequency="high",
            weight=3.0
        ),
        ServiceEventType(
            event_id="OBJECT_READ",
            display_name="Object Read",
            description="Object download or metadata read.",
            typical_frequency="high",
            weight=4.0
        ),
        ServiceEventType(
            event_id="OBJECT_DELETE",
            display_name="Object Delete",
            description="Object or object version deletion.",
            typical_frequency="medium",
            weight=1.5
        ),
        ServiceEventType(
            event_id="BUCKET_CREATE",
            display_name="Bucket Create",
            description="New bucket provisioning.",
            typical_frequency="low",
            weight=0.5
        ),
        ServiceEventType(
            event_id="BUCKET_DELETE",
            display_name="Bucket Delete",
            description="Bucket deletion.",
            typical_frequency="low",
            weight=0.5
        ),
        ServiceEventType(
            event_id="ACCESS_DENIED",
            display_name="Access Denied",
            description="IAM permission denied on object or bucket.",
            typical_frequency="medium",
            weight=1.0
        ),
    ]
)


# ── Networking ────────────────────────────────────────────────────────────────

NETWORKING_SERVICE = ServiceMetadata(
    service_id="NETWORKING",
    display_name="GCP Networking",
    description="VPC Flow Logs, Firewall Rules, Load Balancer, and VPN audit logs.",
    enabled=True,
    event_types=[
        ServiceEventType(
            event_id="VPC_FLOW",
            display_name="VPC Flow",
            description="Network flow record for a VPC subnet.",
            typical_frequency="high",
            weight=5.0
        ),
        ServiceEventType(
            event_id="FIREWALL_RULE_HIT",
            display_name="Firewall Rule Hit",
            description="Packet matched (allowed or denied) by a VPC firewall rule.",
            typical_frequency="medium",
            weight=2.0
        ),
        ServiceEventType(
            event_id="LOAD_BALANCER_REQUEST",
            display_name="Load Balancer Request",
            description="HTTP/HTTPS load balancer access log entry.",
            typical_frequency="high",
            weight=3.0
        ),
        ServiceEventType(
            event_id="VPN_TUNNEL_EVENT",
            display_name="VPN Tunnel Event",
            description="Cloud VPN tunnel state change or IKE negotiation event.",
            typical_frequency="low",
            weight=0.5
        ),
    ]
)


# ── Registry ──────────────────────────────────────────────────────────────────

class ServiceRegistry:
    """
    Central registry for all GCP services.

    All lookups go through here — no service metadata is hardcoded
    anywhere else in the codebase.
    """

    _services: Dict[str, ServiceMetadata] = {
        "BIGQUERY":        BIGQUERY_SERVICE,
        "DATAPROC":        DATAPROC_SERVICE,
        "PUBSUB":          PUBSUB_SERVICE,
        "CLOUD_FUNCTIONS": CLOUD_FUNCTIONS_SERVICE,
        "CLOUD_STORAGE":   CLOUD_STORAGE_SERVICE,
        "NETWORKING":      NETWORKING_SERVICE,
    }

    # ── Read accessors ────────────────────────────────────────────────────────

    @classmethod
    def get_service(cls, service_id: str) -> ServiceMetadata:
        """Return service metadata. Raises ValueError for unknown service IDs."""
        service = cls._services.get(service_id)
        if not service:
            raise ValueError(
                f"Unknown service: '{service_id}'. "
                f"Registered services: {list(cls._services.keys())}"
            )
        return service

    @classmethod
    def get_all_services(cls) -> List[ServiceMetadata]:
        """Return all registered services (enabled and disabled)."""
        return list(cls._services.values())

    @classmethod
    def get_enabled_services(cls) -> List[ServiceMetadata]:
        """Return only enabled services."""
        return [svc for svc in cls._services.values() if svc.enabled]

    @classmethod
    def get_enabled_service_ids(cls) -> List[str]:
        """Return IDs of all enabled services."""
        return [svc.service_id for svc in cls.get_enabled_services()]

    @classmethod
    def is_service_enabled(cls, service_id: str) -> bool:
        """Return True if the service exists and is enabled."""
        service = cls._services.get(service_id)
        return service.enabled if service else False

    # ── Event type accessors ──────────────────────────────────────────────────

    @classmethod
    def get_event_type(cls, service_id: str, event_type_id: str) -> ServiceEventType:
        """Return a specific event type. Raises ValueError if not found."""
        return cls.get_service(service_id).get_event_type(event_type_id)

    @classmethod
    def get_event_type_ids(cls, service_id: str) -> List[str]:
        """Return all event type IDs for the given service."""
        return cls.get_service(service_id).get_event_type_ids()

    @classmethod
    def get_enabled_event_types(
        cls,
        service_id: str,
        config_enabled_ids: List[str]
    ) -> List[ServiceEventType]:
        """
        Return event types that are both registered AND enabled in config.

        Args:
            service_id: e.g. "PUBSUB"
            config_enabled_ids: result of settings.get_enabled_event_types(service_id)

        Returns:
            Filtered list of ServiceEventType objects.
        """
        service = cls.get_service(service_id)
        enabled_set = set(config_enabled_ids)
        return [et for et in service.event_types if et.event_id in enabled_set]

    # ── Weight helpers ────────────────────────────────────────────────────────

    @classmethod
    def get_total_weight(cls, service_id: str) -> float:
        """Return total weight across all event types for a service."""
        return cls.get_service(service_id).get_total_weight()

    @classmethod
    def get_weight(cls, service_id: str, event_type_id: str) -> float:
        """Return the weight of a single event type."""
        return cls.get_event_type(service_id, event_type_id).weight

    # ── Summary ───────────────────────────────────────────────────────────────

    @classmethod
    def summary(cls) -> Dict[str, dict]:
        """
        Return a human-readable summary of all registered services.

        Example output:
        {
            "BIGQUERY": {
                "enabled": True,
                "event_type_count": 6,
                "total_weight": 9.5,
                "event_types": ["QUERY_JOB", "LOAD_JOB", ...]
            },
            ...
        }
        """
        return {
            svc_id: {
                "enabled":          svc.enabled,
                "event_type_count": svc.get_event_type_count(),
                "total_weight":     svc.get_total_weight(),
                "event_types":      svc.get_event_type_ids()
            }
            for svc_id, svc in cls._services.items()
        }


# ── Convenience singleton ─────────────────────────────────────────────────────
service_registry = ServiceRegistry()
