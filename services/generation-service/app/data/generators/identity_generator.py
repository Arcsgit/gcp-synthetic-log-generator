"""
Generator for identity-related data (users, service accounts, IPs).
"""

import random
from typing import List, Optional
from .base_data_generator import BaseDataGenerator


class IdentityGenerator(BaseDataGenerator):
    """Generates realistic identity and authentication data"""

    # Common company domains
    COMPANY_DOMAINS = [
        "example.com", "acme.com", "bigcorp.com", "techstart.io",
        "dataops.ai", "cloudnative.dev", "enterprise.net", "startup.co"
    ]

    # Common first names
    FIRST_NAMES = [
        "Alice", "Bob", "Charlie", "David", "Emma", "Frank",
        "Grace", "Henry", "Iris", "Jack", "Kate", "Liam",
        "Maria", "Nathan", "Olivia", "Paul", "Quinn", "Rachel",
        "Sam", "Tina", "Uma", "Victor", "Wendy", "Xander",
        "Yara", "Zack"
    ]

    # Common last names
    LAST_NAMES = [
        "Smith", "Johnson", "Williams", "Brown", "Jones", "Garcia",
        "Miller", "Davis", "Rodriguez", "Martinez", "Hernandez",
        "Lopez", "Wilson", "Anderson", "Thomas", "Taylor", "Moore",
        "Jackson", "Martin", "Lee", "Thompson", "White", "Harris"
    ]

    # Service account types
    SERVICE_ACCOUNT_TYPES = [
        "compute", "dataflow", "cloudbuild", "cloudrun", "appengine",
        "bigquery", "dataproc", "functions", "scheduler", "composer"
    ]

    def __init__(self, project_id: str, seed: Optional[int] = None):
        """
        Initialize identity generator.

        Args:
            project_id: GCP project ID
            seed: Random seed for reproducibility
        """
        super().__init__(seed)
        self.project_id = project_id
        self._user_cache: List[str] = []
        self._service_account_cache: List[str] = []

    def generate_user_email(self) -> str:
        """
        Generate realistic user email.

        Returns:
            User email address
        """
        first = random.choice(self.FIRST_NAMES).lower()
        last = random.choice(self.LAST_NAMES).lower()
        domain = random.choice(self.COMPANY_DOMAINS)

        # Common email patterns
        patterns = [
            f"{first}.{last}@{domain}",
            f"{first}{last}@{domain}",
            f"{first[0]}{last}@{domain}",
            f"{first}.{last}{random.randint(1, 99)}@{domain}",
        ]

        email = random.choice(patterns)
        self._user_cache.append(email)
        return email

    def generate_service_account_email(self, service_type: Optional[str] = None) -> str:
        """
        Generate realistic service account email.

        Args:
            service_type: Type of service account (compute, dataflow, etc.)

        Returns:
            Service account email
        """
        if not service_type:
            service_type = random.choice(self.SERVICE_ACCOUNT_TYPES)

        # Format: service-id-random@project-id.iam.gserviceaccount.com
        random_id = random.randint(100000000000, 999999999999)

        patterns = [
            f"{service_type}-sa-{random_id}@{self.project_id}.iam.gserviceaccount.com",
            f"{random_id}-compute@developer.gserviceaccount.com",
            f"{self.project_id}@appspot.gserviceaccount.com",
        ]

        email = random.choice(patterns)
        self._service_account_cache.append(email)
        return email

    def generate_service_account_key_name(self, email: str) -> str:
        """
        Generate service account key resource name.

        Args:
            email: Service account email

        Returns:
            Full key resource name
        """
        key_id = self.generate_id(length=40)
        return f"projects/{self.project_id}/serviceAccounts/{email}/keys/{key_id}"

    def generate_ip_address(self, internal: bool = False) -> str:
        """
        Generate realistic IP address.

        Args:
            internal: If True, generate internal IP (10.x, 172.x, 192.168.x)

        Returns:
            IP address string
        """
        if internal:
            # Internal IP ranges
            patterns = [
                lambda: f"10.{random.randint(0, 255)}.{random.randint(0, 255)}.{random.randint(1, 254)}",
                lambda: f"172.{random.randint(16, 31)}.{random.randint(0, 255)}.{random.randint(1, 254)}",
                lambda: f"192.168.{random.randint(0, 255)}.{random.randint(1, 254)}",
            ]
            return random.choice(patterns)()
        else:
            # Public IP (avoid reserved ranges)
            return f"{random.randint(1, 223)}.{random.randint(0, 255)}.{random.randint(0, 255)}.{random.randint(1, 254)}"

    def get_random_user(self) -> str:
        """Get random user from cache or generate new one"""
        if self._user_cache and random.random() > 0.3:
            return random.choice(self._user_cache)
        return self.generate_user_email()

    def get_random_service_account(self) -> str:
        """Get random service account from cache or generate new one"""
        if self._service_account_cache and random.random() > 0.3:
            return random.choice(self._service_account_cache)
        return self.generate_service_account_email()
