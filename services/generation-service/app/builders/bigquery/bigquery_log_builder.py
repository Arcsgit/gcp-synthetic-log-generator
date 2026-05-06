"""
Main BigQuery log entry builder.

Orchestrates all the specialized builders to create complete audit logs.
"""

from typing import Dict, Any, Optional, List
from datetime import datetime, timedelta, timezone
import random

from app.builders.base_log_builder import BaseLogBuilder
from app.data.generators.identity_generator import IdentityGenerator
from app.data.generators.network_generator import NetworkGenerator
from app.data.generators.bigquery_data_generator import BigQueryDataGenerator

from .job_builders.query_job_builder import QueryJobBuilder
from .job_builders.load_job_builder import LoadJobBuilder
from .job_builders.extract_job_builder import ExtractJobBuilder
from .job_builders.copy_job_builder import CopyJobBuilder

from .metadata_builders.job_insertion_builder import JobInsertionBuilder
from .metadata_builders.job_change_builder import JobChangeBuilder

from app.models.gcp.bigquery.table_reference import TableReference


class BigQueryLogBuilder(BaseLogBuilder):
    """
    Main builder for BigQuery audit log entries.

    Creates complete, realistic audit logs for all BigQuery operations.
    """

    def __init__(self, project_id: str, seed: Optional[int] = None):
        """
        Initialize BigQuery log builder.

        Args:
            project_id: GCP project ID
            seed: Random seed for reproducibility
        """
        super().__init__(project_id, seed)

        # Initialize generators
        self.identity_gen = IdentityGenerator(project_id, seed)
        self.network_gen = NetworkGenerator(seed)
        self.bq_gen = BigQueryDataGenerator(project_id, seed)

        # Initialize job builders
        self.query_builder = QueryJobBuilder(
            project_id, self.identity_gen, self.network_gen, self.bq_gen, seed
        )
        self.load_builder = LoadJobBuilder(
            project_id, self.identity_gen, self.network_gen, self.bq_gen, seed
        )
        self.extract_builder = ExtractJobBuilder(
            project_id, self.identity_gen, self.network_gen, self.bq_gen, seed
        )
        self.copy_builder = CopyJobBuilder(
            project_id, self.identity_gen, self.network_gen, self.bq_gen, seed
        )

        # Initialize metadata builders
        self.job_insertion_builder = JobInsertionBuilder(project_id)
        self.job_change_builder = JobChangeBuilder(project_id)

    def build(
            self,
            operation: str = "query",
            timestamp: Optional[datetime] = None,
            **kwargs
    ) -> Dict[str, Any]:
        """
        Build complete BigQuery audit log entry.

        Args:
            operation: Operation type (query, load, extract, copy)
            timestamp: Log timestamp (defaults to now)
            **kwargs: Additional parameters for specific operations

        Returns:
            Complete audit log entry
        """
        if not timestamp:
            timestamp = datetime.now(timezone.utc)

        # Route to specific builder based on operation
        if operation == "query":
            return self.build_query_job(timestamp, **kwargs)
        elif operation == "load":
            return self.build_load_job(timestamp, **kwargs)
        elif operation == "extract":
            return self.build_extract_job(timestamp, **kwargs)
        elif operation == "copy":
            return self.build_copy_job(timestamp, **kwargs)
        else:
            raise ValueError(f"Unknown operation type: {operation}")

    def build_query_job(
            self,
            timestamp: datetime,
            query_type: str = "analytics",
            complexity: str = "medium",
            include_insertion: bool = True,
            include_completion: bool = True,
            cache_hit: bool = False,
            should_fail: bool = False
    ) -> List[Dict[str, Any]]:
        """
        Build query job audit log entries.

        Args:
            timestamp: Log timestamp
            query_type: Type of query (analytics, etl, ml, reporting)
            complexity: Query complexity (simple, medium, complex)
            include_insertion: Include job insertion log
            include_completion: Include job completion log
            cache_hit: Whether query hit cache
            should_fail: Whether job should fail

        Returns:
            List of log entries (insertion and/or completion)
        """
        logs = []

        # Generate job reference
        job_ref = self.query_builder.generate_job_reference()

        # Generate principal (user or service account)
        use_sa = random.random() < 0.3  # 30% service accounts
        principal_email, key_name = self.query_builder.generate_principal(use_sa)

        # Generate caller info
        caller_ip, user_agent, caller_network = self.query_builder.generate_caller_info()

        # Build job configuration
        job_config = self.query_builder.build_job_config(
            query_type=query_type,
            complexity=complexity,
            use_cache=cache_hit
        )

        # Job insertion log
        if include_insertion:
            insertion_log = self._build_insertion_log(
                job_ref=job_ref,
                job_config=job_config,
                principal_email=principal_email,
                key_name=key_name,
                caller_ip=caller_ip,
                user_agent=user_agent,
                caller_network=caller_network,
                timestamp=timestamp
            )
            logs.append(insertion_log)

        # Job completion log
        if include_completion:
            # Generate timing (work backwards from completion)
            duration = random.randint(1, 300) if not cache_hit else random.randint(1, 5)
            queue_time = random.randint(0, 10)

            creation_time, start_time, end_time = self.query_builder.generate_timing(
                base_time=timestamp,
                duration_seconds=duration,
                queue_time_seconds=queue_time
            )

            # Determine if job fails
            if should_fail or self.query_builder.should_fail_job():
                job_status = self.query_builder.generate_job_status(
                    state="DONE",
                    error_result=self.query_builder.generate_error_result()
                )
            else:
                job_status = self.query_builder.generate_job_status(state="DONE")

            # Build statistics
            statement_type = self._infer_statement_type(job_config.query.query)
            job_stats = self.query_builder.build_job_statistics(
                creation_time=creation_time,
                start_time=start_time,
                end_time=end_time,
                query_complexity=complexity,
                cache_hit=cache_hit,
                statement_type=statement_type
            )

            completion_log = self._build_completion_log(
                job_ref=job_ref,
                job_config=job_config,
                job_status=job_status,
                job_stats=job_stats,
                principal_email=principal_email,
                key_name=key_name,
                caller_ip=caller_ip,
                user_agent=user_agent,
                caller_network=caller_network,
                timestamp=timestamp
            )
            logs.append(completion_log)

        return logs

    def build_load_job(
            self,
            timestamp: datetime,
            destination_dataset: Optional[str] = None,
            destination_table: Optional[str] = None,
            source_format: str = "CSV",
            num_files: int = 1
    ) -> List[Dict[str, Any]]:
        """
        Build load job audit log entries.

        Args:
            timestamp: Log timestamp
            destination_dataset: Dataset name (generated if not provided)
            destination_table: Table name (generated if not provided)
            source_format: Source file format
            num_files: Number of input files

        Returns:
            List of log entries
        """
        logs = []

        # Generate destination table
        if not destination_dataset:
            destination_dataset = self.bq_gen.get_random_dataset()
        if not destination_table:
            destination_table = self.bq_gen.get_random_table(destination_dataset)

        dest_table = TableReference(
            project_id=self.project_id,
            dataset_id=destination_dataset,
            table_id=destination_table
        )

        # Generate job reference
        job_ref = self.load_builder.generate_job_reference()

        # Generate principal
        use_sa = random.random() < 0.5  # 50% service accounts for load jobs
        principal_email, key_name = self.load_builder.generate_principal(use_sa)

        # Generate caller info
        caller_ip, user_agent, caller_network = self.load_builder.generate_caller_info()

        # Build job configuration
        job_config = self.load_builder.build_job_config(
            destination_table=dest_table,
            source_format=source_format
        )

        # Insertion log
        insertion_log = self._build_insertion_log(
            job_ref=job_ref,
            job_config=job_config,
            principal_email=principal_email,
            key_name=key_name,
            caller_ip=caller_ip,
            user_agent=user_agent,
            caller_network=caller_network,
            timestamp=timestamp
        )
        logs.append(insertion_log)

        # Completion log
        duration = random.randint(10, 600)  # 10s to 10min
        creation_time, start_time, end_time = self.load_builder.generate_timing(
            base_time=timestamp,
            duration_seconds=duration
        )

        job_status = self.load_builder.generate_job_status(state="DONE")
        job_stats = self.load_builder.build_job_statistics(
            creation_time=creation_time,
            start_time=start_time,
            end_time=end_time,
            num_files=num_files
        )

        completion_log = self._build_completion_log(
            job_ref=job_ref,
            job_config=job_config,
            job_status=job_status,
            job_stats=job_stats,
            principal_email=principal_email,
            key_name=key_name,
            caller_ip=caller_ip,
            user_agent=user_agent,
            caller_network=caller_network,
            timestamp=timestamp
        )
        logs.append(completion_log)

        return logs

    def build_extract_job(
            self,
            timestamp: datetime,
            source_dataset: Optional[str] = None,
            source_table: Optional[str] = None,
            destination_format: str = "CSV"
    ) -> List[Dict[str, Any]]:
        """Build extract job audit log entries"""
        logs = []

        # Generate source table
        if not source_dataset:
            source_dataset = self.bq_gen.get_random_dataset()
        if not source_table:
            source_table = self.bq_gen.get_random_table(source_dataset)

        src_table = TableReference(
            project_id=self.project_id,
            dataset_id=source_dataset,
            table_id=source_table
        )

        # Generate job reference
        job_ref = self.extract_builder.generate_job_reference()

        # Generate principal
        use_sa = random.random() < 0.4
        principal_email, key_name = self.extract_builder.generate_principal(use_sa)

        # Generate caller info
        caller_ip, user_agent, caller_network = self.extract_builder.generate_caller_info()

        # Build job configuration
        job_config = self.extract_builder.build_job_config(
            source_table=src_table,
            destination_format=destination_format
        )

        # Insertion log
        insertion_log = self._build_insertion_log(
            job_ref=job_ref,
            job_config=job_config,
            principal_email=principal_email,
            key_name=key_name,
            caller_ip=caller_ip,
            user_agent=user_agent,
            caller_network=caller_network,
            timestamp=timestamp
        )
        logs.append(insertion_log)

        # Completion log
        duration = random.randint(5, 180)
        creation_time, start_time, end_time = self.extract_builder.generate_timing(
            base_time=timestamp,
            duration_seconds=duration
        )

        job_status = self.extract_builder.generate_job_status(state="DONE")
        job_stats = self.extract_builder.build_job_statistics(
            creation_time=creation_time,
            start_time=start_time,
            end_time=end_time
        )

        completion_log = self._build_completion_log(
            job_ref=job_ref,
            job_config=job_config,
            job_status=job_status,
            job_stats=job_stats,
            principal_email=principal_email,
            key_name=key_name,
            caller_ip=caller_ip,
            user_agent=user_agent,
            caller_network=caller_network,
            timestamp=timestamp
        )
        logs.append(completion_log)

        return logs

    def build_copy_job(
            self,
            timestamp: datetime,
            num_source_tables: int = 1
    ) -> List[Dict[str, Any]]:
        """Build copy job audit log entries"""
        logs = []

        # Generate source and destination tables
        dataset = self.bq_gen.get_random_dataset()
        source_tables = []
        for _ in range(num_source_tables):
            table_name = self.bq_gen.get_random_table(dataset)
            source_tables.append(TableReference(
                project_id=self.project_id,
                dataset_id=dataset,
                table_id=table_name
            ))

        dest_table = TableReference(
            project_id=self.project_id,
            dataset_id=dataset,
            table_id=f"{self.bq_gen.get_random_table(dataset)}_copy"
        )

        # Generate job reference
        job_ref = self.copy_builder.generate_job_reference()

        # Generate principal
        use_sa = random.random() < 0.3
        principal_email, key_name = self.copy_builder.generate_principal(use_sa)

        # Generate caller info
        caller_ip, user_agent, caller_network = self.copy_builder.generate_caller_info()

        # Build job configuration
        job_config = self.copy_builder.build_job_config(
            source_tables=source_tables,
            destination_table=dest_table
        )

        # Insertion log
        insertion_log = self._build_insertion_log(
            job_ref=job_ref,
            job_config=job_config,
            principal_email=principal_email,
            key_name=key_name,
            caller_ip=caller_ip,
            user_agent=user_agent,
            caller_network=caller_network,
            timestamp=timestamp
        )
        logs.append(insertion_log)

        # Completion log
        duration = random.randint(2, 60)
        creation_time, start_time, end_time = self.copy_builder.generate_timing(
            base_time=timestamp,
            duration_seconds=duration
        )

        job_status = self.copy_builder.generate_job_status(state="DONE")
        job_stats = self.copy_builder.build_job_statistics(
            creation_time=creation_time,
            start_time=start_time,
            end_time=end_time
        )

        completion_log = self._build_completion_log(
            job_ref=job_ref,
            job_config=job_config,
            job_status=job_status,
            job_stats=job_stats,
            principal_email=principal_email,
            key_name=key_name,
            caller_ip=caller_ip,
            user_agent=user_agent,
            caller_network=caller_network,
            timestamp=timestamp
        )
        logs.append(completion_log)

        return logs

    def _build_insertion_log(
            self,
            job_ref,
            job_config,
            principal_email,
            key_name,
            caller_ip,
            user_agent,
            caller_network,
            timestamp
    ) -> Dict[str, Any]:
        """Build job insertion audit log"""

        resource_name = f"projects/{job_ref.project_id}/jobs/{job_ref.job_id}"

        # Build metadata
        metadata = self.job_insertion_builder.build(
            job_ref=job_ref,
            job_config=job_config,
            principal_email=principal_email,
            timestamp=timestamp
        )

        # Build complete log entry
        log = {
            "protoPayload": {
                "@type": "type.googleapis.com/google.cloud.audit.AuditLog",
                "authenticationInfo": self.build_authentication_info(
                    principal_email=principal_email,
                    service_account_key_name=key_name
                ),
                "authorizationInfo": [
                    self.build_authorization_info(
                        resource=resource_name,
                        permission="bigquery.jobs.create",
                        granted=True,
                        resource_type="bigquery.googleapis.com/Job"
                    )
                ],
                "requestMetadata": self.build_request_metadata(
                    caller_ip=caller_ip,
                    user_agent=user_agent,
                    timestamp=timestamp,
                    caller_network=caller_network
                ),
                "serviceName": "bigquery.googleapis.com",
                "methodName": "google.cloud.bigquery.v2.JobService.InsertJob",
                "resourceName": resource_name,
                "metadata": metadata
            },
            "insertId": self.generate_insert_id(),
            "resource": {
                "type": "bigquery_project",
                "labels": {
                    "project_id": self.project_id,
                    "location": job_ref.location
                }
            },
            "timestamp": self.to_timestamp_string(timestamp),
            "severity": "INFO",
            "logName": f"projects/{self.project_id}/logs/cloudaudit.googleapis.com%2Fdata_access",
            "operation": self.build_operation(
                operation_id=self.generate_operation_id(),
                first=True,
                last=False
            ),
            "receiveTimestamp": self.to_timestamp_string(timestamp)
        }

        return log

    def _build_completion_log(
            self,
            job_ref,
            job_config,
            job_status,
            job_stats,
            principal_email,
            key_name,
            caller_ip,
            user_agent,
            caller_network,
            timestamp
    ) -> Dict[str, Any]:
        """Build job completion audit log"""

        resource_name = f"projects/{job_ref.project_id}/jobs/{job_ref.job_id}"

        # Build metadata
        metadata = self.job_change_builder.build(
            job_ref=job_ref,
            job_config=job_config,
            job_status=job_status,
            job_stats=job_stats,
            before_state="RUNNING",
            after_state=job_status.state
        )

        # Determine severity based on status
        severity = "ERROR" if job_status.error_result else "INFO"

        # Build complete log entry
        log = {
            "protoPayload": {
                "@type": "type.googleapis.com/google.cloud.audit.AuditLog",
                "authenticationInfo": self.build_authentication_info(
                    principal_email=principal_email,
                    service_account_key_name=key_name
                ),
                "requestMetadata": self.build_request_metadata(
                    caller_ip=caller_ip,
                    user_agent=user_agent,
                    timestamp=timestamp,
                    caller_network=caller_network
                ),
                "serviceName": "bigquery.googleapis.com",
                "methodName": "google.cloud.bigquery.v2.JobService.JobCompleted",
                "resourceName": resource_name,
                "metadata": metadata
            },
            "insertId": self.generate_insert_id(),
            "resource": {
                "type": "bigquery_project",
                "labels": {
                    "project_id": self.project_id,
                    "location": job_ref.location
                }
            },
            "timestamp": self.to_timestamp_string(timestamp),
            "severity": severity,
            "logName": f"projects/{self.project_id}/logs/cloudaudit.googleapis.com%2Fdata_access",
            "operation": self.build_operation(
                operation_id=self.generate_operation_id(),
                first=False,
                last=True
            ),
            "receiveTimestamp": self.to_timestamp_string(timestamp)
        }

        return log

    def _infer_statement_type(self, query: str) -> str:
        """Infer SQL statement type from query"""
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
        # else:
        #     return "SELECT"
        query_upper = query.strip().upper()

        for keyword in ("SELECT", "INSERT", "UPDATE", "DELETE", "MERGE", "CREATE"):
            if query_upper.startswith(keyword):
                return keyword

        return "SELECT"
