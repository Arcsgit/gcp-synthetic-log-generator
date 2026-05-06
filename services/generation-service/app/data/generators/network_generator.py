"""
Generator for network-related data (user agents, regions, etc.).
"""

import random
from typing import List, Optional
from .base_data_generator import BaseDataGenerator


class NetworkGenerator(BaseDataGenerator):
    """Generates realistic network and request metadata"""

    # GCP regions
    GCP_REGIONS = [
        "us-central1", "us-east1", "us-east4", "us-west1", "us-west2", "us-west3", "us-west4",
        "europe-west1", "europe-west2", "europe-west3", "europe-west4", "europe-west6",
        "europe-north1", "europe-central2",
        "asia-east1", "asia-east2", "asia-northeast1", "asia-northeast2", "asia-northeast3",
        "asia-south1", "asia-southeast1", "asia-southeast2",
        "australia-southeast1", "australia-southeast2",
        "southamerica-east1", "southamerica-west1",
        "northamerica-northeast1", "northamerica-northeast2"
    ]

    # Multi-region locations
    MULTI_REGIONS = ["US", "EU", "ASIA"]

    # Common gcloud versions
    GCLOUD_VERSIONS = [
        "425.0.0", "426.0.0", "427.0.0", "428.0.0", "429.0.0",
        "430.0.0", "431.0.0", "432.0.0"
    ]

    # Python library versions
    PYTHON_VERSIONS = ["3.9.18", "3.10.13", "3.11.7", "3.12.1"]
    GOOGLE_CLOUD_VERSIONS = ["2.12.0", "2.13.0", "2.14.0", "2.15.0"]

    # ── Private IP ranges (RFC 1918) ──────────────────────────────────────────
    _PRIVATE_RANGES = [
        ("10.0.0.0",    "10.255.255.255"),
        ("172.16.0.0",  "172.31.255.255"),
        ("192.168.0.0", "192.168.255.255"),
    ]

    # ── Realistic GCP internal IP prefixes (VPC subnets) ─────────────────────
    _GCP_INTERNAL_PREFIXES = [
        "10.128.0",   # us-central1 default
        "10.132.0",   # europe-west1 default
        "10.140.0",   # us-east1 default
        "10.146.0",   # asia-east1 default
        "10.150.0",   # us-west1 default
        "10.164.0",   # europe-west4 default
        "172.16.0",   # custom VPC
        "192.168.1",  # small team VPC
    ]

    # ── Realistic external IP blocks (Google Cloud NAT / known CI ranges) ─────
    _EXTERNAL_PREFIXES = [
        "34.102", "34.120", "34.128", "34.160",   # Google Cloud global
        "35.186", "35.188", "35.190", "35.192",   # Google Cloud US
        "104.154", "104.196", "104.198",           # Google Cloud US
        "130.211", "142.250", "172.217",           # Google services
        "18.184", "52.28", "54.93",               # AWS EU (realistic inter-cloud)
        "203.0.113", "198.51.100"                 # TEST-NET (RFC 5737)
    ]

    # ── VPC network / subnet name pools ──────────────────────────────────────
    _VPC_NAMES = [
        "default", "vpc-prod", "vpc-staging", "vpc-dev",
        "shared-vpc", "data-vpc", "ml-vpc", "services-vpc"
    ]
    _SUBNET_NAMES = [
        "default", "subnet-prod", "subnet-staging", "subnet-workers",
        "subnet-data", "subnet-ml", "subnet-services"
    ]

    # ── Port pools ────────────────────────────────────────────────────────────
    _WELL_KNOWN_PORTS = [22, 80, 443, 3306, 5432, 5672, 6379, 8080, 8443, 9092]
    _PROTOCOLS = ["TCP", "UDP", "ICMP"]
    _PROTOCOL_WEIGHTS = [75, 20, 5]

    def __init__(self, seed: Optional[int] = None):
        """Initialize network generator"""
        super().__init__(seed)
        self.user_agents = self.load_text_file("user_agents.txt")
        if not self.user_agents:
            self.user_agents = self._generate_default_user_agents()

    # ── EXISTING METHODS (unchanged) ──────────────────────────────────────────

    def _generate_default_user_agents(self) -> List[str]:
        """Generate default user agent strings"""
        agents = []

        for version in self.GCLOUD_VERSIONS:
            agents.extend([
                f"google-cloud-sdk gcloud/{version} command/gcloud.bigquery.query invocation-id/abc123 environment/None",
                f"google-cloud-sdk gcloud/{version} command/gcloud.compute.instances.list",
                f"google-cloud-sdk gcloud/{version} command/gcloud.dataproc.jobs.submit.spark",
            ])

        for py_ver in self.PYTHON_VERSIONS:
            for gc_ver in self.GOOGLE_CLOUD_VERSIONS:
                agents.extend([
                    f"google-cloud-bigquery/{gc_ver} google-auth/2.16.0 google-api-core/2.15.0 grpc/1.60.0 gax/2.5.0 gapic/3.12.0 gl-python/{py_ver}",
                    f"google-cloud-dataproc/{gc_ver} gl-python/{py_ver}",
                    f"google-cloud-storage/{gc_ver} gl-python/{py_ver}",
                ])

        agents.extend([
            "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 Chrome/121.0.0.0 Safari/537.36",
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/121.0.0.0 Safari/537.36",
            "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 Chrome/121.0.0.0 Safari/537.36",
        ])

        agents.extend([
            "Terraform/1.6.6 (+https://www.terraform.io) Terraform-Plugin-SDK/2.30.0",
            "Terraform/1.7.0 (+https://www.terraform.io) Terraform-Plugin-SDK/2.31.0",
        ])

        agents.extend([
            "Google-Cloud-Functions/2.8 (GPN:Google Cloud Functions)",
            "Google-Cloud-Run/1.0",
        ])

        return agents

    def generate_user_agent(self, source: Optional[str] = None) -> str:
        """
        Generate realistic user agent string.

        Args:
            source: Hint for user agent type (gcloud, python, web, terraform)
        """
        if source:
            filtered = [ua for ua in self.user_agents if source.lower() in ua.lower()]
            if filtered:
                return random.choice(filtered)
        return random.choice(self.user_agents)

    def generate_region(self, multi_region: bool = False) -> str:
        """Generate GCP region."""
        if multi_region:
            return random.choice(self.MULTI_REGIONS)
        return random.choice(self.GCP_REGIONS)

    def generate_zone(self, region: Optional[str] = None) -> str:
        """Generate GCP zone."""
        if not region or region in self.MULTI_REGIONS:
            region = random.choice([r for r in self.GCP_REGIONS if r not in self.MULTI_REGIONS])
        zone_suffix = random.choice(['a', 'b', 'c', 'f'])
        return f"{region}-{zone_suffix}"

    def generate_caller_network(self) -> str:
        """Generate caller network identifier."""
        patterns = [
            "",
            "//compute.googleapis.com/projects/my-project/global/networks/default",
            "//compute.googleapis.com/projects/my-project/global/networks/vpc-prod",
            "//compute.googleapis.com/projects/shared-vpc/global/networks/shared-vpc",
        ]
        return random.choice(patterns)

    # ── NEW METHODS (added for V2 builders) ───────────────────────────────────

    def generate_ip_address(self, internal: bool = False) -> str:
        """
        Generate a realistic IP address.

        Args:
            internal: If True, return a private RFC 1918 IP (VPC internal).
                      If False, return a realistic external/public IP.

        Returns:
            Dotted-quad IPv4 string e.g. "34.102.45.67" or "10.128.0.5"
        """
        if internal:
            return self._generate_internal_ip()
        return self._generate_external_ip()

    def _generate_internal_ip(self) -> str:
        """Generate a realistic GCP VPC internal IP."""
        prefix = random.choice(self._GCP_INTERNAL_PREFIXES)
        last_octet = random.randint(2, 254)
        return f"{prefix}.{last_octet}"

    def _generate_external_ip(self) -> str:
        """Generate a realistic external/public IP."""
        prefix = random.choice(self._EXTERNAL_PREFIXES)
        # Handle two-octet prefixes like "34.102"
        if prefix.count(".") == 1:
            return f"{prefix}.{random.randint(0, 255)}.{random.randint(1, 254)}"
        # Handle three-octet prefixes like "10.128.0"
        return f"{prefix}.{random.randint(1, 254)}"

    def generate_internal_ip(self) -> str:
        """Convenience alias — always returns an internal IP."""
        return self._generate_internal_ip()

    def generate_external_ip(self) -> str:
        """Convenience alias — always returns an external IP."""
        return self._generate_external_ip()

    def generate_vpc_network(
        self,
        project_id: str = "demo-project",
        name: Optional[str] = None
    ) -> str:
        """
        Generate a fully-qualified VPC network resource URI.

        Args:
            project_id: GCP project ID
            name: Network name (random if not provided)

        Returns:
            e.g. "projects/my-project/global/networks/vpc-prod"
        """
        network_name = name or random.choice(self._VPC_NAMES)
        return f"projects/{project_id}/global/networks/{network_name}"

    def generate_subnet(
        self,
        project_id: str = "demo-project",
        region: Optional[str] = None,
        name: Optional[str] = None
    ) -> str:
        """
        Generate a fully-qualified VPC subnetwork resource URI.

        Args:
            project_id: GCP project ID
            region: GCP region (random if not provided)
            name: Subnet name (random if not provided)

        Returns:
            e.g. "projects/my-project/regions/us-central1/subnetworks/subnet-prod"
        """
        subnet_region = region or self.generate_region()
        subnet_name = name or random.choice(self._SUBNET_NAMES)
        return f"projects/{project_id}/regions/{subnet_region}/subnetworks/{subnet_name}"

    def generate_port(self, well_known: bool = False) -> int:
        """
        Generate a realistic TCP/UDP port number.

        Args:
            well_known: If True, return only well-known service ports.

        Returns:
            Integer port number
        """
        if well_known:
            return random.choice(self._WELL_KNOWN_PORTS)
        # Mix of ephemeral and well-known
        if random.random() < 0.3:
            return random.choice(self._WELL_KNOWN_PORTS)
        return random.randint(1024, 65535)

    def generate_protocol(self) -> str:
        """
        Generate a realistic IP protocol.

        Returns:
            One of: "TCP", "UDP", "ICMP"
        """
        return random.choices(
            self._PROTOCOLS,
            weights=self._PROTOCOL_WEIGHTS
        )[0]

    def generate_mac_address(self) -> str:
        """Generate a realistic MAC address."""
        octets = [random.randint(0, 255) for _ in range(6)]
        # Set locally administered bit, clear multicast bit
        octets[0] = (octets[0] & 0xFE) | 0x02
        return ":".join(f"{o:02x}" for o in octets)

    def generate_bytes_transferred(self) -> int:
        """
        Generate realistic bytes-transferred value for network flow logs.

        Returns:
            Integer bytes — skewed toward small transfers
        """
        ranges = [
            (64, 1_500),              # Single packet to 1 MTU
            (1_500, 65_536),          # Small flows
            (65_536, 10_485_760),     # Medium flows (up to 10 MB)
            (10_485_760, 1_073_741_824)  # Large flows (up to 1 GB)
        ]
        weights = [40, 35, 20, 5]
        low, high = random.choices(ranges, weights=weights)[0]
        return random.randint(low, high)

    def generate_packets_count(self, bytes_count: int) -> int:
        """
        Generate a realistic packet count consistent with byte count.

        Args:
            bytes_count: Total bytes transferred

        Returns:
            Packet count (consistent with ~1400 bytes avg packet size)
        """
        avg_packet_size = random.randint(500, 1400)
        packets = max(1, bytes_count // avg_packet_size)
        # Add ±20% jitter
        jitter = random.uniform(0.8, 1.2)
        return max(1, int(packets * jitter))

    def generate_rtt_ms(self) -> float:
        """
        Generate realistic round-trip time in milliseconds.

        Returns:
            RTT as float (0.5ms – 250ms)
        """
        ranges = [
            (0.5, 5.0),     # Same region
            (5.0, 30.0),    # Same continent
            (30.0, 150.0),  # Cross-continent
            (150.0, 250.0)  # Trans-Pacific / Trans-Atlantic
        ]
        weights = [50, 30, 15, 5]
        low, high = random.choices(ranges, weights=weights)[0]
        return round(random.uniform(low, high), 2)

    def generate_http_status_code(self, error_rate: float = 0.05) -> int:
        """
        Generate a realistic HTTP status code.

        Args:
            error_rate: Probability of returning a 4xx or 5xx code

        Returns:
            HTTP status code integer
        """
        if random.random() < error_rate:
            return random.choices(
                [400, 401, 403, 404, 429, 500, 502, 503, 504],
                weights=[5, 5, 20, 15, 10, 15, 10, 15, 5]
            )[0]
        return random.choices(
            [200, 201, 204, 206, 301, 304],
            weights=[70, 10, 5, 5, 5, 5]
        )[0]

    def generate_latency_ms(self, service: Optional[str] = None) -> int:
        """
        Generate realistic request latency in milliseconds.

        Args:
            service: Service hint to calibrate latency ranges
                     ("storage", "pubsub", "functions", "networking")

        Returns:
            Integer latency in ms
        """
        ranges = {
            "storage": [
                (5, 50),        # Metadata reads
                (50, 500),      # Small object reads
                (500, 5_000),   # Large object reads/writes
            ],
            "pubsub": [
                (1, 10),        # Publish (fast path)
                (10, 100),      # Pull with messages
                (100, 500),     # Empty pull / backoff
            ],
            "functions": [
                (10, 100),      # Warm invocation
                (100, 500),     # Moderate computation
                (500, 30_000),  # Heavy computation / cold start
            ],
            "networking": [
                (1, 5),         # Same-zone
                (5, 20),        # Same-region
                (20, 100),      # Cross-region
            ]
        }
        service_ranges = ranges.get(service or "storage")
        weights = [50, 35, 15]
        low, high = random.choices(service_ranges, weights=weights)[0]
        return random.randint(low, high)
