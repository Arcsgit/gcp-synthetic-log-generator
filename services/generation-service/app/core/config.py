"""
Application configuration with environment variable support.

✅ V2: Added full config sections for Cloud Storage, Pub/Sub,
       Cloud Functions, and Networking services.
"""

from pydantic_settings import BaseSettings, SettingsConfigDict
from pathlib import Path
from typing import Optional
import logging


class Settings(BaseSettings):
    """Application settings with environment variable support."""

    # ==================== API Settings ====================
    app_name: str = "GCP Log Generator"
    version: str = "2.0.0"
    api_v1_prefix: str = "/api/v1"
    host: str = "0.0.0.0"
    port: int = 8000
    debug: bool = False

    # ==================== Rust Service Settings ====================
    rust_service_url: str = "http://localhost:8081"
    rust_service_enabled: bool = False
    rust_service_timeout: int = 30

    # ==================== Generator Settings ====================
    output_directory: str = "output"
    default_logs_per_type: int = 10
    default_error_rate: float = 0.05
    default_warning_rate: float = 0.10
    default_time_range_minutes: int = 60
    default_timestamp_pattern: str = "STEADY_STREAM"
    max_logs_per_request: int = 100_000

    # ==================== GCP Project Settings ====================
    # Used by all V2 builders to produce realistic resource names
    gcp_project_id: str = "demo-gcp-project"
    gcp_region: str = "us-central1"
    gcp_zone: str = "us-central1-a"

    # ==================== BigQuery Settings ====================
    bigquery_enabled: bool = True
    bigquery_query_jobs: bool = True
    bigquery_load_jobs: bool = True
    bigquery_extract_jobs: bool = True
    bigquery_table_reads: bool = True
    bigquery_table_changes: bool = True
    bigquery_dataset_operations: bool = True

    # ==================== Dataproc Settings ====================
    dataproc_enabled: bool = True
    dataproc_job_events: bool = True
    dataproc_cluster_events: bool = True
    dataproc_spark_events: bool = True
    dataproc_yarn_events: bool = True
    dataproc_hdfs_events: bool = True
    dataproc_autoscaler_events: bool = True

    # ==================== Pub/Sub Settings ====================
    pubsub_enabled: bool = True
    pubsub_message_publish: bool = True
    pubsub_message_ack: bool = True
    pubsub_subscription_pull: bool = True
    pubsub_subscription_create: bool = True
    pubsub_topic_create: bool = True
    pubsub_subscription_error: bool = True
    # Default message batch size used by data generator
    pubsub_default_batch_size: int = 10
    # Max messages returned in a single pull
    pubsub_max_pull_messages: int = 1000

    # ==================== Cloud Functions Settings ====================
    cloud_functions_enabled: bool = True
    cloud_functions_invoke: bool = True
    cloud_functions_complete: bool = True
    cloud_functions_error: bool = True
    cloud_functions_timeout: bool = True
    cloud_functions_cold_start: bool = True
    # Concurrency / runtime defaults used by builder
    cloud_functions_max_instances: int = 100
    cloud_functions_memory_mb: int = 256
    cloud_functions_timeout_seconds: int = 60

    # ==================== Cloud Storage Settings ====================
    cloud_storage_enabled: bool = True
    cloud_storage_object_create: bool = True
    cloud_storage_object_read: bool = True
    cloud_storage_object_delete: bool = True
    cloud_storage_bucket_create: bool = True
    cloud_storage_bucket_delete: bool = True
    cloud_storage_access_denied: bool = True
    # Default bucket location for builder
    cloud_storage_default_location: str = "US"

    # ==================== Networking Settings ====================
    networking_enabled: bool = True
    networking_vpc_flow: bool = True
    networking_firewall_rule_hit: bool = True
    networking_load_balancer_request: bool = True
    networking_vpn_tunnel_event: bool = True
    # Defaults used by VPC flow log builder
    networking_default_vpc_name: str = "default"
    networking_default_subnet: str = "default"

    # ==================== File Settings ====================
    max_file_size_mb: int = 2048
    output_format: str = "json"          # json | jsonl | csv
    pretty_print: bool = True

    # ==================== Logging Settings ====================
    log_level: str = "INFO"
    log_format: str = "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
    log_to_file: bool = False
    log_file_path: Optional[str] = "logs/app.log"

    # ==================== Performance Settings ====================
    enable_caching: bool = False
    cache_ttl_seconds: int = 300
    max_concurrent_requests: int = 10

    # ==================== Security Settings ====================
    enable_api_key: bool = False
    api_key: Optional[str] = None
    cors_origins: list = ["*"]

    # ==================== LLM Provider Settings ====================
    llm_provider: str = "openrouter"
    llm_model: str = "openrouter/elephant-alpha"
    llm_temperature: float = 0.7

    # OpenAI
    openai_api_key: Optional[str] = None
    openai_base_url: str = "https://api.openai.com/v1"

    # Ollama
    ollama_base_url: str = "http://localhost:11434"

    # Vertex AI
    vertex_project_id: Optional[str] = None
    vertex_location: str = "us-central1"
    vertex_access_token: Optional[str] = None

    openrouter_api_key: str = "#"
    openrouter_site_url: str = "http://localhost"
    openrouter_app_name: str = "GCP Synthetic Log Generator"
    openrouter_base_url: str = "https://openrouter.ai/api/v1"

    aimlapi_api_key: str = "87a7f3721434624514e3443c873bdc98"
    aimlapi_base_url: str = "https://api.aimlapi.com/v1"

    # ==================== Scenario Settings ====================
    scenario_enabled: bool = True
    max_scenario_steps: int = 20

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore"
    )

    # ─────────────────────────────────────────────────────────────────────────
    # Service config helpers
    # ─────────────────────────────────────────────────────────────────────────

    def get_service_config(self, service_type: str) -> dict:
        """
        Return the full configuration block for a specific service.

        Each block contains:
          - enabled (bool)
          - event_types (dict[event_id → enabled])
          - extras (dict with service-specific defaults)
        """
        service_type = service_type.upper()

        configs = {

            # ── BigQuery ──────────────────────────────────────────────────────
            "BIGQUERY": {
                "enabled": self.bigquery_enabled,
                "event_types": {
                    "QUERY_JOB":          self.bigquery_query_jobs,
                    "LOAD_JOB":           self.bigquery_load_jobs,
                    "EXTRACT_JOB":        self.bigquery_extract_jobs,
                    "TABLE_READ":         self.bigquery_table_reads,
                    "TABLE_CHANGE":       self.bigquery_table_changes,
                    "DATASET_OPERATION":  self.bigquery_dataset_operations,
                },
                "extras": {}
            },

            # ── Dataproc ──────────────────────────────────────────────────────
            "DATAPROC": {
                "enabled": self.dataproc_enabled,
                "event_types": {
                    "JOB_SUBMIT":         self.dataproc_job_events,
                    "JOB_STATUS_UPDATE":  self.dataproc_job_events,
                    "CLUSTER_CREATE":     self.dataproc_cluster_events,
                    "CLUSTER_DELETE":     self.dataproc_cluster_events,
                    "CLUSTER_UPDATE":     self.dataproc_cluster_events,
                    "SPARK_APPLICATION":  self.dataproc_spark_events,
                },
                "extras": {}
            },

            # ── Pub/Sub ───────────────────────────────────────────────────────
            "PUBSUB": {
                "enabled": self.pubsub_enabled,
                "event_types": {
                    "MESSAGE_PUBLISH":     self.pubsub_message_publish,
                    "MESSAGE_ACK":         self.pubsub_message_ack,
                    "SUBSCRIPTION_PULL":   self.pubsub_subscription_pull,
                    "SUBSCRIPTION_CREATE": self.pubsub_subscription_create,
                    "TOPIC_CREATE":        self.pubsub_topic_create,
                    "SUBSCRIPTION_ERROR":  self.pubsub_subscription_error,
                },
                "extras": {
                    "default_batch_size":  self.pubsub_default_batch_size,
                    "max_pull_messages":   self.pubsub_max_pull_messages,
                }
            },

            # ── Cloud Functions ───────────────────────────────────────────────
            "CLOUD_FUNCTIONS": {
                "enabled": self.cloud_functions_enabled,
                "event_types": {
                    "FUNCTION_INVOKE":    self.cloud_functions_invoke,
                    "FUNCTION_COMPLETE":  self.cloud_functions_complete,
                    "FUNCTION_ERROR":     self.cloud_functions_error,
                    "FUNCTION_TIMEOUT":   self.cloud_functions_timeout,
                    "FUNCTION_COLD_START": self.cloud_functions_cold_start,
                },
                "extras": {
                    "max_instances":      self.cloud_functions_max_instances,
                    "memory_mb":          self.cloud_functions_memory_mb,
                    "timeout_seconds":    self.cloud_functions_timeout_seconds,
                }
            },

            # ── Cloud Storage ─────────────────────────────────────────────────
            "CLOUD_STORAGE": {
                "enabled": self.cloud_storage_enabled,
                "event_types": {
                    "OBJECT_CREATE":  self.cloud_storage_object_create,
                    "OBJECT_READ":    self.cloud_storage_object_read,
                    "OBJECT_DELETE":  self.cloud_storage_object_delete,
                    "BUCKET_CREATE":  self.cloud_storage_bucket_create,
                    "BUCKET_DELETE":  self.cloud_storage_bucket_delete,
                    "ACCESS_DENIED":  self.cloud_storage_access_denied,
                },
                "extras": {
                    "default_location": self.cloud_storage_default_location,
                }
            },

            # ── Networking ────────────────────────────────────────────────────
            "NETWORKING": {
                "enabled": self.networking_enabled,
                "event_types": {
                    "VPC_FLOW":               self.networking_vpc_flow,
                    "FIREWALL_RULE_HIT":       self.networking_firewall_rule_hit,
                    "LOAD_BALANCER_REQUEST":   self.networking_load_balancer_request,
                    "VPN_TUNNEL_EVENT":        self.networking_vpn_tunnel_event,
                },
                "extras": {
                    "default_vpc_name": self.networking_default_vpc_name,
                    "default_subnet":   self.networking_default_subnet,
                }
            },
        }

        return configs.get(service_type, {"enabled": False, "event_types": {}, "extras": {}})

    def is_service_enabled(self, service_type: str) -> bool:
        """Return True if the service is enabled in config."""
        return self.get_service_config(service_type).get("enabled", False)

    def is_event_type_enabled(self, service_type: str, event_type_id: str) -> bool:
        """Return True if a specific event type is enabled for the given service."""
        config = self.get_service_config(service_type)
        return config.get("event_types", {}).get(event_type_id, False)

    def get_service_extras(self, service_type: str) -> dict:
        """Return service-specific extra configuration values."""
        return self.get_service_config(service_type).get("extras", {})

    def get_enabled_event_types(self, service_type: str) -> list[str]:
        """Return a list of enabled event type IDs for the given service."""
        config = self.get_service_config(service_type)
        return [
            event_id
            for event_id, enabled in config.get("event_types", {}).items()
            if enabled
        ]


# ── Global settings instance ──────────────────────────────────────────────────
settings = Settings()

# Ensure output directory exists
Path(settings.output_directory).mkdir(parents=True, exist_ok=True)

# Ensure log directory exists if logging to file
if settings.log_to_file and settings.log_file_path:
    log_dir = Path(settings.log_file_path).parent
    log_dir.mkdir(parents=True, exist_ok=True)
