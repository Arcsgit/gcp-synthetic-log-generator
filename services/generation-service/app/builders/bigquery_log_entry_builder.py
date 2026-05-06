from datetime import datetime, timedelta
from faker import Faker
import uuid
import random
from typing import Optional, Dict, Any, List

from app.models.common.log_entry import LogEntry
from app.models.enums.bigquery_event_type import BigQueryEventType
from app.models.enums.timestamp_pattern import TimestampPattern
from app.utils.timestamp_generator import TimestampGenerator
from app.utils.error_injector import ErrorInjector
from app.utils.sql_query_generator import SqlQueryGenerator

# Import BigQuery models
from app.models.bigquery.job_status import JobStatus, JobState, ErrorInfo
from app.models.bigquery.job_config import (
    JobConfig, QueryConfig, LoadConfig, ExtractConfig, StatementType
)
from app.models.bigquery.job_statistics import JobStatistics, TableReference, QueryStatistics, LoadStatistics
from app.models.bigquery.job_change import JobChange, Job, JobName
from app.models.bigquery.table_data_read import TableDataRead
from app.models.bigquery.table_data_change import TableDataChange
from app.models.bigquery.audit_metadata import (
    BigQueryAuditMetadata, DatasetChange, DatasetInfo, TableCreation, TableInfo
)
from app.models.bigquery.proto_payload import (
    ProtoPayload, AuthenticationInfo, RequestMetadata, RequestAttributes,
    AuthorizationInfo, Status, ServiceData
)


