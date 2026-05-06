"""
Main DataProc log builder - orchestrates all job types.
"""

from typing import Dict, Any, List, Optional
from datetime import datetime, timedelta, timezone
import random
import uuid

from app.builders.dataproc.job_builders.spark_job_builder import SparkJobBuilder
from app.builders.dataproc.job_builders.pyspark_job_builder import PySparkJobBuilder
from app.builders.dataproc.job_builders.hadoop_job_builder import HadoopJobBuilder
from app.builders.dataproc.job_builders.hive_job_builder import HiveJobBuilder
from app.builders.dataproc.metadata_builders.job_submission_builder import JobSubmissionMetadataBuilder
from app.builders.dataproc.metadata_builders.job_completion_builder import JobCompletionMetadataBuilder
from app.builders.dataproc.metadata_builders.cluster_operation_builder import ClusterOperationMetadataBuilder
from app.data.generators.identity_generator import IdentityGenerator
from app.data.generators.network_generator import NetworkGenerator


class DataProcLogBuilder:
    """
    Main builder for DataProc audit logs.

    Generates realistic DataProc job and cluster operation logs.
    """

    def __init__(
            self,
            project_id: str,
            region: str = "us-central1",
            seed: int = None
    ):
        """
        Initialize DataProc log builder.

        Args:
            project_id: GCP project ID
            region: GCP region
            seed: Random seed for reproducibility
        """
        self.project_id = project_id
        self.region = region
        self.seed = seed

        # Initialize job builders
        self.spark_builder = SparkJobBuilder(project_id, region, seed)
        self.pyspark_builder = PySparkJobBuilder(project_id, region, seed)
        self.hadoop_builder = HadoopJobBuilder(project_id, region, seed)
        self.hive_builder = HiveJobBuilder(project_id, region, seed)

        # Initialize metadata builders
        self.submission_builder = JobSubmissionMetadataBuilder(project_id, seed)
        self.completion_builder = JobCompletionMetadataBuilder(project_id, seed)
        self.cluster_builder = ClusterOperationMetadataBuilder(project_id, region, seed)

        # Initialize generators
        self.identity_gen = IdentityGenerator(project_id, seed)  # ✅ FIXED: Added project_id
        self.network_gen = NetworkGenerator(seed)

        if seed:
            random.seed(seed)

    def build(
            self,
            operation: str,
            timestamp: datetime = None,
            job_type: str = "spark",
            complexity: str = "medium",
            cluster_name: str = None,
            should_fail: bool = False
    ) -> List[Dict[str, Any]]:
        """
        Build DataProc audit logs.

        Args:
            operation: Operation type (job, cluster_create, cluster_delete)
            timestamp: Base timestamp
            job_type: Job type (spark, pyspark, hadoop, hive)
            complexity: Job complexity
            cluster_name: Cluster name
            should_fail: Whether operation should fail

        Returns:
            List of audit log entries
        """
        if not timestamp:
            timestamp = datetime.now(timezone.utc)

        if operation == "job":
            return self.build_job(timestamp, job_type, complexity, cluster_name, should_fail)
        elif operation == "cluster_create":
            return self.build_cluster_create(timestamp, cluster_name)
        elif operation == "cluster_delete":
            return self.build_cluster_delete(timestamp, cluster_name)
        elif operation == "cluster_update":
            return self.build_cluster_update(timestamp, cluster_name, "SCALE")
        else:
            raise ValueError(f"Unknown operation: {operation}")

    def build_job(
            self,
            timestamp: datetime,
            job_type: str = "spark",
            complexity: str = "medium",
            cluster_name: str = None,
            should_fail: bool = False
    ) -> List[Dict[str, Any]]:
        """
        Build job submission and completion logs.

        Args:
            timestamp: Base timestamp
            job_type: Job type
            complexity: Job complexity
            cluster_name: Cluster name
            should_fail: Whether job should fail

        Returns:
            List of [submission_log, completion_log]
        """
        # Select appropriate builder
        builder_map = {
            "spark": self.spark_builder,
            "pyspark": self.pyspark_builder,
            "hadoop": self.hadoop_builder,
            "hive": self.hive_builder
        }

        builder = builder_map.get(job_type.lower(), self.spark_builder)

        # Generate job configuration
        job_config = builder.build_job_config(complexity=complexity)

        # Generate job reference
        job_reference = builder.generate_job_reference()
        job_id = job_reference["jobId"]

        # Generate placement
        placement = builder.generate_placement(cluster_name)

        # Generate labels
        labels = builder.generate_labels(job_type)

        # Calculate execution time
        execution_time_ms = builder.calculate_execution_time(complexity)

        # Generate timestamps
        timestamps = builder.generate_timestamps(timestamp, execution_time_ms)

        # Generate metrics
        if job_type.lower() in ["spark", "pyspark"]:
            spark_metrics = builder.build_spark_metrics(complexity, execution_time_ms)
            num_executors = spark_metrics.get("numExecutors", 4)
            yarn_metrics = builder.build_yarn_metrics(num_executors, complexity)

            metrics = {
                "sparkMetrics": spark_metrics,
                "yarnMetrics": yarn_metrics
            }
        elif job_type.lower() == "hadoop":
            metrics = {
                "hadoopMetrics": builder.build_hadoop_metrics(complexity, execution_time_ms)
            }
        else:
            metrics = {}

        # Generate final status
        final_state = "ERROR" if should_fail else "DONE"
        final_status = builder.generate_job_status(final_state, should_fail)
        final_status["stateStartTime"] = timestamps["endTime"]

        # Build submission log
        submission_log = self._build_submission_log(
            job_reference,
            job_config,
            placement,
            labels,
            timestamps["submitTime"],
            job_type
        )

        # Build completion log
        completion_log = self._build_completion_log(
            job_reference,
            job_config,
            placement,
            labels,
            timestamps,
            metrics,
            final_status,
            job_type
        )

        return [submission_log, completion_log]

    def build_cluster_create(
            self,
            timestamp: datetime,
            cluster_name: str = None
    ) -> List[Dict[str, Any]]:
        """
        Build cluster creation log.

        Args:
            timestamp: Creation timestamp
            cluster_name: Cluster name

        Returns:
            List with single log entry
        """
        if not cluster_name:
            cluster_name = self.spark_builder.dataproc_gen.generate_cluster_name()

        # Build metadata
        metadata = self.cluster_builder.build_cluster_create(cluster_name, timestamp)

        # Build log entry
        log_entry = self._build_base_log_entry(
            timestamp=timestamp,
            method_name="google.cloud.dataproc.v1.ClusterController.CreateCluster",
            resource_name=f"projects/{self.project_id}/regions/{self.region}/clusters/{cluster_name}",
            severity="INFO"
        )

        log_entry["protoPayload"]["metadata"] = metadata

        return [log_entry]

    def build_cluster_delete(
            self,
            timestamp: datetime,
            cluster_name: str = None
    ) -> List[Dict[str, Any]]:
        """
        Build cluster deletion log.

        Args:
            timestamp: Deletion timestamp
            cluster_name: Cluster name

        Returns:
            List with single log entry
        """
        if not cluster_name:
            cluster_name = self.spark_builder.dataproc_gen.get_random_cluster()

        # Build metadata
        metadata = self.cluster_builder.build_cluster_delete(cluster_name, timestamp)

        # Build log entry
        log_entry = self._build_base_log_entry(
            timestamp=timestamp,
            method_name="google.cloud.dataproc.v1.ClusterController.DeleteCluster",
            resource_name=f"projects/{self.project_id}/regions/{self.region}/clusters/{cluster_name}",
            severity="INFO"
        )

        log_entry["protoPayload"]["metadata"] = metadata

        return [log_entry]

    def build_cluster_update(
            self,
            timestamp: datetime,
            cluster_name: str = None,
            operation: str = "SCALE"
    ) -> List[Dict[str, Any]]:
        """
        Build cluster update log.

        Args:
            timestamp: Update timestamp
            cluster_name: Cluster name
            operation: Update operation

        Returns:
            List with single log entry
        """
        if not cluster_name:
            cluster_name = self.spark_builder.dataproc_gen.get_random_cluster()

        # Build metadata
        metadata = self.cluster_builder.build_cluster_update(cluster_name, operation, timestamp)

        # Build log entry
        log_entry = self._build_base_log_entry(
            timestamp=timestamp,
            method_name="google.cloud.dataproc.v1.ClusterController.UpdateCluster",
            resource_name=f"projects/{self.project_id}/regions/{self.region}/clusters/{cluster_name}",
            severity="INFO"
        )

        log_entry["protoPayload"]["metadata"] = metadata

        return [log_entry]

    def _build_submission_log(
            self,
            job_reference: Dict[str, Any],
            job_config: Dict[str, Any],
            placement: Dict[str, Any],
            labels: Dict[str, str],
            submit_time: str,
            job_type: str
    ) -> Dict[str, Any]:
        """Build job submission log"""
        submit_dt = datetime.fromisoformat(submit_time.replace('Z', '+00:00'))

        # Build metadata
        metadata = self.submission_builder.build(
            job_reference,
            job_config,
            placement,
            labels,
            submit_dt
        )

        # Build log entry
        log_entry = self._build_base_log_entry(
            timestamp=submit_dt,
            method_name="google.cloud.dataproc.v1.JobController.SubmitJob",
            resource_name=f"projects/{self.project_id}/regions/{self.region}/jobs/{job_reference['jobId']}",
            severity="INFO"
        )

        log_entry["protoPayload"]["metadata"] = metadata
        log_entry["operation"] = {
            "id": f"operations/{uuid.uuid4().hex}",
            "producer": "dataproc.googleapis.com",
            "first": True,
            "last": False
        }

        return log_entry

    def _build_completion_log(
            self,
            job_reference: Dict[str, Any],
            job_config: Dict[str, Any],
            placement: Dict[str, Any],
            labels: Dict[str, str],
            timestamps: Dict[str, str],
            metrics: Dict[str, Any],
            final_status: Dict[str, Any],
            job_type: str
    ) -> Dict[str, Any]:
        """Build job completion log"""
        end_dt = datetime.fromisoformat(timestamps["endTime"].replace('Z', '+00:00'))

        # Build metadata
        metadata = self.completion_builder.build(
            job_reference,
            job_config,
            placement,
            labels,
            timestamps,
            metrics,
            final_status
        )

        # Determine severity based on final status
        severity = "ERROR" if final_status["state"] == "ERROR" else "INFO"

        # Build log entry
        log_entry = self._build_base_log_entry(
            timestamp=end_dt,
            method_name="google.cloud.dataproc.v1.JobController.JobCompleted",
            resource_name=f"projects/{self.project_id}/regions/{self.region}/jobs/{job_reference['jobId']}",
            severity=severity
        )

        log_entry["protoPayload"]["metadata"] = metadata
        log_entry["operation"] = {
            "id": f"operations/{uuid.uuid4().hex}",
            "producer": "dataproc.googleapis.com",
            "first": False,
            "last": True
        }

        # Add status if error
        if severity == "ERROR":
            log_entry["protoPayload"]["status"] = {
                "code": 3,  # INVALID_ARGUMENT
                "message": final_status.get("errorMessage", "Job execution failed")
            }

        return log_entry

    def _build_base_log_entry(
            self,
            timestamp: datetime,
            method_name: str,
            resource_name: str,
            severity: str = "INFO"
    ) -> Dict[str, Any]:
        """Build base audit log entry structure"""

        user_email = self.identity_gen.generate_user_email()
        caller_ip = self.identity_gen.generate_ip_address(internal=False)
        user_agent = self.network_gen.generate_user_agent(source="gcloud")

        insert_id = uuid.uuid4().hex
        receive_timestamp = timestamp + timedelta(milliseconds=random.randint(100, 500))

        # ✅ Helper function to format timestamps
        def format_ts(dt: datetime) -> str:
            return dt.replace(tzinfo=None).isoformat() + "Z"

        return {
            "protoPayload": {
                "@type": "type.googleapis.com/google.cloud.audit.AuditLog",
                "authenticationInfo": {
                    "principalEmail": user_email,
                    "principalSubject": f"user:{user_email}"
                },
                "authorizationInfo": [
                    {
                        "resource": resource_name,
                        "permission": self._get_permission(method_name),
                        "granted": True,
                        "resourceAttributes": {
                            "service": "dataproc",
                            "name": resource_name,
                            "type": "dataproc.job" if "Job" in method_name else "dataproc.cluster"
                        }
                    }
                ],
                "requestMetadata": {
                    "callerIp": caller_ip,
                    "callerSuppliedUserAgent": user_agent,
                    "requestAttributes": {
                        "time": format_ts(timestamp),  # ✅ FIXED
                        "auth": {}
                    },
                    "destinationAttributes": {}
                },
                "serviceName": "dataproc.googleapis.com",
                "methodName": method_name,
                "resourceName": resource_name
            },
            "insertId": insert_id,
            "resource": {
                "type": "cloud_dataproc_cluster",
                "labels": {
                    "project_id": self.project_id,
                    "region": self.region,
                    "cluster_name": self._extract_cluster_name(resource_name)
                }
            },
            "timestamp": format_ts(timestamp),  # ✅ FIXED
            "severity": severity,
            "logName": f"projects/{self.project_id}/logs/cloudaudit.googleapis.com%2Factivity",
            "receiveTimestamp": format_ts(receive_timestamp)  # ✅ FIXED
        }

    def _get_permission(self, method_name: str) -> str:
        """Get permission for method"""
        if "SubmitJob" in method_name:
            return "dataproc.jobs.create"
        elif "JobCompleted" in method_name:
            return "dataproc.jobs.get"
        elif "CreateCluster" in method_name:
            return "dataproc.clusters.create"
        elif "DeleteCluster" in method_name:
            return "dataproc.clusters.delete"
        elif "UpdateCluster" in method_name:
            return "dataproc.clusters.update"
        else:
            return "dataproc.operations.get"

    def _extract_cluster_name(self, resource_name: str) -> str:
        """Extract cluster name from resource name"""
        # Format: projects/{project}/regions/{region}/clusters/{cluster}
        # or: projects/{project}/regions/{region}/jobs/{job}
        parts = resource_name.split("/")
        if len(parts) >= 6:
            return parts[-1]  # Last part is cluster or job name
        return "unknown"
