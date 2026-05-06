"""
Cluster operation metadata builder for DataProc.
"""

from typing import Dict, Any, Optional
from datetime import datetime
import random

from app.data.generators.dataproc_data_generator import DataProcDataGenerator


class ClusterOperationMetadataBuilder:
    """
    Builds cluster operation metadata for DataProc audit logs.
    """

    def __init__(self, project_id: str, region: str = "us-central1", seed: int = None):
        """Initialize builder"""
        self.project_id = project_id
        self.region = region
        self.dataproc_gen = DataProcDataGenerator(project_id, seed)

    def build_cluster_create(
            self,
            cluster_name: str,
            timestamp: datetime
    ) -> Dict[str, Any]:
        """
        Build cluster creation metadata.

        Args:
            cluster_name: Cluster name
            timestamp: Creation timestamp

        Returns:
            Cluster creation metadata
        """
        cluster_config = self._generate_cluster_config()

        return {
            "@type": "type.googleapis.com/google.cloud.audit.DataprocAuditMetadata",
            "clusterCreate": {
                "cluster": {
                    "clusterName": cluster_name,
                    "projectId": self.project_id,
                    "region": self.region,
                    "config": cluster_config,
                    "status": {
                        "state": "CREATING",
                        "stateStartTime": timestamp.replace(tzinfo=None).isoformat() + "Z"
                    },
                    "labels": {
                        "environment": random.choice(["production", "staging", "development"]),
                        "team": random.choice(["data-engineering", "analytics"]),
                        "autoscaling": "enabled"
                    },
                    "clusterUuid": self.dataproc_gen.generate_id(length=32)
                }
            }
        }

    def build_cluster_delete(
            self,
            cluster_name: str,
            timestamp: datetime
    ) -> Dict[str, Any]:
        """
        Build cluster deletion metadata.

        Args:
            cluster_name: Cluster name
            timestamp: Deletion timestamp

        Returns:
            Cluster deletion metadata
        """
        return {
            "@type": "type.googleapis.com/google.cloud.audit.DataprocAuditMetadata",
            "clusterDelete": {
                "clusterName": cluster_name,
                "projectId": self.project_id,
                "region": self.region,
                "clusterUuid": self.dataproc_gen.generate_id(length=32)
            }
        }

    def build_cluster_update(
            self,
            cluster_name: str,
            operation: str,
            timestamp: datetime
    ) -> Dict[str, Any]:
        """
        Build cluster update metadata (e.g., scaling).

        Args:
            cluster_name: Cluster name
            operation: Update operation
            timestamp: Update timestamp

        Returns:
            Cluster update metadata
        """
        return {
            "@type": "type.googleapis.com/google.cloud.audit.DataprocAuditMetadata",
            "clusterUpdate": {
                "clusterName": cluster_name,
                "projectId": self.project_id,
                "region": self.region,
                "operation": operation,
                "timestamp": timestamp.replace(tzinfo=None).isoformat() + "Z"
            }
        }

    def _generate_cluster_config(self) -> Dict[str, Any]:
        """Generate realistic cluster configuration"""
        num_workers = random.choice([2, 4, 8, 16, 32])
        machine_type = random.choice([
            "n1-standard-4",
            "n1-standard-8",
            "n1-highmem-8",
            "n2-standard-4"
        ])

        return {
            "masterConfig": {
                "numInstances": 1,
                "machineTypeUri": f"https://www.googleapis.com/compute/v1/projects/{self.project_id}/zones/{self.region}-a/machineTypes/{machine_type}",
                "diskConfig": {
                    "bootDiskSizeGb": 500,
                    "bootDiskType": "pd-standard"
                }
            },
            "workerConfig": {
                "numInstances": num_workers,
                "machineTypeUri": f"https://www.googleapis.com/compute/v1/projects/{self.project_id}/zones/{self.region}-a/machineTypes/{machine_type}",
                "diskConfig": {
                    "bootDiskSizeGb": 500,
                    "bootDiskType": "pd-standard"
                }
            },
            "softwareConfig": {
                "imageVersion": random.choice(["2.0-debian10", "2.1-debian11", "2.2-debian11"]),
                "properties": {
                    "spark:spark.executor.memory": "4g",
                    "spark:spark.driver.memory": "4g",
                    "spark:spark.dynamicAllocation.enabled": "true"
                },
                "optionalComponents": ["JUPYTER", "ZEPPELIN"]
            },
            "autoscalingConfig": {
                "policyUri": f"projects/{self.project_id}/regions/{self.region}/autoscalingPolicies/default-policy"
            }
        }
