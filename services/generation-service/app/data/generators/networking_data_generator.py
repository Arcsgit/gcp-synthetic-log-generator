"""
Networking data generator for realistic VPC flow logs,
firewall events, load balancer requests, and VPN tunnel events.
"""

import random
import uuid
from typing import Optional, Dict, Any, List, Tuple


class NetworkingDataGenerator:
    """
    Generates realistic GCP Networking data for synthetic audit log generation.
    Covers VPC Flow Logs, Firewall Rule hits, HTTP(S) Load Balancer
    access logs, and Cloud VPN tunnel events.
    """

    # ── GCP regions and zones ─────────────────────────────────────────────────
    GCP_REGIONS = [
        "us-central1", "us-east1", "us-east4", "us-west1", "us-west2",
        "europe-west1", "europe-west4", "europe-north1",
        "asia-east1", "asia-southeast1", "asia-northeast1"
    ]
    GCP_ZONES = {
        "us-central1":    ["us-central1-a", "us-central1-b", "us-central1-c"],
        "us-east1":       ["us-east1-b", "us-east1-c", "us-east1-d"],
        "europe-west1":   ["europe-west1-b", "europe-west1-c", "europe-west1-d"],
        "asia-east1":     ["asia-east1-a", "asia-east1-b", "asia-east1-c"]
    }

    # ── VPC / subnet names ────────────────────────────────────────────────────
    VPC_NAMES = [
        "default", "vpc-prod", "vpc-staging", "vpc-dev",
        "shared-vpc", "data-vpc", "ml-vpc", "services-vpc"
    ]
    SUBNET_NAMES = [
        "default", "subnet-prod", "subnet-staging", "subnet-workers",
        "subnet-data", "subnet-ml", "subnet-services", "subnet-gke"
    ]

    # ── Internal IP prefixes (RFC 1918 / GCP default ranges) ─────────────────
    INTERNAL_PREFIXES = [
        "10.128.0", "10.132.0", "10.140.0",  # GCP default
        "10.146.0", "10.150.0", "10.164.0",
        "172.16.0", "172.20.0",
        "192.168.0", "192.168.1", "192.168.10"
    ]

    # ── External IP prefixes ──────────────────────────────────────────────────
    EXTERNAL_PREFIXES = [
        "34.102", "34.120", "34.128", "34.160",
        "35.186", "35.188", "35.190",
        "104.154", "104.196",
        "18.184", "52.28", "54.93",
        "203.0.113", "198.51.100"   # RFC 5737 TEST-NET
    ]

    # ── Protocols ─────────────────────────────────────────────────────────────
    PROTOCOLS = ["TCP", "UDP", "ICMP", "ESP", "GRE"]
    PROTOCOL_NUMBERS = {"TCP": 6, "UDP": 17, "ICMP": 1, "ESP": 50, "GRE": 47}
    PROTOCOL_WEIGHTS = [70, 15, 8, 4, 3]

    # ── Well-known ports ──────────────────────────────────────────────────────
    WELL_KNOWN_PORTS = {
        "TCP":  [22, 80, 443, 3306, 5432, 5672, 6379, 8080, 8443, 9092, 27017],
        "UDP":  [53, 123, 161, 500, 4500],
        "ICMP": [0]
    }

    # ── Firewall rule names ───────────────────────────────────────────────────
    FIREWALL_RULE_NAMES = [
        "allow-internal", "allow-ssh", "allow-http", "allow-https",
        "allow-iap-ssh", "allow-health-checks", "allow-gke-nodes",
        "deny-all-ingress", "deny-all-egress", "allow-monitoring",
        "allow-mysql-from-app", "allow-redis-internal",
        "deny-ssh-external", "allow-smtp-egress"
    ]

    FIREWALL_RULE_PRIORITIES = [100, 500, 1000, 1100, 65534, 65535]

    FIREWALL_DIRECTIONS = ["INGRESS", "EGRESS"]

    FIREWALL_ACTIONS = ["ALLOW", "DENY"]
    FIREWALL_ACTION_WEIGHTS = [70, 30]

    # ── Load balancer types ───────────────────────────────────────────────────
    LB_TYPES = {
        "HTTPS": {
            "forwarding_rule_type": "EXTERNAL_MANAGED",
            "url_prefixes": [
                "https://api.example.com",
                "https://app.example.com",
                "https://checkout.example.com"
            ]
        },
        "HTTP": {
            "forwarding_rule_type": "EXTERNAL",
            "url_prefixes": [
                "http://api.example.com",
                "http://app.example.com"
            ]
        },
        "TCP": {
            "forwarding_rule_type": "INTERNAL",
            "url_prefixes": []
        }
    }

    # ── HTTP paths ────────────────────────────────────────────────────────────
    HTTP_PATHS = [
        "/", "/api/v1/orders", "/api/v1/payments", "/api/v1/users",
        "/api/v1/products", "/health", "/metrics", "/api/v1/search",
        "/api/v1/checkout", "/api/v1/cart", "/api/v1/auth/login",
        "/static/js/main.js", "/static/css/app.css", "/favicon.ico"
    ]

    HTTP_METHODS = ["GET", "POST", "PUT", "DELETE", "PATCH", "OPTIONS"]
    HTTP_METHOD_WEIGHTS = [55, 25, 8, 5, 4, 3]

    HTTP_STATUS_CODES = [200, 201, 204, 301, 302, 304, 400, 401, 403, 404, 429, 500, 502, 503]
    HTTP_STATUS_WEIGHTS = [55, 8, 3, 3, 2, 4, 3, 3, 5, 4, 3, 3, 2, 2]

    USER_AGENTS = [
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 Chrome/121.0 Safari/537.36",
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/121.0 Safari/537.36",
        "Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) AppleWebKit/605.1.15",
        "python-httpx/0.24.1", "Go-http-client/2.0",
        "GoogleHC/1.0", "GFE/2.0",
        "curl/7.88.1", "Wget/1.21.3"
    ]

    # ── VPN tunnel states ─────────────────────────────────────────────────────
    VPN_TUNNEL_STATES = [
        "ESTABLISHED", "FIRST_HANDSHAKE", "NO_INCOMING_PACKETS",
        "AUTHORIZATION_ERROR", "NEGOTIATION_FAILURE", "DEPROVISIONING", "REJECTED"
    ]
    VPN_STATE_WEIGHTS = [50, 15, 10, 8, 7, 5, 5]

    VPN_IKE_VERSIONS = [1, 2]
    VPN_CIPHER_SUITES = [
        "AES256/SHA256/MODP2048",
        "AES128/SHA1/MODP1024",
        "AES256-GCM-16/SHA512/ECP384",
        "AES128-GCM-16/SHA256/MODP2048"
    ]

    # ── Instance types ────────────────────────────────────────────────────────
    INSTANCE_TYPES = [
        "e2-micro", "e2-small", "e2-medium",
        "n1-standard-1", "n1-standard-2", "n1-standard-4",
        "n2-standard-2", "n2-standard-4", "n2-standard-8",
        "c2-standard-4", "c2-standard-8"
    ]

    def __init__(self, seed: Optional[int] = None):
        if seed is not None:
            random.seed(seed)

    # ── IP helpers ────────────────────────────────────────────────────────────

    def generate_internal_ip(self) -> str:
        prefix = random.choice(self.INTERNAL_PREFIXES)
        return f"{prefix}.{random.randint(2, 254)}"

    def generate_external_ip(self) -> str:
        prefix = random.choice(self.EXTERNAL_PREFIXES)
        if prefix.count(".") == 1:
            return f"{prefix}.{random.randint(0, 255)}.{random.randint(1, 254)}"
        return f"{prefix}.{random.randint(1, 254)}"

    # ── Protocol / port helpers ───────────────────────────────────────────────

    def generate_protocol(self) -> str:
        return random.choices(self.PROTOCOLS, weights=self.PROTOCOL_WEIGHTS)[0]

    def generate_port(self, protocol: str) -> int:
        if protocol in self.WELL_KNOWN_PORTS and random.random() < 0.4:
            return random.choice(self.WELL_KNOWN_PORTS[protocol])
        return random.randint(1024, 65535)

    # ── VPC helpers ───────────────────────────────────────────────────────────

    def generate_vpc_name(self) -> str:
        return random.choice(self.VPC_NAMES)

    def generate_subnet_name(self) -> str:
        return random.choice(self.SUBNET_NAMES)

    def generate_region(self) -> str:
        return random.choice(self.GCP_REGIONS)

    def generate_zone(self, region: Optional[str] = None) -> str:
        r = region or self.generate_region()
        zones = self.GCP_ZONES.get(r, [f"{r}-a", f"{r}-b", f"{r}-c"])
        return random.choice(zones)

    def generate_instance_name(self) -> str:
        adjectives = ["prod", "staging", "worker", "api", "db", "cache", "ml", "data"]
        nouns = ["instance", "node", "server", "host", "vm"]
        return f"{random.choice(adjectives)}-{random.choice(nouns)}-{random.randint(1, 20):02d}"

    def generate_instance_type(self) -> str:
        return random.choice(self.INSTANCE_TYPES)

    # ── Bytes / packets ───────────────────────────────────────────────────────

    def generate_bytes_sent(self) -> int:
        ranges = [(64, 1_500), (1_500, 65_536), (65_536, 10_485_760)]
        weights = [45, 40, 15]
        low, high = random.choices(ranges, weights=weights)[0]
        return random.randint(low, high)

    def generate_packets(self, bytes_count: int) -> int:
        avg = random.randint(500, 1400)
        return max(1, int(bytes_count / avg * random.uniform(0.8, 1.2)))

    def generate_rtt_ms(self) -> float:
        ranges = [(0.5, 5.0), (5.0, 30.0), (30.0, 150.0)]
        weights = [55, 30, 15]
        low, high = random.choices(ranges, weights=weights)[0]
        return round(random.uniform(low, high), 2)

    # ── Flow record helpers ───────────────────────────────────────────────────

    def generate_flow_direction(self) -> str:
        return random.choices(
            ["INGRESS", "EGRESS", "INTERNAL"],
            weights=[35, 35, 30]
        )[0]

    def generate_flow_reporter(self) -> str:
        return random.choices(["SRC", "DEST"], weights=[50, 50])[0]

    # ── Firewall helpers ──────────────────────────────────────────────────────

    def generate_firewall_rule(self) -> str:
        return random.choice(self.FIREWALL_RULE_NAMES)

    def generate_firewall_priority(self) -> int:
        return random.choice(self.FIREWALL_RULE_PRIORITIES)

    def generate_firewall_action(self) -> str:
        return random.choices(
            self.FIREWALL_ACTIONS,
            weights=self.FIREWALL_ACTION_WEIGHTS
        )[0]

    def generate_firewall_direction(self) -> str:
        return random.choices(
            self.FIREWALL_DIRECTIONS,
            weights=[60, 40]
        )[0]

    # ── Load balancer helpers ─────────────────────────────────────────────────

    def generate_lb_type(self) -> str:
        return random.choices(
            list(self.LB_TYPES.keys()),
            weights=[60, 25, 15]
        )[0]

    def generate_forwarding_rule_name(self) -> str:
        prefixes = ["prod", "staging", "api", "web", "internal"]
        return f"{random.choice(prefixes)}-forwarding-rule"

    def generate_backend_service_name(self) -> str:
        prefixes = ["api", "web", "checkout", "auth", "search"]
        return f"{random.choice(prefixes)}-backend"

    def generate_http_method(self) -> str:
        return random.choices(self.HTTP_METHODS, weights=self.HTTP_METHOD_WEIGHTS)[0]

    def generate_http_path(self) -> str:
        return random.choice(self.HTTP_PATHS)

    def generate_http_status(self, error_rate: float = 0.05) -> int:
        if random.random() < error_rate:
            return random.choices(
                [400, 401, 403, 404, 429, 500, 502, 503],
                weights=[5, 5, 20, 15, 10, 20, 15, 10]
            )[0]
        return random.choices(
            [200, 201, 204, 301, 304],
            weights=[70, 10, 5, 8, 7]
        )[0]

    def generate_latency_ms(self) -> int:
        ranges = [(1, 10), (10, 100), (100, 1000), (1000, 10000)]
        weights = [40, 40, 15, 5]
        low, high = random.choices(ranges, weights=weights)[0]
        return random.randint(low, high)

    def generate_request_size_bytes(self) -> int:
        return random.randint(100, 32768)

    def generate_response_size_bytes(self) -> int:
        ranges = [(100, 5_000), (5_000, 50_000), (50_000, 5_000_000)]
        weights = [50, 35, 15]
        low, high = random.choices(ranges, weights=weights)[0]
        return random.randint(low, high)

    def generate_user_agent(self) -> str:
        return random.choice(self.USER_AGENTS)

    # ── VPN helpers ───────────────────────────────────────────────────────────

    def generate_vpn_tunnel_name(self) -> str:
        peers = ["aws", "azure", "on-prem", "datacenter", "partner"]
        return f"vpn-{random.choice(peers)}-tunnel-{random.randint(1, 4)}"

    def generate_vpn_gateway_name(self) -> str:
        regions = ["us-central1", "europe-west1", "asia-east1"]
        return f"vpn-gateway-{random.choice(regions).replace('-', '')[:10]}"

    def generate_vpn_state(self) -> str:
        return random.choices(
            self.VPN_TUNNEL_STATES,
            weights=self.VPN_STATE_WEIGHTS
        )[0]

    def generate_peer_ip(self) -> str:
        """Generate a realistic on-premises peer IP."""
        prefixes = ["203.0.113", "198.51.100", "192.0.2", "91.234", "45.56"]
        prefix = random.choice(prefixes)
        if prefix.count(".") == 1:
            return f"{prefix}.{random.randint(0, 255)}.{random.randint(1, 254)}"
        return f"{prefix}.{random.randint(1, 254)}"

    def generate_ike_version(self) -> int:
        return random.choices(self.VPN_IKE_VERSIONS, weights=[30, 70])[0]

    def generate_cipher_suite(self) -> str:
        return random.choice(self.VPN_CIPHER_SUITES)

    def generate_vpn_uptime_seconds(self) -> int:
        ranges = [(0, 60), (60, 3600), (3600, 86400), (86400, 2592000)]
        weights = [20, 25, 35, 20]
        low, high = random.choices(ranges, weights=weights)[0]
        return random.randint(low, high)

    def should_fail(self, error_rate: float = 0.05) -> bool:
        return random.random() < error_rate