class BigQueryLogEntryBuilder:
    """Builder for creating BigQuery audit log entries using Pydantic models"""

    def __init__(
            self,
            error_rate: float = 0.05,
            warning_rate: float = 0.10,
            timestamp_pattern: TimestampPattern = TimestampPattern.STEADY_STREAM,
            time_range_minutes: int = 60,
            seed: int = None
    ):
        self.faker = Faker()
        if seed:
            Faker.seed(seed)
            random.seed(seed)

        self.error_rate = error_rate
        self.warning_rate = warning_rate
        self.timestamp_generator = TimestampGenerator(timestamp_pattern, time_range_minutes)
        self.error_injector = ErrorInjector(error_rate)
        self.sql_generator = SqlQueryGenerator()

    def build_log_entry(self, event_type: BigQueryEventType) -> LogEntry:
        """Build a complete BigQuery log entry using Pydantic models"""
        timestamp = self.timestamp_generator.generate()
        receive_timestamp = timestamp + timedelta(milliseconds=random.randint(50, 500))
        severity = self._determine_severity(event_type)
        inject_error = severity == "ERROR"

        project_id = self._generate_project_id()
        dataset_id = self._generate_dataset_id()
        location = self._generate_location()

        # Build proto payload using models
        proto_payload = self._build_proto_payload(
            event_type, project_id, dataset_id, location, inject_error, timestamp
        )

        return LogEntry(
            timestamp=timestamp,
            receive_timestamp=receive_timestamp,
            log_name=self._generate_log_name(event_type, project_id),
            severity=severity,
            insert_id=str(uuid.uuid4()),
            resource=self._build_resource(event_type, project_id, dataset_id, location),
            trace=str(uuid.uuid4()),
            span_id=str(random.randint(1000000000000000, 9999999999999999)),
            labels=self._generate_labels(),
            proto_payload=proto_payload.dict(by_alias=True, exclude_none=True)
        )

    def _build_proto_payload(
            self,
            event_type: BigQueryEventType,
            project_id: str,
            dataset_id: str,
            location: str,
            inject_error: bool,
            timestamp: datetime
    ) -> ProtoPayload:
        """Build ProtoPayload using Pydantic models"""

        # Build authentication info
        auth_info = AuthenticationInfo(
            principal_email=self._generate_principal_email(),
            service_account_delegation_info=[]
        )

        # Build request metadata
        request_metadata = RequestMetadata(
            caller_ip=self.faker.ipv4(),
            caller_supplied_user_agent=self._generate_user_agent(),
            request_attributes=RequestAttributes(
                time=(timestamp + timedelta(hours=1)).replace(tzinfo=None).isoformat() + "Z",
                reason=self.faker.hexify(text="^^^^^^^^^^^^^^^^^^^^^^^^")
            )
        )

        # Build authorization info
        authorization_info = [
            AuthorizationInfo(
                permission=random.choice([
                    "bigquery.jobs.create",
                    "bigquery.tables.getData",
                    "bigquery.datasets.get"
                ]),
                granted=True,
                resource_attributes={
                    "service": "bigquery.googleapis.com",
                    "name": f"projects/{project_id}/datasets/{dataset_id}"
                }
            ).dict(by_alias=True, exclude_none=True)
        ]

        # Build status
        if inject_error:
            status = Status(
                code=random.choice([3, 5, 7, 13]),
                message=self._generate_error_message()
            )
        else:
            status = Status(code=0)

        # Build metadata based on event type
        metadata = self._build_metadata(
            event_type, project_id, dataset_id, location, inject_error, timestamp
        )

        return ProtoPayload(
            method_name=event_type.get_method_name(),
            resource_name=self._generate_resource_name(event_type, project_id, dataset_id),
            authentication_info=auth_info,
            authorization_info=authorization_info,
            request_metadata=request_metadata,
            status=status,
            service_data=ServiceData(),
            metadata=metadata
        )

    def _build_metadata(
            self,
            event_type: BigQueryEventType,
            project_id: str,
            dataset_id: str,
            location: str,
            inject_error: bool,
            timestamp: datetime
    ) -> BigQueryAuditMetadata:
        """Build BigQueryAuditMetadata using Pydantic models"""

        if event_type == BigQueryEventType.QUERY_JOB:
            return BigQueryAuditMetadata(
                job_change=self._build_query_job_change(
                    project_id, dataset_id, location, inject_error, timestamp
                )
            )
        elif event_type == BigQueryEventType.LOAD_JOB:
            return BigQueryAuditMetadata(
                job_change=self._build_load_job_change(
                    project_id, dataset_id, location, inject_error, timestamp
                )
            )
        elif event_type == BigQueryEventType.EXTRACT_JOB:
            return BigQueryAuditMetadata(
                job_change=self._build_extract_job_change(
                    project_id, dataset_id, location, inject_error, timestamp
                )
            )
        elif event_type == BigQueryEventType.TABLE_READ:
            return BigQueryAuditMetadata(
                table_data_read=self._build_table_data_read(project_id)
            )
        elif event_type == BigQueryEventType.TABLE_CHANGE:
            return BigQueryAuditMetadata(
                table_data_change=self._build_table_data_change(project_id)
            )
        elif event_type == BigQueryEventType.DATASET_OPERATION:
            return BigQueryAuditMetadata(
                dataset_change=self._build_dataset_change(project_id, dataset_id)
            )

        return BigQueryAuditMetadata()

    def _build_query_job_change(
            self,
            project_id: str,
            dataset_id: str,
            location: str,
            inject_error: bool,
            timestamp: datetime
    ) -> JobChange:
        """Build query job change using models"""
        job_id = str(uuid.uuid4())

        # Job name
        job_name = JobName(
            project_id=project_id,
            job_id=job_id,
            location=location
        )

        # Query config
        query = self.sql_generator.generate_select_query()
        query_config = QueryConfig(
            query=query,
            statement_type=StatementType.SELECT,
            destination_table=f"{project_id}.{dataset_id}.{self.faker.word()}_table",
            default_dataset=f"{project_id}.{dataset_id}",
            priority=random.choice(["INTERACTIVE", "BATCH"]),
            use_query_cache=random.choice([True, False]),
            use_legacy_sql=False,
            create_disposition="CREATE_IF_NEEDED",
            write_disposition=random.choice(["WRITE_TRUNCATE", "WRITE_APPEND"])
        )

        # Job config
        job_config = JobConfig(
            type="QUERY",
            query_config=query_config,
            labels={"env": random.choice(["prod", "dev"])}
        )

        # Job statistics (if not error)
        job_stats = None if inject_error else self._build_job_statistics(timestamp)

        # Job status
        if inject_error:
            job_status = JobStatus(
                state=JobState.FAILED,
                error_result=ErrorInfo(
                    reason="invalidQuery",
                    location="query",
                    message="Syntax error: Unexpected identifier at [1:15]"
                )
            )
        else:
            job_status = JobStatus(state=JobState.DONE)

        # Complete job
        job = Job(
            job_name=job_name,
            job_config=job_config,
            job_stats=job_stats,
            job_status=job_status
        )

        return JobChange(
            before=random.choice(["PENDING", "RUNNING"]),
            after="FAILED" if inject_error else "DONE",
            job=job
        )

    def _build_load_job_change(
            self,
            project_id: str,
            dataset_id: str,
            location: str,
            inject_error: bool,
            timestamp: datetime
    ) -> JobChange:
        """Build load job change"""
        job_id = str(uuid.uuid4())

        job_name = JobName(
            project_id=project_id,
            job_id=job_id,
            location=location
        )

        # Load config
        bucket = self._generate_bucket_name()
        load_config = LoadConfig(
            source_uris=[f"gs://{bucket}/data/*.json"],
            destination_table=f"{project_id}.{dataset_id}.{self.faker.word()}_table",
            source_format=random.choice(["CSV", "JSON", "AVRO", "PARQUET"]),
            autodetect=True,
            write_disposition="WRITE_APPEND",
            create_disposition="CREATE_IF_NEEDED"
        )

        job_config = JobConfig(
            type="LOAD",
            load_config=load_config
        )

        # Job statistics
        job_stats = None if inject_error else JobStatistics(
            create_time=timestamp - timedelta(minutes=5),
            start_time=timestamp - timedelta(minutes=4),
            end_time=timestamp,
            total_slot_ms=random.randint(10000, 100000),
            load_stats=LoadStatistics(
                total_output_bytes=random.randint(1_000_000_000, 10_000_000_000),
                output_rows=random.randint(100_000, 10_000_000)
            )
        )

        job_status = JobStatus(
            state=JobState.FAILED if inject_error else JobState.DONE,
            error_result=ErrorInfo(
                reason="invalidSchema",
                message="Schema mismatch"
            ) if inject_error else None
        )

        job = Job(
            job_name=job_name,
            job_config=job_config,
            job_stats=job_stats,
            job_status=job_status
        )

        return JobChange(
            before="RUNNING",
            after="FAILED" if inject_error else "DONE",
            job=job
        )

    def _build_extract_job_change(
            self,
            project_id: str,
            dataset_id: str,
            location: str,
            inject_error: bool,
            timestamp: datetime
    ) -> JobChange:
        """Build extract job change"""
        job_id = str(uuid.uuid4())

        job_name = JobName(
            project_id=project_id,
            job_id=job_id,
            location=location
        )

        bucket = self._generate_bucket_name()
        extract_config = ExtractConfig(
            source_table=f"{project_id}.{dataset_id}.{self.faker.word()}_table",
            destination_uris=[f"gs://{bucket}/export/*.csv"],
            destination_format=random.choice(["CSV", "JSON", "AVRO"]),
            compression=random.choice(["NONE", "GZIP", "SNAPPY"])
        )

        job_config = JobConfig(
            type="EXTRACT",
            extract_config=extract_config
        )

        job_stats = None if inject_error else JobStatistics(
            create_time=timestamp - timedelta(minutes=3),
            start_time=timestamp - timedelta(minutes=2),
            end_time=timestamp,
            total_slot_ms=random.randint(5000, 50000)
        )

        job_status = JobStatus(
            state=JobState.FAILED if inject_error else JobState.DONE
        )

        job = Job(
            job_name=job_name,
            job_config=job_config,
            job_stats=job_stats,
            job_status=job_status
        )

        return JobChange(
            before="RUNNING",
            after="FAILED" if inject_error else "DONE",
            job=job
        )

    def _build_table_data_read(self, project_id: str) -> TableDataRead:
        """Build table data read event"""
        return TableDataRead(
            reason=random.choice(["JOB", "TABLEDATA_LIST", "GET"]),
            job_name=f"projects/{project_id}/jobs/{uuid.uuid4()}",
            fields=[self.faker.word() for _ in range(random.randint(3, 10))]
        )

    def _build_table_data_change(self, project_id: str) -> TableDataChange:
        """Build table data change event"""
        return TableDataChange(
            reason=random.choice(["JOB", "STREAMING_API", "QUERY"]),
            job_name=f"projects/{project_id}/jobs/{uuid.uuid4()}",
            inserted_rows_count=random.randint(100, 100000),
            deleted_rows_count=random.randint(0, 1000),
            updated_rows_count=random.randint(0, 5000),
            truncated=False
        )

    def _build_dataset_change(self, project_id: str, dataset_id: str) -> DatasetChange:
        """Build dataset change event"""
        return DatasetChange(
            reason=random.choice(["CREATE", "UPDATE", "DELETE"]),
            dataset=DatasetInfo(
                project_id=project_id,
                dataset_id=dataset_id
            )
        )

    def _build_job_statistics(self, end_time: datetime) -> JobStatistics:
        """Build job statistics"""
        create_time = end_time - timedelta(minutes=random.randint(5, 60))
        start_time = create_time + timedelta(seconds=random.randint(5, 30))

        return JobStatistics(
            create_time=create_time,
            start_time=start_time,
            end_time=end_time,
            total_slot_ms=random.randint(10000, 1000000),
            total_processed_bytes=random.randint(1_000_000_000, 100_000_000_000),
            total_billed_bytes=random.randint(1_000_000_000, 100_000_000_000),
            billing_tier=1,
            query_output_row_count=random.randint(100, 1_000_000),
            referenced_tables=[
                TableReference(
                    project_id=self._generate_project_id(),
                    dataset_id=self._generate_dataset_id(),
                    table_id=self.faker.word() + "_table"
                )
                for _ in range(random.randint(1, 3))
            ],
            query_stats=QueryStatistics(
                total_processed_bytes=random.randint(1_000_000_000, 100_000_000_000),
                total_billed_bytes=random.randint(1_000_000_000, 100_000_000_000),
                billing_tier=1,
                output_row_count=random.randint(100, 1_000_000),
                cache_hit=random.choice([True, False])
            )
        )

    # Helper methods
    def _determine_severity(self, event_type: BigQueryEventType) -> str:
        """Determine log severity"""
        rand = random.random()
        if rand < self.error_rate:
            return "ERROR"
        elif rand < self.error_rate + self.warning_rate:
            return "WARNING"
        return "INFO"

    def _generate_project_id(self) -> str:
        prefixes = ["prod", "dev", "staging", "analytics", "ml"]
        return f"{random.choice(prefixes)}-project-{random.randint(100000, 999999)}"

    def _generate_dataset_id(self) -> str:
        names = ["analytics", "sales", "warehouse", "staging", "raw_data"]
        return f"{random.choice(names)}_dataset"

    def _generate_location(self) -> str:
        return random.choice(["us-central1", "us-east1", "europe-west1", "asia-southeast1"])

    def _generate_principal_email(self) -> str:
        if random.random() < 0.3:
            return f"{self.faker.word()}-sa@{self._generate_project_id()}.iam.gserviceaccount.com"
        return self.faker.email()

    def _generate_user_agent(self) -> str:
        agents = [
            "google-cloud-sdk gcloud/450.0.0",
            "google-cloud-bigquery/3.4.0",
            "Mozilla/5.0 (compatible; GoogleCloudConsole/1.0)"
        ]
        return random.choice(agents)

    def _generate_bucket_name(self) -> str:
        return f"{self.faker.word()}-{random.choice(['data', 'staging', 'backup'])}-bucket"

    def _generate_error_message(self) -> str:
        messages = [
            "Access Denied: BigQuery BigQuery: Permission bigquery.tables.getData denied",
            "Not found: Table was not found in location",
            "Invalid query: Syntax error at [1:15]",
            "Quota exceeded: Your project exceeded quota for daily usage"
        ]
        return random.choice(messages)

    def _generate_log_name(self, event_type: BigQueryEventType, project_id: str) -> str:
        log_type = "activity" if event_type == BigQueryEventType.DATASET_OPERATION else "data_access"
        return f"projects/{project_id}/logs/cloudaudit.googleapis.com%2F{log_type}"

    def _build_resource(
            self,
            event_type: BigQueryEventType,
            project_id: str,
            dataset_id: str,
            location: str
    ) -> dict:
        if event_type == BigQueryEventType.DATASET_OPERATION:
            resource_type = "bigquery_dataset"
            labels = {
                "project_id": project_id,
                "dataset_id": dataset_id
            }
        else:
            resource_type = "bigquery_project"
            labels = {
                "project_id": project_id,
                "location": location
            }

        return {
            "type": resource_type,
            "labels": labels
        }

    def _generate_resource_name(
            self,
            event_type: BigQueryEventType,
            project_id: str,
            dataset_id: str
    ) -> str:
        if event_type in [BigQueryEventType.QUERY_JOB, BigQueryEventType.LOAD_JOB, BigQueryEventType.EXTRACT_JOB]:
            return f"projects/{project_id}/jobs/{uuid.uuid4()}"
        elif event_type in [BigQueryEventType.TABLE_READ, BigQueryEventType.TABLE_CHANGE]:
            return f"projects/{project_id}/datasets/{dataset_id}/tables/{self.faker.word()}_table"
        else:
            return f"projects/{project_id}/datasets/{dataset_id}"

    def _generate_labels(self) -> dict:
        return {
            "environment": random.choice(["prod", "dev", "staging"]),
            "team": random.choice(["data-eng", "analytics", "ml-ops"])
        }
