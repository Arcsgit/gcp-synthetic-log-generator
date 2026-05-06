"""
Builder for JobInsertion metadata.

Creates the detailed metadata section for job insertion events.
"""

from typing import Dict, Any, Optional
from datetime import datetime

from app.models.gcp.bigquery.job_reference import JobReference
from app.models.gcp.bigquery.job_configuration import JobConfiguration


class JobInsertionBuilder:
    """Builds JobInsertion metadata for audit logs"""

    def __init__(self, project_id: str):
        """
        Initialize builder.

        Args:
            project_id: GCP project ID
        """
        self.project_id = project_id

    def build(
            self,
            job_ref: JobReference,
            job_config: JobConfiguration,
            principal_email: str,
            timestamp: datetime
    ) -> Dict[str, Any]:
        """
        Build JobInsertion metadata.

        Args:
            job_ref: Job reference
            job_config: Job configuration
            principal_email: Email of user who submitted job
            timestamp: Job insertion timestamp

        Returns:
            JobInsertion metadata dictionary
        """
        job_name = f"projects/{job_ref.project_id}/jobs/{job_ref.job_id}"

        metadata = {
            "@type": "type.googleapis.com/google.cloud.audit.BigQueryAuditMetadata",
            "jobInsertion": {
                "job": {
                    "jobName": job_name,
                    "jobConfig": self._build_job_config_metadata(job_config),
                    "jobStats": {
                        "createTime": timestamp.strftime("%Y-%m-%dT%H:%M:%S.%fZ"),
                        "startTime": timestamp.strftime("%Y-%m-%dT%H:%M:%S.%fZ")
                    },
                    "jobStatus": {
                        "jobState": "PENDING"
                    }
                },
                "reason": "JOB_INSERT_REQUEST"
            }
        }

        return metadata

    def _build_job_config_metadata(
            self,
            job_config: JobConfiguration
    ) -> Dict[str, Any]:
        """
        Build job config section for metadata.

        Args:
            job_config: Job configuration

        Returns:
            Job config metadata
        """
        config = {
            "type": job_config.job_type,
            "labels": job_config.labels or {}
        }

        # Add type-specific config
        if job_config.query:
            config["queryConfig"] = {
                "query": job_config.query.query,
                "destinationTable": job_config.query.destination_table.to_string() if job_config.query.destination_table else None,
                "createDisposition": job_config.query.create_disposition,
                "writeDisposition": job_config.query.write_disposition,
                "statementType": self._infer_statement_type(job_config.query.query),
                "priority": job_config.query.priority
            }

        elif job_config.load:
            dest = job_config.load.destination_table
            config["loadConfig"] = {
                "sourceUris": job_config.load.source_uris,
                "destinationTable": dest.to_string(),
                "createDisposition": job_config.load.create_disposition,
                "writeDisposition": job_config.load.write_disposition,
                "sourceFormat": job_config.load.source_format
            }

        elif job_config.extract:
            src = job_config.extract.source_table
            config["extractConfig"] = {
                "destinationUris": job_config.extract.destination_uris,
                "sourceTable": src.to_string(),
                "destinationFormat": job_config.extract.destination_format
            }

        elif job_config.copy:
            config["copyConfig"] = {
                "sourceTables": [t.to_string() for t in job_config.copy.source_tables],
                "destinationTable": job_config.copy.destination_table.to_string(),
                "createDisposition": job_config.copy.create_disposition,
                "writeDisposition": job_config.copy.write_disposition
            }

        return config

    def _infer_statement_type(self, query: str) -> str:
        """
        Infer SQL statement type from query.

        Args:
            query: SQL query string

        Returns:
            Statement type (SELECT, INSERT, UPDATE, etc.)
        """
        # query_upper = query.strip().upper()
        #
        # if query_upper.startswith("SELECT"):
        #     return "SELECT"
        # elif query_upper.startswith("INSERT"):
        #     return "INSERT"
        # elif query_upper.startswith("UPDATE"):
        #     return "UPDATE"
        # elif query_upper.startswith("DELETE"):
        #     return "DELETE"
        # elif query_upper.startswith("MERGE"):
        #     return "MERGE"
        # elif query_upper.startswith("CREATE"):
        #     return "CREATE"
        # elif query_upper.startswith("ALTER"):
        #     return "ALTER"
        # elif query_upper.startswith("DROP"):
        #     return "DROP"
        # else:
        #     return "SELECT"
        query_upper = query.strip().upper()

        for keyword in ("SELECT", "INSERT", "UPDATE", "DELETE", "MERGE", "CREATE", "ALTER", "DROP"):
            if query_upper.startswith(keyword):
                return keyword

        return "SELECT"
