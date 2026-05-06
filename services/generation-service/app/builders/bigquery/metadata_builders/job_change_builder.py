"""
Builder for JobChange metadata.

Creates the detailed metadata section for job completion events.
"""

from typing import Dict, Any, Optional

from app.models.gcp.bigquery.job_reference import JobReference
from app.models.gcp.bigquery.job_configuration import JobConfiguration
from app.models.gcp.bigquery.job_status import JobStatus
from app.models.gcp.bigquery.job_statistics import JobStatistics


class JobChangeBuilder:
    """Builds JobChange metadata for audit logs"""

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
            job_status: JobStatus,
            job_stats: JobStatistics,
            before_state: str = "PENDING",
            after_state: str = "DONE"
    ) -> Dict[str, Any]:
        """
        Build JobChange metadata.

        Args:
            job_ref: Job reference
            job_config: Job configuration
            job_status: Job status
            job_stats: Job statistics
            before_state: Job state before change
            after_state: Job state after change

        Returns:
            JobChange metadata dictionary
        """
        job_name = f"projects/{job_ref.project_id}/jobs/{job_ref.job_id}"

        metadata = {
            "@type": "type.googleapis.com/google.cloud.audit.BigQueryAuditMetadata",
            "jobChange": {
                "before": before_state,
                "after": after_state,
                "job": {
                    "jobName": job_name,
                    "jobConfig": self._build_job_config_metadata(job_config),
                    "jobStats": self._build_job_stats_metadata(job_stats),
                    "jobStatus": self._build_job_status_metadata(job_status)
                }
            }
        }

        return metadata

    def _build_job_config_metadata(
            self,
            job_config: JobConfiguration
    ) -> Dict[str, Any]:
        """Build job config section"""
        config = {
            "type": job_config.job_type,
            "labels": job_config.labels or {}
        }

        # Add type-specific config (similar to JobInsertionBuilder)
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

    def _build_job_stats_metadata(
            self,
            job_stats: JobStatistics
    ) -> Dict[str, Any]:
        """Build job stats section"""
        stats = {
            "createTime": self._ms_to_timestamp(job_stats.creation_time),
            "startTime": self._ms_to_timestamp(job_stats.start_time),
            "endTime": self._ms_to_timestamp(job_stats.end_time),
            "totalSlotMs": str(job_stats.total_slot_ms)
        }

        # Add type-specific stats
        if job_stats.query:
            qs = job_stats.query
            stats["queryStats"] = {
                "totalProcessedBytes": str(qs.total_bytes_processed),
                "totalBilledBytes": str(qs.total_bytes_billed),
                "billingTier": qs.billing_tier,
                "outputRowCount": str(qs.output_row_count),
                "cacheHit": qs.cache_hit
            }

            if qs.referenced_tables:
                stats["queryStats"]["referencedTables"] = [
                    t.to_string() for t in qs.referenced_tables
                ]

        elif job_stats.load:
            ls = job_stats.load
            stats["loadStats"] = {
                "totalOutputBytes": str(ls.output_bytes),
                "totalOutputRows": str(ls.output_rows)
            }

        elif job_stats.extract:
            es = job_stats.extract
            stats["extractStats"] = {
                "totalInputRows": str(es.input_rows)
            }

        return stats

    def _build_job_status_metadata(
            self,
            job_status: JobStatus
    ) -> Dict[str, Any]:
        """Build job status section"""
        status = {
            "jobState": job_status.state
        }

        if job_status.error_result:
            error = job_status.error_result
            status["errorResult"] = {
                "reason": error.reason,
                "location": error.location,
                "message": error.message
            }

        return status

    def _infer_statement_type(self, query: str) -> str:
        """Infer SQL statement type"""
        query_upper = query.strip().upper()

        if query_upper.startswith("SELECT"):
            return "SELECT"
        elif query_upper.startswith("INSERT"):
            return "INSERT"
        elif query_upper.startswith("UPDATE"):
            return "UPDATE"
        elif query_upper.startswith("DELETE"):
            return "DELETE"
        elif query_upper.startswith("MERGE"):
            return "MERGE"
        elif query_upper.startswith("CREATE"):
            return "CREATE"
        elif query_upper.startswith("ALTER"):
            return "ALTER"
        elif query_upper.startswith("DROP"):
            return "DROP"
        else:
            return "SELECT"

    def _ms_to_timestamp(self, ms: int) -> str:
        """Convert milliseconds to RFC3339 timestamp"""
        from datetime import datetime
        dt = datetime.fromtimestamp(ms / 1000.0)
        return dt.strftime("%Y-%m-%dT%H:%M:%S.%fZ")
