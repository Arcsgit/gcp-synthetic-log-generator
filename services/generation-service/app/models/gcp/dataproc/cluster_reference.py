"""
DataProc cluster reference model.
"""

from dataclasses import dataclass
from typing import Dict, Any


@dataclass
class ClusterReference:
    """
    Reference to a DataProc cluster.

    Based on: https://cloud.google.com/dataproc/docs/reference/rest/v1/ClusterReference
    """

    project_id: str
    """GCP project ID"""

    cluster_name: str
    """Cluster name"""

    region: str = "us-central1"
    """GCP region"""

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary"""
        return {
            "projectId": self.project_id,
            "clusterName": self.cluster_name,
            "region": self.region
        }

    def to_string(self) -> str:
        """
        Convert to string format.

        Format: projects/{project}/regions/{region}/clusters/{cluster}

        Returns:
            String representation
        """
        return f"projects/{self.project_id}/regions/{self.region}/clusters/{self.cluster_name}"

    @classmethod
    def from_string(cls, reference_string: str) -> "ClusterReference":
        """
        Parse cluster reference string.

        Args:
            reference_string: Cluster reference string

        Returns:
            ClusterReference object
        """
        # Format: projects/{project}/regions/{region}/clusters/{cluster}
        parts = reference_string.split("/")

        if len(parts) != 6 or parts[0] != "projects":
            raise ValueError(f"Invalid cluster reference: {reference_string}")

        return cls(
            project_id=parts[1],
            region=parts[3],
            cluster_name=parts[5]
        )

    def __str__(self) -> str:
        """String representation"""
        return self.to_string()

    def __repr__(self) -> str:
        """Developer representation"""
        return f"ClusterReference({self.project_id}/{self.region}/{self.cluster_name})"
