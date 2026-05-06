"""BigQuery job reference models"""

from dataclasses import dataclass
from typing import Optional, Dict, Any


@dataclass
class JobReference:
    """
    Reference to a BigQuery job.

    Based on: https://cloud.google.com/bigquery/docs/reference/rest/v2/JobReference
    """

    project_id: str
    """Project ID that owns the job"""

    job_id: str
    """Job ID (unique within project and location)"""

    location: str = "US"
    """Geographic location where the job runs"""

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary"""
        return {
            "projectId": self.project_id,
            "jobId": self.job_id,
            "location": self.location,
        }

    @property
    def full_job_id(self) -> str:
        """Get full job ID in format: project_id:location.job_id"""
        return f"{self.project_id}:{self.location}.{self.job_id}"

    @property
    def resource_name(self) -> str:
        """Get full resource name"""
        return f"projects/{self.project_id}/jobs/{self.job_id}"
