"""
DataProc job reference model.
"""

from dataclasses import dataclass
from typing import Dict, Any


@dataclass
class JobReference:
    """
    Reference to a DataProc job.

    Based on: https://cloud.google.com/dataproc/docs/reference/rest/v1/JobReference
    """

    project_id: str
    """GCP project ID"""

    job_id: str
    """Job ID"""

    region: str = "us-central1"
    """GCP region"""

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary"""
        return {
            "projectId": self.project_id,
            "jobId": self.job_id,
            "region": self.region
        }

    def to_string(self) -> str:
        """
        Convert to string format.

        Format: projects/{project}/regions/{region}/jobs/{job}

        Returns:
            String representation
        """
        return f"projects/{self.project_id}/regions/{self.region}/jobs/{self.job_id}"

    @classmethod
    def from_string(cls, reference_string: str) -> "JobReference":
        """Parse job reference string"""
        parts = reference_string.split("/")

        if len(parts) != 6 or parts[0] != "projects":
            raise ValueError(f"Invalid job reference: {reference_string}")

        return cls(
            project_id=parts[1],
            region=parts[3],
            job_id=parts[5]
        )

    def __str__(self) -> str:
        """String representation"""
        return self.to_string()

    def __repr__(self) -> str:
        """Developer representation"""
        return f"JobReference({self.project_id}/{self.region}/{self.job_id})"
