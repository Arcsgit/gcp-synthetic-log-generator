"""
Base job builder for DataProc jobs.
"""

from abc import ABC, abstractmethod
from typing import Dict, Any, Optional
from datetime import datetime, timedelta, timezone
import random

from app.data.generators.dataproc_data_generator import DataProcDataGenerator
from app.data.generators.identity_generator import IdentityGenerator
from app.data.generators.network_generator import NetworkGenerator


class BaseDataProcJobBuilder(ABC):
    """
    Abstract base class for DataProc job builders.

    Provides common functionality for all job types.
    """

    def __init__(
            self,
            project_id: str,
            region: str = "us-central1",
            seed: int = None
    ):
        """
        Initialize base job builder.

        Args:
            project_id: GCP project ID
            region: GCP region
            seed: Random seed for reproducibility
        """
        self.project_id = project_id
        self.region = region
        self.seed = seed

        # Initialize generators
        self.dataproc_gen = DataProcDataGenerator(project_id, seed)
        self.identity_gen = IdentityGenerator(seed)
        self.network_gen = NetworkGenerator(seed)

        if seed:
            random.seed(seed)

    @abstractmethod
    def build_job_config(self, **kwargs) -> Dict[str, Any]:
        """
        Build job configuration.

        Must be implemented by subclasses.
        """
        pass

    def generate_job_reference(self, job_id: str = None) -> Dict[str, Any]:
        """
        Generate job reference.

        Args:
            job_id: Job ID (auto-generated if None)

        Returns:
            Job reference dictionary
        """
        if not job_id:
            job_id = self.dataproc_gen.generate_job_id()

        return {
            "projectId": self.project_id,
            "jobId": job_id,
            "region": self.region
        }

    def generate_cluster_reference(self, cluster_name: str = None) -> Dict[str, Any]:
        """
        Generate cluster reference.

        Args:
            cluster_name: Cluster name (auto-generated if None)

        Returns:
            Cluster reference dictionary
        """
        if not cluster_name:
            cluster_name = self.dataproc_gen.get_random_cluster()

        return {
            "projectId": self.project_id,
            "clusterName": cluster_name,
            "region": self.region
        }

    def generate_job_status(
            self,
            state: str = "DONE",
            should_fail: bool = False
    ) -> Dict[str, Any]:
        """
        Generate job status.

        Args:
            state: Job state
            should_fail: Whether job should fail

        Returns:
            Job status dictionary
        """
        status = {
            "state": state,
            "stateStartTime": datetime.now(timezone.utc).replace(tzinfo=None).isoformat() + "Z"
        }

        if should_fail and state == "ERROR":
            errors = [
                "Job execution failed: Out of memory error in executor",
                "Job execution failed: Unable to read input data",
                "Job execution failed: Insufficient resources",
                "Job execution failed: Timeout waiting for resources",
                "Job execution failed: Data format mismatch"
            ]
            status["errorMessage"] = random.choice(errors)
            status["errorCode"] = random.choice([1, 2, 3, 4, 5])

        return status

    def generate_placement(self, cluster_name: str = None) -> Dict[str, Any]:
        """
        Generate job placement.

        Args:
            cluster_name: Cluster name

        Returns:
            Placement dictionary
        """
        cluster_ref = self.generate_cluster_reference(cluster_name)

        return {
            "clusterName": cluster_ref["clusterName"],
            "clusterUuid": self.dataproc_gen.generate_id(length=32)
        }

    def generate_labels(self, job_type: str) -> Dict[str, str]:
        """
        Generate job labels.

        Args:
            job_type: Job type

        Returns:
            Labels dictionary
        """
        labels = {
            "job-type": job_type.lower(),
            "environment": random.choice(["production", "staging", "development"]),
            "team": random.choice(["data-engineering", "analytics", "ml-ops"]),
            "cost-center": random.choice(["engineering", "data", "analytics"])
        }

        return labels

    def calculate_execution_time(self, complexity: str = "medium") -> int:
        """
        Calculate realistic execution time in milliseconds.

        Args:
            complexity: Job complexity

        Returns:
            Execution time in milliseconds
        """
        time_ranges = {
            "simple": (10000, 120000),  # 10s - 2min
            "medium": (120000, 600000),  # 2min - 10min
            "complex": (600000, 3600000)  # 10min - 1hr
        }

        min_time, max_time = time_ranges.get(complexity, time_ranges["medium"])
        return random.randint(min_time, max_time)

    def generate_timestamps(
            self,
            base_time: datetime,
            execution_time_ms: int
    ) -> Dict[str, str]:
        """
        Generate job timestamps.

        Args:
            base_time: Base timestamp
            execution_time_ms: Execution time in milliseconds

        Returns:
            Dictionary with timestamps
        """
        # Job submission time
        submit_time = base_time

        # Status changes
        setup_duration = random.randint(5000, 15000)  # 5-15s

        setup_done_time = submit_time + timedelta(milliseconds=setup_duration)
        start_time = setup_done_time + timedelta(milliseconds=random.randint(1000, 5000))
        end_time = start_time + timedelta(milliseconds=execution_time_ms)

        return {
            "submitTime": submit_time.replace(tzinfo=None).isoformat() + "Z",
            "setupDoneTime": setup_done_time.replace(tzinfo=None).isoformat() + "Z",
            "startTime": start_time.replace(tzinfo=None).isoformat() + "Z",
            "endTime": end_time.replace(tzinfo=None).isoformat() + "Z"
        }
