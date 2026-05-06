"""
Job submission metadata builder for DataProc.
"""

from typing import Dict, Any, Optional
from datetime import datetime

from app.data.generators.dataproc_data_generator import DataProcDataGenerator


class JobSubmissionMetadataBuilder:
    """
    Builds job submission metadata for DataProc audit logs.
    """

    def __init__(self, project_id: str, seed: int = None):
        """Initialize builder"""
        self.project_id = project_id
        self.dataproc_gen = DataProcDataGenerator(project_id, seed)

    def build(
            self,
            job_reference: Dict[str, Any],
            job_config: Dict[str, Any],
            placement: Dict[str, Any],
            labels: Dict[str, str],
            submit_time: datetime
    ) -> Dict[str, Any]:
        """
        Build job submission metadata.

        Args:
            job_reference: Job reference
            job_config: Job configuration
            placement: Job placement
            labels: Job labels
            submit_time: Submission time

        Returns:
            Job submission metadata dictionary
        """
        return {
            "@type": "type.googleapis.com/google.cloud.audit.DataprocAuditMetadata",
            "jobSubmission": {
                "job": {
                    "reference": job_reference,
                    "placement": placement,
                    "status": {
                        "state": "PENDING",
                        "stateStartTime": submit_time.replace(tzinfo=None).isoformat() + "Z"
                    },
                    "statusHistory": [],
                    "jobConfiguration": job_config,
                    "labels": labels,
                    "driverControlFilesUri": f"gs://{self.project_id}-dataproc-staging/jobs/{job_reference['jobId']}/",
                    "driverOutputResourceUri": f"gs://{self.project_id}-dataproc-staging/jobs/{job_reference['jobId']}/driveroutput"
                }
            }
        }
