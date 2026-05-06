"""
Cloud Functions data generator for realistic function names,
runtimes, trigger types, execution metadata, and error scenarios.
"""

import random
import uuid
from typing import Optional, Dict, Any, List
from datetime import datetime


class CloudFunctionsDataGenerator:
    """
    Generates realistic Cloud Functions data for synthetic audit log generation.
    Covers Gen 1 and Gen 2 functions, all trigger types, runtimes,
    execution metrics, cold start scenarios, and error conditions.
    """

    # ── Function naming ───────────────────────────────────────────────────────
    FUNCTION_DOMAINS = [
        "process-orders", "validate-payments", "send-notifications",
        "transform-data", "aggregate-metrics", "sync-inventory",
        "handle-webhooks", "resize-images", "generate-reports",
        "cleanup-storage", "index-documents", "score-predictions",
        "audit-events", "enrich-clickstream", "route-messages",
        "archive-logs", "refresh-cache", "verify-identity",
        "compute-recommendations", "trigger-pipeline"
    ]

    FUNCTION_ENVS = ["prod", "staging", "dev", "test"]

    # ── Runtimes ──────────────────────────────────────────────────────────────
    RUNTIMES = {
        "python311":    {"language": "Python",     "version": "3.11"},
        "python310":    {"language": "Python",     "version": "3.10"},
        "python39":     {"language": "Python",     "version": "3.9"},
        "nodejs20":     {"language": "Node.js",    "version": "20"},
        "nodejs18":     {"language": "Node.js",    "version": "18"},
        "nodejs16":     {"language": "Node.js",    "version": "16"},
        "go122":        {"language": "Go",         "version": "1.22"},
        "go121":        {"language": "Go",         "version": "1.21"},
        "java21":       {"language": "Java",       "version": "21"},
        "java17":       {"language": "Java",       "version": "17"},
        "dotnet8":      {"language": ".NET",       "version": "8"},
        "ruby33":       {"language": "Ruby",       "version": "3.3"},
        "php83":        {"language": "PHP",        "version": "8.3"},
    }

    RUNTIME_WEIGHTS = {
        "python311": 25, "python310": 10, "python39": 5,
        "nodejs20": 20,  "nodejs18": 10,  "nodejs16": 5,
        "go122": 10,     "go121": 5,
        "java21": 5,     "java17": 3,
        "dotnet8": 3,    "ruby33": 2,     "php83": 2
    }

    # ── Trigger types ─────────────────────────────────────────────────────────
    TRIGGER_TYPES = {
        "HTTP": {
            "type": "HTTP",
            "description": "HTTP/HTTPS trigger",
            "methods": ["GET", "POST", "PUT", "DELETE", "PATCH"]
        },
        "PUBSUB": {
            "type": "PUBSUB",
            "description": "Cloud Pub/Sub trigger",
            "event_type": "google.cloud.pubsub.topic.v1.messagePublished"
        },
        "STORAGE": {
            "type": "STORAGE",
            "description": "Cloud Storage trigger",
            "event_types": [
                "google.cloud.storage.object.v1.finalized",
                "google.cloud.storage.object.v1.deleted",
                "google.cloud.storage.object.v1.archived",
                "google.cloud.storage.object.v1.metadataUpdated"
            ]
        },
        "FIRESTORE": {
            "type": "FIRESTORE",
            "description": "Cloud Firestore trigger",
            "event_types": [
                "google.cloud.firestore.document.v1.created",
                "google.cloud.firestore.document.v1.updated",
                "google.cloud.firestore.document.v1.deleted"
            ]
        },
        "SCHEDULER": {
            "type": "SCHEDULER",
            "description": "Cloud Scheduler (cron) trigger"
        },
        "EVENTARC": {
            "type": "EVENTARC",
            "description": "Eventarc trigger (Gen 2 only)"
        }
    }

    TRIGGER_WEIGHTS = {
        "HTTP": 45, "PUBSUB": 25, "STORAGE": 15,
        "FIRESTORE": 8, "SCHEDULER": 5, "EVENTARC": 2
    }

    # ── Memory configurations (MB) ────────────────────────────────────────────
    MEMORY_OPTIONS_GEN1 = [128, 256, 512, 1024, 2048, 4096]
    MEMORY_OPTIONS_GEN2 = [128, 256, 512, 1024, 2048, 4096, 8192, 16384]
    MEMORY_WEIGHTS_GEN1 = [10, 35, 25, 15, 10, 5]
    MEMORY_WEIGHTS_GEN2 = [5, 20, 25, 20, 15, 8, 5, 2]

    # ── Timeout configs (seconds) ─────────────────────────────────────────────
    TIMEOUT_OPTIONS_GEN1 = [60, 120, 300, 540]
    TIMEOUT_OPTIONS_GEN2 = [60, 120, 300, 540, 900, 1800, 3600]

    # ── Concurrency (Gen 2 only) ──────────────────────────────────────────────
    CONCURRENCY_OPTIONS = [1, 10, 80, 250, 1000]
    CONCURRENCY_WEIGHTS = [20, 30, 25, 15, 10]

    # ── Instance sizes (Gen 2) ────────────────────────────────────────────────
    CPU_OPTIONS = ["0.083", "0.167", "0.333", "1", "2", "4", "8"]

    # ── HTTP paths for HTTP-triggered functions ───────────────────────────────
    HTTP_PATHS = [
        "/", "/api/v1/process", "/api/v1/validate", "/api/v1/transform",
        "/webhook", "/callback", "/health", "/trigger",
        "/api/v1/orders", "/api/v1/payments", "/api/v1/users"
    ]

    # ── Error types ──────────────────────────────────────────────────────────
    ERROR_TYPES = {
        "CRASH": {
            "severity": "ERROR",
            "messages": [
                "Function execution terminated with an unhandled exception.",
                "Unhandled promise rejection in function execution.",
                "Segmentation fault in native module.",
                "Out of memory: Kill process.",
                "Maximum call stack size exceeded."
            ]
        },
        "TIMEOUT": {
            "severity": "ERROR",
            "messages": [
                "Function execution took longer than {timeout}s. Timeout reached.",
                "Deadline exceeded: function did not complete within {timeout} seconds.",
                "Function timed out after {timeout} seconds."
            ]
        },
        "DEPENDENCY": {
            "severity": "ERROR",
            "messages": [
                "Cannot find module 'lodash'. npm install required.",
                "ModuleNotFoundError: No module named 'pandas'.",
                "ImportError: cannot import name 'Client' from 'google.cloud.bigquery'.",
                "ClassNotFoundException: com.google.cloud.functions.HttpFunction"
            ]
        },
        "PERMISSION": {
            "severity": "ERROR",
            "messages": [
                "Permission denied: service account lacks required IAM role.",
                "403 Forbidden: caller does not have permission.",
                "PERMISSION_DENIED: Request had insufficient authentication scopes."
            ]
        },
        "RESOURCE": {
            "severity": "WARNING",
            "messages": [
                "Memory usage approaching limit: {used_mb}MB / {limit_mb}MB.",
                "High CPU utilization detected: {cpu_pct}% over last 60 seconds.",
                "Connection pool exhausted: waiting for available connection."
            ]
        }
    }

    # ── Cold start causes ─────────────────────────────────────────────────────
    COLD_START_CAUSES = [
        "No warm instances available",
        "Instance count scaled to zero",
        "Deployment updated — new revision starting",
        "Maximum instance limit reached — new instance provisioned",
        "Traffic spike exceeded warm instance capacity"
    ]

    def __init__(self, seed: Optional[int] = None):
        if seed is not None:
            random.seed(seed)

    # ── Function naming ───────────────────────────────────────────────────────

    def generate_function_name(self) -> str:
        """Generate a realistic Cloud Function name."""
        domain = random.choice(self.FUNCTION_DOMAINS)
        env = random.choice(self.FUNCTION_ENVS)
        pattern = random.choice([
            f"{domain}",
            f"{domain}-{env}",
            f"{env}-{domain}",
            f"{domain}-v{random.randint(1, 3)}"
        ])
        return pattern

    def generate_function_resource_name(
        self,
        project_id: str,
        region: str,
        function_name: str,
        generation: int = 2
    ) -> str:
        """Generate full Cloud Functions resource name."""
        if generation == 1:
            return (
                f"projects/{project_id}/locations/{region}"
                f"/functions/{function_name}"
            )
        # Gen 2 uses Cloud Run under the hood
        return (
            f"projects/{project_id}/locations/{region}"
            f"/functions/{function_name}"
        )

    def generate_execution_id(self) -> str:
        """Generate a realistic function execution ID."""
        return uuid.uuid4().hex[:20]

    # ── Runtime ───────────────────────────────────────────────────────────────

    def generate_runtime(self) -> str:
        """Generate a runtime ID weighted by real-world popularity."""
        runtimes = list(self.RUNTIME_WEIGHTS.keys())
        weights = list(self.RUNTIME_WEIGHTS.values())
        return random.choices(runtimes, weights=weights)[0]

    def get_runtime_info(self, runtime_id: str) -> Dict[str, str]:
        """Return language and version for a runtime ID."""
        return self.RUNTIMES.get(runtime_id, {"language": "Unknown", "version": "0"})

    # ── Trigger ───────────────────────────────────────────────────────────────

    def generate_trigger_type(self) -> str:
        """Generate a trigger type weighted by real-world usage."""
        types = list(self.TRIGGER_WEIGHTS.keys())
        weights = list(self.TRIGGER_WEIGHTS.values())
        return random.choices(types, weights=weights)[0]

    def generate_trigger_metadata(self, trigger_type: str) -> Dict[str, Any]:
        """Generate detailed trigger metadata for the given trigger type."""
        meta = {}

        if trigger_type == "HTTP":
            meta = {
                "httpMethod":   random.choice(self.TRIGGER_TYPES["HTTP"]["methods"]),
                "path":         random.choice(self.HTTP_PATHS),
                "url":          f"https://{random.choice(['us-central1', 'europe-west1'])}"
                                f"-demo-project.cloudfunctions.net/"
                                f"{random.choice(self.FUNCTION_DOMAINS)}"
            }

        elif trigger_type == "PUBSUB":
            meta = {
                "topicName":    f"projects/demo-project/topics/"
                                f"{random.choice(['orders', 'payments', 'events'])}-prod",
                "messageId":    str(random.randint(1_000_000_000_000, 9_999_999_999_999)),
                "eventType":    self.TRIGGER_TYPES["PUBSUB"]["event_type"]
            }

        elif trigger_type == "STORAGE":
            meta = {
                "bucket":       f"data-lake-demo-project-prod",
                "objectName":   f"data/{random.randint(2024, 2026)}"
                                f"/{random.randint(1, 12):02d}"
                                f"/file_{random.randint(1000, 9999)}.parquet",
                "eventType":    random.choice(
                    self.TRIGGER_TYPES["STORAGE"]["event_types"]
                )
            }

        elif trigger_type == "FIRESTORE":
            meta = {
                "document":     f"projects/demo-project/databases/(default)"
                                f"/documents/orders/ORD-{random.randint(10000, 99999)}",
                "eventType":    random.choice(
                    self.TRIGGER_TYPES["FIRESTORE"]["event_types"]
                )
            }

        elif trigger_type == "SCHEDULER":
            meta = {
                "schedule":     random.choice(
                    ["0 * * * *", "*/5 * * * *", "0 0 * * *", "0 9 * * 1"]
                ),
                "jobName":      f"projects/demo-project/locations/us-central1"
                                f"/jobs/scheduled-{random.choice(self.FUNCTION_DOMAINS)}"
            }

        elif trigger_type == "EVENTARC":
            meta = {
                "channel":      f"projects/demo-project/locations/us-central1"
                                f"/channels/default",
                "eventType":    "google.cloud.audit.log.v1.written"
            }

        return meta

    # ── Memory / CPU / timeout ────────────────────────────────────────────────

    def generate_memory_mb(self, generation: int = 2) -> int:
        """Generate memory allocation in MB."""
        if generation == 1:
            return random.choices(
                self.MEMORY_OPTIONS_GEN1,
                weights=self.MEMORY_WEIGHTS_GEN1
            )[0]
        return random.choices(
            self.MEMORY_OPTIONS_GEN2,
            weights=self.MEMORY_WEIGHTS_GEN2
        )[0]

    def generate_timeout_seconds(self, generation: int = 2) -> int:
        """Generate function timeout in seconds."""
        options = (
            self.TIMEOUT_OPTIONS_GEN1
            if generation == 1
            else self.TIMEOUT_OPTIONS_GEN2
        )
        return random.choice(options)

    def generate_cpu(self) -> str:
        """Generate CPU allocation (Gen 2)."""
        return random.choice(self.CPU_OPTIONS)

    def generate_concurrency(self) -> int:
        """Generate max concurrency setting (Gen 2)."""
        return random.choices(
            self.CONCURRENCY_OPTIONS,
            weights=self.CONCURRENCY_WEIGHTS
        )[0]

    # ── Execution metrics ─────────────────────────────────────────────────────

    def generate_execution_duration_ms(
        self,
        trigger_type: str,
        is_cold_start: bool = False,
        is_timeout: bool = False,
        timeout_seconds: int = 60
    ) -> int:
        """
        Generate realistic execution duration in milliseconds.

        Accounts for trigger type, cold start overhead, and timeout scenarios.
        """
        if is_timeout:
            # Slightly over the timeout
            return timeout_seconds * 1000 + random.randint(100, 2000)

        base_ranges = {
            "HTTP":      (10,   2_000),
            "PUBSUB":    (20,   5_000),
            "STORAGE":   (100,  30_000),
            "FIRESTORE": (10,   1_000),
            "SCHEDULER": (500,  120_000),
            "EVENTARC":  (50,   10_000)
        }
        low, high = base_ranges.get(trigger_type, (10, 5_000))
        base_ms = random.randint(low, high)

        if is_cold_start:
            # Add cold start overhead: 200ms – 8000ms depending on runtime
            cold_start_overhead = random.randint(200, 8_000)
            return base_ms + cold_start_overhead

        return base_ms

    def generate_memory_used_mb(self, memory_limit_mb: int) -> int:
        """Generate realistic memory usage (always ≤ limit)."""
        # Usage is typically 20-85% of limit
        usage_pct = random.uniform(0.20, 0.85)
        return max(10, int(memory_limit_mb * usage_pct))

    def generate_instance_id(self) -> str:
        """Generate a realistic Cloud Functions instance ID."""
        return f"00{uuid.uuid4().hex[:14]}"

    def generate_log_output_lines(
        self,
        runtime: str,
        function_name: str
    ) -> List[str]:
        """Generate realistic function stdout/stderr log lines."""
        runtime_info = self.get_runtime_info(runtime)
        language = runtime_info["language"]

        templates = {
            "Python": [
                f"INFO: Starting function execution",
                f"INFO: Connected to database in {random.randint(5, 200)}ms",
                f"INFO: Processing {random.randint(1, 1000)} records",
                f"INFO: Function completed successfully",
                f"DEBUG: Memory usage: {random.randint(50, 200)}MB"
            ],
            "Node.js": [
                f"Starting {function_name}",
                f"Connected to upstream service",
                f"Processed {random.randint(1, 500)} items",
                f"Execution complete",
                f"GC: {random.randint(1, 50)}ms pause"
            ],
            "Go": [
                f"2026/02/18 function starting",
                f"database ping: {random.randint(1, 50)}ms",
                f"processed records={random.randint(1, 200)}",
                f"function returning"
            ],
            "Java": [
                f"[INFO] Function instance initialising",
                f"[INFO] Spring context loaded in {random.randint(200, 2000)}ms",
                f"[INFO] Processing request",
                f"[INFO] Function executed successfully"
            ]
        }

        lines = templates.get(language, templates["Python"])
        return random.sample(lines, k=random.randint(2, len(lines)))

    # ── Error generation ──────────────────────────────────────────────────────

    def generate_error(
        self,
        error_type: Optional[str] = None,
        timeout_seconds: int = 60,
        memory_mb: int = 256
    ) -> Dict[str, Any]:
        """Generate a structured error for a failed function execution."""
        if error_type is None:
            error_type = random.choice(list(self.ERROR_TYPES.keys()))

        err_config = self.ERROR_TYPES.get(error_type, self.ERROR_TYPES["CRASH"])
        message_template = random.choice(err_config["messages"])

        # Fill in template placeholders
        message = message_template.format(
            timeout=timeout_seconds,
            used_mb=int(memory_mb * random.uniform(0.85, 0.99)),
            limit_mb=memory_mb,
            cpu_pct=random.randint(85, 99)
        )

        return {
            "type": error_type,
            "severity": err_config["severity"],
            "message": message,
            "stackTrace": self._generate_stack_trace(error_type)
        }

    def _generate_stack_trace(self, error_type: str) -> Optional[str]:
        """Generate a realistic (abbreviated) stack trace."""
        if error_type == "CRASH":
            return (
                "Traceback (most recent call last):\n"
                "  File '/workspace/main.py', line 42, in handler\n"
                "    result = process_data(event)\n"
                "  File '/workspace/processor.py', line 87, in process_data\n"
                "    return transform(records)\n"
                "RuntimeError: Unexpected data format in input payload"
            )
        if error_type == "TIMEOUT":
            return None  # Timeout doesn't have a stack trace
        if error_type == "DEPENDENCY":
            return (
                "ModuleNotFoundError: No module named 'pandas'\n"
                "  at /workspace/main.py:3\n"
                "  in require (/workspace/node_modules/...)"
            )
        return None

    def generate_cold_start_cause(self) -> str:
        """Generate a realistic cold start cause."""
        return random.choice(self.COLD_START_CAUSES)

    def generate_instance_count(self) -> Dict[str, int]:
        """Generate active/idle instance counts."""
        active = random.randint(1, 50)
        idle = random.randint(0, 20)
        return {"active": active, "idle": idle, "total": active + idle}

    def should_fail(self, error_rate: float = 0.05) -> bool:
        return random.random() < error_rate

    def should_cold_start(self, cold_start_rate: float = 0.10) -> bool:
        return random.random() < cold_start_rate
