"""
Base job builder for BigQuery jobs.

Shared logic for all job types (query, load, extract, copy).
"""

from abc import ABC, abstractmethod
from typing import Dict, Any, Optional, List
from datetime import datetime, timedelta, timezone
import random

from app.models.gcp.bigquery.job_reference import JobReference
from app.models.gcp.bigquery.job_status import JobStatus, ErrorResult
from app.models.gcp.bigquery.job_statistics import JobStatistics
from app.data.generators.identity_generator import IdentityGenerator
from app.data.generators.network_generator import NetworkGenerator
from app.data.generators.bigquery_data_generator import BigQueryDataGenerator


class BaseJobBuilder(ABC):
    """
    Abstract base for building BigQuery job entries.

    Handles common job logic (status, timing, authentication, etc.)
    """

    def __init__(
            self,
            project_id: str,
            identity_gen: IdentityGenerator,
            network_gen: NetworkGenerator,
            bq_gen: BigQueryDataGenerator,
            seed: Optional[int] = None
    ):
        """
        Initialize job builder.

        Args:
            project_id: GCP project ID
            identity_gen: Identity generator instance
            network_gen: Network generator instance
            bq_gen: BigQuery data generator instance
            seed: Random seed
        """
        self.project_id = project_id
        self.identity_gen = identity_gen
        self.network_gen = network_gen
        self.bq_gen = bq_gen

        if seed:
            random.seed(seed)

    @abstractmethod
    def build_job_config(self, **kwargs) -> Dict[str, Any]:
        """
        Build job configuration specific to job type.

        Must be implemented by subclasses.
        """
        pass

    @abstractmethod
    def build_job_statistics(
            self,
            creation_time: int,
            start_time: int,
            end_time: int,
            **kwargs
    ) -> JobStatistics:
        """
        Build job statistics specific to job type.

        Must be implemented by subclasses.
        """
        pass

    def generate_job_reference(
            self,
            location: Optional[str] = None
    ) -> JobReference:
        """
        Generate job reference.

        Args:
            location: BigQuery location (US, EU, etc.)

        Returns:
            JobReference instance
        """
        if not location:
            location = self.network_gen.generate_region(multi_region=True)

        job_id = f"job_{self.bq_gen.generate_id(length=20)}"

        return JobReference(
            project_id=self.project_id,
            job_id=job_id,
            location=location
        )

    def generate_job_status(
            self,
            state: str = "DONE",
            error_result: Optional[ErrorResult] = None
    ) -> JobStatus:
        """
        Generate job status.

        Args:
            state: Job state (PENDING, RUNNING, DONE)
            error_result: Optional error for failed jobs

        Returns:
            JobStatus instance
        """
        return JobStatus(
            state=state,
            error_result=error_result
        )

    def generate_timing(
            self,
            base_time: datetime,
            duration_seconds: Optional[int] = None,
            queue_time_seconds: Optional[int] = None
    ) -> tuple[int, int, int]:
        """
        Generate realistic job timing (creation, start, end).

        Args:
            base_time: Base timestamp for job completion
            duration_seconds: Job execution duration
            queue_time_seconds: Time spent in queue

        Returns:
            Tuple of (creation_time_ms, start_time_ms, end_time_ms)
        """
        # Default durations if not specified
        if duration_seconds is None:
            duration_seconds = random.randint(1, 300)  # 1-300 seconds

        if queue_time_seconds is None:
            queue_time_seconds = random.randint(0, 10)  # 0-10 seconds queue

        # Work backwards from end time
        end_time = base_time
        start_time = end_time - timedelta(seconds=duration_seconds)
        creation_time = start_time - timedelta(seconds=queue_time_seconds)

        return (
            int(creation_time.timestamp() * 1000),
            int(start_time.timestamp() * 1000),
            int(end_time.timestamp() * 1000)
        )

    def generate_principal(
            self,
            use_service_account: bool = False
    ) -> tuple[str, Optional[str]]:
        """
        Generate principal (user or service account).

        Args:
            use_service_account: If True, generate service account

        Returns:
            Tuple of (email, optional_key_name)
        """
        if use_service_account:
            email = self.identity_gen.get_random_service_account()
            key_name = self.identity_gen.generate_service_account_key_name(email)
            return email, key_name
        else:
            email = self.identity_gen.get_random_user()
            return email, None

    def generate_caller_info(self) -> tuple[str, str, str]:
        """
        Generate caller IP, user agent, and network.

        Returns:
            Tuple of (ip, user_agent, network)
        """
        # 80% public IP, 20% internal
        is_internal = random.random() < 0.2
        caller_ip = self.identity_gen.generate_ip_address(internal=is_internal)

        user_agent = self.network_gen.generate_user_agent()
        caller_network = self.network_gen.generate_caller_network()

        return caller_ip, user_agent, caller_network

    def build_authorization_info_list(
            self,
            job_ref: JobReference,
            permissions: List[str]
    ) -> List[Dict[str, Any]]:
        """
        Build list of authorization info entries.

        Args:
            job_ref: Job reference
            permissions: List of permissions to check

        Returns:
            List of authorizationInfo dictionaries
        """
        auth_list = []

        for permission in permissions:
            resource = f"projects/{job_ref.project_id}/jobs/{job_ref.job_id}"

            auth_list.append({
                "resource": resource,
                "permission": permission,
                "granted": True,
                "resourceAttributes": {
                    "service": "bigquery",
                    "name": resource,
                    "type": "bigquery.job"
                }
            })

        return auth_list

    def should_fail_job(self, failure_rate: float = 0.05) -> bool:
        """
        Determine if job should fail (for realistic error generation).

        Args:
            failure_rate: Probability of failure (0.0 to 1.0)

        Returns:
            True if job should fail
        """
        return random.random() < failure_rate

    def generate_error_result(self, error_type: str = "random") -> ErrorResult:
        """
        Generate realistic error result.

        Args:
            error_type: Type of error or "random"

        Returns:
            ErrorResult instance
        """
        error_messages = self.bq_gen.load_json_file("error_messages.json")
        bq_errors = error_messages.get("bigquery", {})

        if error_type == "random":
            error_type = random.choice([
                "notFound", "accessDenied", "invalid",
                "rateLimitExceeded", "timeout"
            ])

        messages = bq_errors.get(error_type, ["Unknown error occurred"])
        message = random.choice(messages)

        # Format message with realistic values
        message = message.format(
            project=self.project_id,
            dataset=self.bq_gen.get_random_dataset(),
            table=self.bq_gen.get_random_table(self.bq_gen.get_random_dataset()),
            job_id=f"job_{self.bq_gen.generate_id(length=16)}",
            column_name=random.choice(["user_id", "timestamp", "amount", "status"])
        )

        reason_map = {
            "notFound": "notFound",
            "accessDenied": "accessDenied",
            "invalid": "invalidQuery",
            "rateLimitExceeded": "rateLimitExceeded",
            "timeout": "timeout",
            "quotaExceeded": "quotaExceeded"
        }

        return ErrorResult(
            reason=reason_map.get(error_type, "backendError"),
            location="",
            message=message
        )
