"""
Job completion metadata builder for DataProc.
"""

from typing import Dict, Any, Optional
from datetime import datetime

from app.data.generators.dataproc_data_generator import DataProcDataGenerator


class JobCompletionMetadataBuilder:
    """
    Builds job completion metadata for DataProc audit logs.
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
            timestamps: Dict[str, str],
            metrics: Dict[str, Any],
            final_status: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Build job completion metadata.

        Args:
            job_reference: Job reference
            job_config: Job configuration
            placement: Job placement
            labels: Job labels
            timestamps: Job timestamps
            metrics: Job metrics
            final_status: Final job status

        Returns:
            Job completion metadata dictionary
        """
        # Build status history
        status_history = self._build_status_history(timestamps, final_status)

        return {
            "@type": "type.googleapis.com/google.cloud.audit.DataprocAuditMetadata",
            "jobCompletion": {
                "job": {
                    "reference": job_reference,
                    "placement": placement,
                    "status": final_status,
                    "statusHistory": status_history,
                    "jobConfiguration": job_config,
                    "labels": labels,
                    "metrics": metrics,
                    "submittedBy": f"user@{self.project_id}.iam.gserviceaccount.com",
                    "driverControlFilesUri": f"gs://{self.project_id}-dataproc-staging/jobs/{job_reference['jobId']}/",
                    "driverOutputResourceUri": f"gs://{self.project_id}-dataproc-staging/jobs/{job_reference['jobId']}/driveroutput"
                }
            }
        }

    def _build_status_history(
            self,
            timestamps: Dict[str, str],
            final_status: Dict[str, Any]
    ) -> list:
        """Build job status history"""
        history = []

        # PENDING state
        if "submitTime" in timestamps:
            history.append({
                "state": "PENDING",
                "stateStartTime": timestamps["submitTime"]
            })

        # SETUP_DONE state
        if "setupDoneTime" in timestamps:
            history.append({
                "state": "SETUP_DONE",
                "stateStartTime": timestamps["setupDoneTime"]
            })

        # RUNNING state
        if "startTime" in timestamps:
            history.append({
                "state": "RUNNING",
                "stateStartTime": timestamps["startTime"]
            })

        # Final state
        if "endTime" in timestamps:
            history.append(final_status)

        return history
