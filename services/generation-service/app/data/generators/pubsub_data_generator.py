"""
Pub/Sub data generator for realistic topics, subscriptions,
message payloads, and metadata.
"""

import random
import base64
import json
import hashlib
import uuid
from typing import Optional, Dict, Any, List
from datetime import datetime


class PubSubDataGenerator:
    """
    Generates realistic Pub/Sub data for synthetic audit log generation.
    Covers topics, subscriptions, message payloads, attributes,
    acknowledgement IDs, and error scenarios.
    """

    # ── Topic naming ──────────────────────────────────────────────────────────
    TOPIC_DOMAINS = [
        "orders", "payments", "shipments", "inventory", "notifications",
        "events", "telemetry", "clickstream", "audit", "alerts",
        "recommendations", "analytics", "transactions", "users", "sessions",
        "logs", "metrics", "heartbeat", "data-sync", "ml-predictions"
    ]

    TOPIC_ENVS = ["prod", "staging", "dev", "test"]
    TOPIC_REGIONS = ["us", "eu", "asia", "global"]

    # ── Subscription naming ──────────────────────────────────────────────────
    SUBSCRIPTION_SUFFIXES = [
        "processor", "consumer", "handler", "worker",
        "analytics-sink", "bq-sink", "gcs-sink", "dataproc-sink",
        "alert-handler", "retry-queue", "dead-letter"
    ]

    # ── Realistic message payloads by domain ─────────────────────────────────
    MESSAGE_TEMPLATES = {
        "orders": {
            "event_type": "ORDER_CREATED",
            "order_id": None,       # will be generated
            "customer_id": None,
            "amount": None,
            "currency": "USD",
            "status": "PENDING",
            "items": [],
            "shipping_address": {}
        },
        "payments": {
            "event_type": "PAYMENT_PROCESSED",
            "payment_id": None,
            "order_id": None,
            "amount": None,
            "currency": "USD",
            "method": None,
            "status": "SUCCESS"
        },
        "telemetry": {
            "device_id": None,
            "sensor_type": None,
            "value": None,
            "unit": None,
            "timestamp": None,
            "location": {}
        },
        "clickstream": {
            "session_id": None,
            "user_id": None,
            "event_type": "PAGE_VIEW",
            "url": None,
            "referrer": None,
            "user_agent": None,
            "timestamp": None
        },
        "notifications": {
            "notification_id": None,
            "user_id": None,
            "channel": None,
            "template": None,
            "status": "QUEUED",
            "timestamp": None
        }
    }

    PAYMENT_METHODS = [
        "CREDIT_CARD", "DEBIT_CARD", "PAYPAL",
        "BANK_TRANSFER", "CRYPTO", "UPI"
    ]

    SENSOR_TYPES = [
        "temperature", "humidity", "pressure",
        "vibration", "voltage", "current", "rpm"
    ]

    SENSOR_UNITS = {
        "temperature": "°C",
        "humidity": "%",
        "pressure": "hPa",
        "vibration": "mm/s",
        "voltage": "V",
        "current": "A",
        "rpm": "RPM"
    }

    NOTIFICATION_CHANNELS = ["email", "sms", "push", "webhook", "slack"]
    NOTIFICATION_TEMPLATES = [
        "order_confirmation", "shipping_update", "payment_receipt",
        "welcome_email", "password_reset", "2fa_code", "promo_offer"
    ]

    # ── Delivery attempt outcomes ─────────────────────────────────────────────
    DELIVERY_ATTEMPT_RANGE = (1, 5)

    # ── Error codes and messages ─────────────────────────────────────────────
    ERROR_CODES = {
        "PERMISSION_DENIED": {
            "code": 7,
            "messages": [
                "Caller does not have pubsub.topics.publish permission.",
                "Caller does not have pubsub.subscriptions.consume permission.",
                "Caller does not have pubsub.subscriptions.create permission.",
                "IAM policy denies access to topic.",
                "Service account missing required Pub/Sub role."
            ]
        },
        "NOT_FOUND": {
            "code": 5,
            "messages": [
                "Topic does not exist.",
                "Subscription does not exist.",
                "Resource not found in project."
            ]
        },
        "RESOURCE_EXHAUSTED": {
            "code": 8,
            "messages": [
                "Quota exceeded for pubsub.googleapis.com/quota/publish_message_operations.",
                "Throughput limit exceeded for topic.",
                "Too many outstanding messages in subscription."
            ]
        },
        "INTERNAL": {
            "code": 13,
            "messages": [
                "Internal server error. Retry may succeed.",
                "Backend unavailable. Backoff and retry.",
            ]
        }
    }

    # ── Message attribute keys ────────────────────────────────────────────────
    ATTRIBUTE_KEYS = [
        "event_type", "source_system", "correlation_id",
        "retry_count", "priority", "region", "schema_version",
        "content_type", "producer_id", "trace_id"
    ]

    def __init__(self, seed: Optional[int] = None):
        if seed is not None:
            random.seed(seed)

    # ─────────────────────────────────────────────────────────────────────────
    # Topic / Subscription helpers
    # ─────────────────────────────────────────────────────────────────────────

    def generate_topic_id(self) -> str:
        """Generate a realistic Pub/Sub topic ID."""
        domain = random.choice(self.TOPIC_DOMAINS)
        env = random.choice(self.TOPIC_ENVS)
        region = random.choice(self.TOPIC_REGIONS)
        pattern = random.choice([
            f"{domain}-{env}",
            f"{domain}-events-{env}",
            f"{domain}-{region}-{env}",
            f"{region}-{domain}-{env}-topic"
        ])
        return pattern

    def generate_topic_name(self, project_id: str) -> str:
        """Full resource name for a topic."""
        return f"projects/{project_id}/topics/{self.generate_topic_id()}"

    def generate_subscription_id(self, topic_id: str) -> str:
        """Generate a realistic subscription ID derived from topic."""
        suffix = random.choice(self.SUBSCRIPTION_SUFFIXES)
        return f"{topic_id}-{suffix}"

    def generate_subscription_name(self, project_id: str, topic_id: str) -> str:
        """Full resource name for a subscription."""
        sub_id = self.generate_subscription_id(topic_id)
        return f"projects/{project_id}/subscriptions/{sub_id}"

    # ─────────────────────────────────────────────────────────────────────────
    # Message helpers
    # ─────────────────────────────────────────────────────────────────────────

    def generate_message_id(self) -> str:
        """Generate a realistic Pub/Sub message ID (numeric string)."""
        return str(random.randint(1_000_000_000_000, 9_999_999_999_999))

    def generate_ack_id(self) -> str:
        """Generate a realistic Pub/Sub acknowledgement ID."""
        token = uuid.uuid4().hex + uuid.uuid4().hex
        encoded = base64.urlsafe_b64encode(token.encode()).decode().rstrip("=")
        return f"projects/123/subscriptions/sub/messages/{encoded}"

    def generate_message_payload(self, domain: Optional[str] = None) -> Dict[str, Any]:
        """Generate a realistic JSON message payload for the given domain."""
        if domain is None:
            domain = random.choice(list(self.MESSAGE_TEMPLATES.keys()))

        template = self.MESSAGE_TEMPLATES.get(domain, self.MESSAGE_TEMPLATES["orders"])
        payload = dict(template)

        if domain == "orders":
            payload.update({
                "event_type": random.choice(
                    ["ORDER_CREATED", "ORDER_UPDATED", "ORDER_CANCELLED", "ORDER_FULFILLED"]
                ),
                "order_id": f"ORD-{random.randint(10000, 99999)}",
                "customer_id": f"CUST-{random.randint(1000, 9999)}",
                "amount": round(random.uniform(10.0, 5000.0), 2),
                "items": [
                    {
                        "sku": f"SKU-{random.randint(100, 999)}",
                        "qty": random.randint(1, 5),
                        "price": round(random.uniform(5.0, 500.0), 2)
                    }
                    for _ in range(random.randint(1, 4))
                ],
                "shipping_address": {
                    "city": random.choice(["New York", "London", "Tokyo", "Mumbai", "Sydney"]),
                    "country": random.choice(["US", "GB", "JP", "IN", "AU"])
                }
            })

        elif domain == "payments":
            payload.update({
                "payment_id": f"PAY-{uuid.uuid4().hex[:12].upper()}",
                "order_id": f"ORD-{random.randint(10000, 99999)}",
                "amount": round(random.uniform(10.0, 5000.0), 2),
                "method": random.choice(self.PAYMENT_METHODS),
                "status": random.choice(["SUCCESS", "PENDING", "FAILED", "REFUNDED"])
            })

        elif domain == "telemetry":
            sensor_type = random.choice(self.SENSOR_TYPES)
            payload.update({
                "device_id": f"DEV-{random.randint(1000, 9999)}",
                "sensor_type": sensor_type,
                "value": round(random.uniform(-50.0, 500.0), 4),
                "unit": self.SENSOR_UNITS.get(sensor_type, "unknown"),
                "timestamp": datetime.utcnow().isoformat() + "Z",
                "location": {
                    "lat": round(random.uniform(-90.0, 90.0), 6),
                    "lng": round(random.uniform(-180.0, 180.0), 6)
                }
            })

        elif domain == "clickstream":
            payload.update({
                "session_id": uuid.uuid4().hex,
                "user_id": f"USER-{random.randint(1000, 99999)}",
                "event_type": random.choice(
                    ["PAGE_VIEW", "BUTTON_CLICK", "FORM_SUBMIT",
                     "VIDEO_PLAY", "SEARCH", "ADD_TO_CART"]
                ),
                "url": random.choice([
                    "https://example.com/product/123",
                    "https://example.com/checkout",
                    "https://example.com/home",
                    "https://example.com/search?q=shoes"
                ]),
                "referrer": random.choice([
                    "https://google.com", "https://facebook.com",
                    "https://twitter.com", "(direct)"
                ]),
                "timestamp": datetime.utcnow().isoformat() + "Z"
            })

        elif domain == "notifications":
            payload.update({
                "notification_id": f"NOTIF-{uuid.uuid4().hex[:10].upper()}",
                "user_id": f"USER-{random.randint(1000, 99999)}",
                "channel": random.choice(self.NOTIFICATION_CHANNELS),
                "template": random.choice(self.NOTIFICATION_TEMPLATES),
                "status": random.choice(["QUEUED", "SENT", "DELIVERED", "FAILED"]),
                "timestamp": datetime.utcnow().isoformat() + "Z"
            })

        return payload

    def encode_message_data(self, payload: Dict[str, Any]) -> str:
        """Base64-encode a JSON payload (as Pub/Sub does)."""
        raw = json.dumps(payload, separators=(",", ":"))
        return base64.b64encode(raw.encode("utf-8")).decode("utf-8")

    def generate_message_size(self) -> int:
        """Return realistic message size in bytes (Pub/Sub max 10 MB)."""
        ranges = [
            (64, 512),           # tiny events
            (512, 4096),         # normal JSON events
            (4096, 65536),       # medium payloads
            (65536, 1048576)     # large payloads (up to 1 MB)
        ]
        weights = [30, 45, 20, 5]
        low, high = random.choices(ranges, weights=weights)[0]
        return random.randint(low, high)

    def generate_message_attributes(self, domain: str) -> Dict[str, str]:
        """Generate a realistic set of Pub/Sub message attributes."""
        attrs = {
            "event_type": domain.upper() + "_EVENT",
            "source_system": random.choice([
                "order-service", "payment-service", "inventory-service",
                "iot-gateway", "web-frontend", "mobile-app", "data-pipeline"
            ]),
            "schema_version": random.choice(["1.0", "1.1", "2.0"]),
            "content_type": "application/json",
            "trace_id": uuid.uuid4().hex
        }
        # Randomly add a few optional attrs
        optional = {
            "priority": random.choice(["HIGH", "MEDIUM", "LOW"]),
            "retry_count": str(random.randint(0, 3)),
            "region": random.choice(["us-central1", "europe-west1", "asia-east1"]),
            "producer_id": f"producer-{random.randint(1, 20)}"
        }
        for k, v in optional.items():
            if random.random() < 0.5:
                attrs[k] = v
        return attrs

    def generate_delivery_attempt(self) -> int:
        """Generate a realistic delivery attempt count."""
        weights = [70, 15, 8, 5, 2]
        return random.choices(range(1, 6), weights=weights)[0]

    def generate_ack_deadline(self) -> int:
        """Subscriber ack deadline in seconds (10–600)."""
        return random.choice([10, 20, 30, 60, 120, 300, 600])

    def generate_error(self, error_type: Optional[str] = None) -> Dict[str, Any]:
        """Generate a structured gRPC error with code and message."""
        if error_type is None or error_type not in self.ERROR_CODES:
            error_type = random.choice(list(self.ERROR_CODES.keys()))
        err = self.ERROR_CODES[error_type]
        return {
            "code": err["code"],
            "message": random.choice(err["messages"])
        }

    def generate_push_endpoint(self) -> str:
        """Generate a realistic push endpoint URL."""
        endpoints = [
            "https://api.example.com/webhooks/pubsub",
            "https://cloud-run-service-abc123-uc.a.run.app/receive",
            "https://functions-us-central1.example.com/pubsub-handler",
            "https://backend.prod.example.com/events"
        ]
        return random.choice(endpoints)

    def generate_message_ordering_key(self) -> Optional[str]:
        """Optionally generate a message ordering key."""
        if random.random() < 0.3:
            return random.choice([
                f"shard-{random.randint(0, 9)}",
                f"region-us-{random.randint(1, 4)}",
                f"customer-{random.randint(1000, 9999)}",
                None
            ])
        return None

    def should_fail(self, error_rate: float = 0.05) -> bool:
        return random.random() < error_rate
