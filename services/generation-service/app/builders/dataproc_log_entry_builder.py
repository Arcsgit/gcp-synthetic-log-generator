from datetime import datetime, timedelta
from faker import Faker
import uuid
import random
from typing import Optional, Dict, Any, List

from app.models.common.log_entry import LogEntry
from app.models.enums.dataproc_event_type import DataprocEventType, DataprocJobType, DataprocJobState, DataprocErrorType
from app.models.enums.timestamp_pattern import TimestampPattern
from app.utils.timestamp_generator import TimestampGenerator
from app.utils.error_injector import ErrorInjector


class DataprocLogEntryBuilder:
    """Ultra-detailed builder for creating production-level Dataproc audit log entries"""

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

        # Cache for maintaining consistency across related logs
        self.cluster_cache = {}
        self.job_cache = {}
        self.executor_cache = {}

    def build_log_entry(self, event_type: DataprocEventType) -> LogEntry:
        """Build a complete ultra-detailed Dataproc log entry"""
        timestamp = self.timestamp_generator.generate()
        receive_timestamp = timestamp + timedelta(milliseconds=random.randint(50, 500))
        severity = self._determine_severity(event_type)
        inject_error = severity == "ERROR"

        project_id = self._generate_project_id()
        cluster_name = self._generate_cluster_name()
        region = self._generate_region()

        return LogEntry(
            timestamp=timestamp,
            receive_timestamp=receive_timestamp,
            log_name=self._generate_log_name(project_id, event_type),
            severity=severity,
            insert_id=str(uuid.uuid4()),
            resource=self._build_resource(project_id, cluster_name, region, event_type),
            trace=str(uuid.uuid4()),
            span_id=str(random.randint(1000000000000000, 9999999999999999)),
            labels=self._generate_labels(cluster_name, event_type),
            proto_payload=self._build_proto_payload(
                project_id, cluster_name, region, event_type, inject_error, timestamp
            )
        )

    def _determine_severity(self, event_type: DataprocEventType) -> str:
        """Determine log severity"""
        if event_type == DataprocEventType.JOB_ERROR:
            return "ERROR"

        rand = random.random()
        if rand < self.error_rate:
            return "ERROR"
        elif rand < self.error_rate + self.warning_rate:
            return "WARNING"
        return "INFO"

    def _generate_project_id(self) -> str:
        """Generate realistic project ID"""
        prefixes = ["prod", "dev", "staging", "test", "analytics", "ml", "etl"]
        suffix = random.randint(100000, 999999)
        return f"{random.choice(prefixes)}-dataproc-{suffix}"

    def _generate_cluster_name(self) -> str:
        """Generate realistic cluster name"""
        prefixes = ["spark", "hadoop", "analytics", "etl", "ml", "processing", "pipeline"]
        suffixes = ["cluster", "batch", "streaming", "job"]
        timestamp = datetime.now().strftime("%Y%m%d")
        random_id = random.randint(1000, 9999)
        return f"{random.choice(prefixes)}-{random.choice(suffixes)}-{timestamp}-{random_id}"

    def _generate_region(self) -> str:
        """Generate GCP region"""
        regions = [
            "us-central1", "us-east1", "us-east4", "us-west1", "us-west2", "us-west3", "us-west4",
            "europe-west1", "europe-west2", "europe-west3", "europe-west4", "europe-north1", "europe-central2",
            "asia-southeast1", "asia-northeast1", "asia-northeast3", "asia-south1", "asia-east1", "asia-east2",
            "australia-southeast1", "southamerica-east1"
        ]
        return random.choice(regions)

    def _generate_zone(self, region: str) -> str:
        """Generate zone within region"""
        zone_suffix = random.choice(['a', 'b', 'c', 'd'])
        return f"{region}-{zone_suffix}"

    def _generate_log_name(self, project_id: str, event_type: DataprocEventType) -> str:
        """Generate log name based on event type"""
        if event_type.value.startswith("JOB"):
            log_suffix = "cloudaudit.googleapis.com%2Factivity"
        elif event_type.value.startswith("CLUSTER"):
            log_suffix = "cloudaudit.googleapis.com%2Factivity"
        elif event_type.value.startswith("SPARK"):
            log_suffix = "dataproc.googleapis.com%2Fspark"
        elif event_type.value.startswith("YARN"):
            log_suffix = "dataproc.googleapis.com%2Fyarn"
        elif event_type.value.startswith("HDFS"):
            log_suffix = "dataproc.googleapis.com%2Fhdfs"
        elif event_type.value.startswith("AUTOSCALER"):
            log_suffix = "cloudaudit.googleapis.com%2Fdata_access"
        else:
            log_suffix = "cloudaudit.googleapis.com%2Factivity"

        return f"projects/{project_id}/logs/{log_suffix}"

    def _build_resource(
            self,
            project_id: str,
            cluster_name: str,
            region: str,
            event_type: DataprocEventType
    ) -> dict:
        """Build resource section"""
        cluster_uuid = str(uuid.uuid4())

        if event_type.value.startswith("JOB") or event_type.value.startswith("SPARK"):
            job_id = str(uuid.uuid4())
            return {
                "type": "cloud_dataproc_job",
                "labels": {
                    "project_id": project_id,
                    "cluster_name": cluster_name,
                    "cluster_uuid": cluster_uuid,
                    "region": region,
                    "job_id": job_id
                }
            }
        else:
            return {
                "type": "cloud_dataproc_cluster",
                "labels": {
                    "project_id": project_id,
                    "cluster_name": cluster_name,
                    "cluster_uuid": cluster_uuid,
                    "region": region
                }
            }

    def _generate_labels(self, cluster_name: str, event_type: DataprocEventType) -> dict:
        """Generate detailed labels"""
        environments = ["prod", "dev", "staging", "test"]
        teams = ["data-engineering", "ml-ops", "analytics", "etl", "data-science"]
        cost_centers = [f"CC-{random.randint(1000, 9999)}" for _ in range(5)]

        labels = {
            "cluster_name": cluster_name,
            "environment": random.choice(environments),
            "team": random.choice(teams),
            "cost_center": random.choice(cost_centers),
            "managed_by": random.choice(["terraform", "gcloud", "airflow", "api"]),
            "application": random.choice(["etl-pipeline", "ml-training", "data-processing", "analytics"]),
            "version": f"v{random.randint(1, 5)}.{random.randint(0, 20)}.{random.randint(0, 50)}"
        }

        # Add Spark-specific labels
        if event_type.value.startswith("SPARK"):
            labels.update({
                "spark_application_id": f"application_{random.randint(1000000000000, 9999999999999)}_{random.randint(1, 999):04d}",
                "spark_version": random.choice(["3.1.3", "3.2.1", "3.3.2", "3.4.0"]),
                "executor_id": str(random.randint(1, 100))
            })

        return labels

    def _build_proto_payload(
            self,
            project_id: str,
            cluster_name: str,
            region: str,
            event_type: DataprocEventType,
            inject_error: bool,
            timestamp: datetime
    ) -> dict:
        """Build ultra-detailed proto payload"""
        base_payload = {
            "methodName": event_type.get_method_name(),
            "resourceName": self._generate_resource_name(project_id, cluster_name, region, event_type),
            "authenticationInfo": {
                "principalEmail": self._generate_principal_email(),
                "principalSubject": f"user:{self.faker.email()}",
                "serviceAccountDelegationInfo": []
            },
            "authorizationInfo": self._generate_authorization_info(),
            "requestMetadata": self._generate_detailed_request_metadata(),
            "request": self._generate_request_details(event_type),
            "response": {},
            "status": {
                "code": 0 if not inject_error else random.choice(list(DataprocErrorType)).get_code()
            },
            "serviceData": {
                "@type": "type.googleapis.com/google.cloud.dataproc.logging.v1.ClusterOperationServiceData"
            }
        }

        if inject_error:
            error_type = random.choice(list(DataprocErrorType))
            base_payload["status"]["message"] = error_type.get_message()
            base_payload["status"]["details"] = self._generate_detailed_error_info(error_type)

        # Add metadata based on event type
        base_payload["metadata"] = self._build_ultra_detailed_metadata(
            project_id, cluster_name, region, event_type, inject_error, timestamp
        )

        return base_payload

    def _generate_authorization_info(self) -> List[Dict]:
        """Generate authorization information"""
        permissions = [
            "dataproc.clusters.create",
            "dataproc.clusters.get",
            "dataproc.clusters.update",
            "dataproc.jobs.submit",
            "dataproc.jobs.get",
            "dataproc.operations.get",
            "compute.networks.get",
            "storage.buckets.get"
        ]

        return [{
            "permission": random.choice(permissions),
            "granted": True,
            "resourceAttributes": {
                "service": "dataproc.googleapis.com",
                "name": f"projects/{self.faker.word()}/regions/{self._generate_region()}/clusters/{self._generate_cluster_name()}",
                "type": "dataproc.googleapis.com/Cluster"
            }
        }]

    def _generate_detailed_request_metadata(self) -> dict:
        """Generate detailed request metadata"""
        user_agents = [
            "gcloud-python/3.8.0 (Debian GNU/Linux 11 bullseye) analytics/disabled",
            "google-cloud-dataproc/5.4.0 gl-python/3.9.16",
            "Apache-Airflow/2.5.0 (Python 3.10)",
            "Terraform/1.5.0 (+https://www.terraform.io) Terraform-Plugin-SDK/2.10.1",
            "google-api-python-client/2.0 (gzip)",
            "kubectl/v1.28.0 (linux/amd64) kubernetes/a8a1abc"
        ]

        return {
            "callerIp": self.faker.ipv4(),
            "callerSuppliedUserAgent": random.choice(user_agents),
            "callerNetwork": f"//compute.googleapis.com/projects/{self.faker.word()}/global/networks/default",
            "requestAttributes": {
                "time": (datetime.now() + timedelta(hours=1)).isoformat() + "Z",
                "reason": self.faker.hexify(text="^^^^^^^^^^^^^^^^^^^^^^^^"),
                "auth": {
                    "principal": self.faker.email(),
                    "audiences": [f"{self.faker.word()}.apps.googleusercontent.com"],
                    "presenter": self.faker.email()
                }
            },
            "destinationAttributes": {}
        }

    def _generate_request_details(self, event_type: DataprocEventType) -> Dict:
        """Generate request details based on event type"""
        if event_type == DataprocEventType.JOB_SUBMIT:
            return {
                "@type": "type.googleapis.com/google.cloud.dataproc.v1.SubmitJobRequest",
                "projectId": self._generate_project_id(),
                "region": self._generate_region(),
                "job": self._generate_job_config()
            }
        elif event_type.value.startswith("CLUSTER"):
            return {
                "@type": "type.googleapis.com/google.cloud.dataproc.v1.CreateClusterRequest",
                "projectId": self._generate_project_id(),
                "region": self._generate_region(),
                "cluster": self._generate_detailed_cluster_config()
            }
        return {}

    def _generate_job_config(self) -> Dict:
        """Generate detailed job configuration"""
        job_type = random.choice(list(DataprocJobType))

        return {
            "reference": {
                "projectId": self._generate_project_id(),
                "jobId": str(uuid.uuid4())
            },
            "placement": {
                "clusterName": self._generate_cluster_name(),
                "clusterUuid": str(uuid.uuid4())
            },
            "labels": {
                "goog-dataproc-job-id": str(uuid.uuid4()),
                "environment": random.choice(["prod", "dev"]),
                "version": f"v{random.randint(1, 5)}"
            }
        }

    def _generate_detailed_cluster_config(self) -> Dict:
        """Generate ultra-detailed cluster configuration"""
        machine_types_master = ["n1-standard-4", "n1-standard-8", "n1-highmem-8", "n2-standard-4", "e2-standard-4"]
        machine_types_worker = ["n1-standard-4", "n1-standard-8", "n1-highmem-8", "n2-standard-8", "e2-standard-8"]

        return {
            "projectId": self._generate_project_id(),
            "clusterName": self._generate_cluster_name(),
            "config": {
                "configBucket": f"{self.faker.word()}-dataproc-staging-{self._generate_region()}",
                "tempBucket": f"{self.faker.word()}-dataproc-temp",
                "gceClusterConfig": {
                    "zoneUri": f"https://www.googleapis.com/compute/v1/projects/{self.faker.word()}/zones/{self._generate_zone(self._generate_region())}",
                    "networkUri": f"https://www.googleapis.com/compute/v1/projects/{self.faker.word()}/global/networks/default",
                    "subnetworkUri": f"https://www.googleapis.com/compute/v1/projects/{self.faker.word()}/regions/{self._generate_region()}/subnetworks/default",
                    "internalIpOnly": random.choice([True, False]),
                    "privateIpv6GoogleAccess": "INHERIT_FROM_SUBNETWORK",
                    "serviceAccount": f"{self.faker.word()}@{self.faker.word()}.iam.gserviceaccount.com",
                    "serviceAccountScopes": [
                        "https://www.googleapis.com/auth/cloud-platform"
                    ],
                    "tags": ["dataproc", "spark", random.choice(["prod", "dev", "staging"])],
                    "metadata": {
                        "startup-script-url": f"gs://{self.faker.word()}-scripts/init-cluster.sh",
                        "enable-cloud-logging": "true",
                        "enable-cloud-monitoring": "true"
                    },
                    "reservationAffinity": {
                        "consumeReservationType": "NO_RESERVATION"
                    },
                    "nodeGroupAffinity": {},
                    "shieldedInstanceConfig": {
                        "enableSecureBoot": random.choice([True, False]),
                        "enableVtpm": True,
                        "enableIntegrityMonitoring": True
                    }
                },
                "masterConfig": self._generate_instance_group_config(machine_types_master, is_master=True),
                "workerConfig": self._generate_instance_group_config(machine_types_worker, is_master=False),
                "secondaryWorkerConfig": self._generate_secondary_worker_config(),
                "softwareConfig": self._generate_software_config(),
                "initializationActions": self._generate_initialization_actions(),
                "encryptionConfig": {
                    "gcePdKmsKeyName": f"projects/{self.faker.word()}/locations/{self._generate_region()}/keyRings/dataproc/cryptoKeys/dataproc-key"
                },
                "autoscalingConfig": self._generate_autoscaling_config(),
                "securityConfig": self._generate_security_config(),
                "lifecycleConfig": {
                    "idleDeleteTtl": f"{random.randint(1800, 14400)}s",
                    "autoDeleteTime": (datetime.now() + timedelta(days=7)).isoformat() + "Z"
                },
                "endpointConfig": {
                    "enableHttpPortAccess": random.choice([True, False])
                },
                "metastoreConfig": {
                    "dataprocMetastoreService": f"projects/{self.faker.word()}/locations/{self._generate_region()}/services/metastore-{random.randint(1, 100)}"
                },
                "dataprocMetricConfig": {
                    "metrics": self._generate_metric_config()
                }
            },
            "labels": {
                "goog-dataproc-cluster-name": self._generate_cluster_name(),
                "goog-dataproc-cluster-uuid": str(uuid.uuid4()),
                "environment": random.choice(["prod", "dev", "staging"]),
                "team": random.choice(["data-eng", "ml-ops"]),
                "cost-center": f"cc-{random.randint(1000, 9999)}"
            }
        }

    def _generate_instance_group_config(self, machine_types: List[str], is_master: bool) -> Dict:
        """Generate instance group configuration"""
        num_instances = 1 if is_master else random.choice([2, 4, 8, 16, 32])
        machine_type = random.choice(machine_types)

        return {
            "numInstances": num_instances,
            "machineTypeUri": f"https://www.googleapis.com/compute/v1/projects/{self.faker.word()}/zones/{self._generate_zone(self._generate_region())}/machineTypes/{machine_type}",
            "diskConfig": {
                "bootDiskType": random.choice(["pd-standard", "pd-ssd", "pd-balanced"]),
                "bootDiskSizeGb": random.choice([100, 200, 500, 1000]),
                "numLocalSsds": random.randint(0, 8)
            },
            "imageUri": f"https://www.googleapis.com/compute/v1/projects/cloud-dataproc/global/images/dataproc-{random.choice(['2-0', '2-1', '2-2'])}-debian11",
            "minCpuPlatform": random.choice(["Intel Cascade Lake", "Intel Ice Lake", "AMD Rome"]),
            "preemptibility": "NON_PREEMPTIBLE" if is_master else random.choice(
                ["NON_PREEMPTIBLE", "PREEMPTIBLE", "SPOT"]),
            "accelerators": self._generate_accelerator_config() if not is_master and random.random() < 0.2 else []
        }

    def _generate_accelerator_config(self) -> List[Dict]:
        """Generate GPU accelerator configuration"""
        gpu_types = ["nvidia-tesla-t4", "nvidia-tesla-v100", "nvidia-tesla-p4", "nvidia-tesla-p100"]

        return [{
            "acceleratorTypeUri": f"https://www.googleapis.com/compute/v1/projects/{self.faker.word()}/zones/{self._generate_zone(self._generate_region())}/acceleratorTypes/{random.choice(gpu_types)}",
            "acceleratorCount": random.choice([1, 2, 4])
        }]

    def _generate_secondary_worker_config(self) -> Dict:
        """Generate secondary (preemptible) worker configuration"""
        if random.random() < 0.5:
            return {}

        return {
            "numInstances": random.choice([0, 2, 4, 8]),
            "preemptibility": random.choice(["PREEMPTIBLE", "SPOT"]),
            "diskConfig": {
                "bootDiskType": "pd-standard",
                "bootDiskSizeGb": 100
            }
        }

    def _generate_software_config(self) -> Dict:
        """Generate software configuration"""
        image_versions = ["2.0-debian10", "2.1-debian11", "2.2-debian11", "2.2-ubuntu20"]
        optional_components = ["JUPYTER", "ZEPPELIN", "PRESTO", "RANGER", "ZOOKEEPER", "DOCKER", "ANACONDA"]

        properties = {
            "dataproc:dataproc.logging.stackdriver.enable": "true",
            "dataproc:dataproc.logging.stackdriver.job.driver.enable": "true",
            "dataproc:dataproc.logging.stackdriver.job.yarn.container.enable": "true",
            "dataproc:dataproc.monitoring.stackdriver.enable": "true",
            "spark:spark.dynamicAllocation.enabled": "true",
            "spark:spark.shuffle.service.enabled": "true",
            "spark:spark.executor.memory": random.choice(["4g", "8g", "16g", "32g"]),
            "spark:spark.executor.cores": str(random.choice([2, 4, 8, 16])),
            "spark:spark.driver.memory": random.choice(["2g", "4g", "8g"]),
            "spark:spark.sql.adaptive.enabled": "true",
            "spark:spark.sql.adaptive.coalescePartitions.enabled": "true",
            "yarn:yarn.nodemanager.resource.memory-mb": str(random.randint(8192, 65536)),
            "yarn:yarn.scheduler.maximum-allocation-mb": str(random.randint(8192, 65536)),
            "hdfs:dfs.replication": str(random.choice([2, 3])),
            "hdfs:dfs.namenode.handler.count": str(random.randint(10, 100))
        }

        return {
            "imageVersion": random.choice(image_versions),
            "properties": properties,
            "optionalComponents": random.sample(optional_components, k=random.randint(0, 3))
        }

    def _generate_initialization_actions(self) -> List[Dict]:
        """Generate initialization actions"""
        actions = []

        if random.random() < 0.3:
            actions.append({
                "executableFile": f"gs://{self.faker.word()}-scripts/install-custom-libraries.sh",
                "executionTimeout": f"{random.randint(300, 1800)}s"
            })

        if random.random() < 0.2:
            actions.append({
                "executableFile": f"gs://{self.faker.word()}-scripts/configure-monitoring.sh",
                "executionTimeout": "600s"
            })

        return actions

    def _generate_autoscaling_config(self) -> Dict:
        """Generate autoscaling configuration"""
        if random.random() < 0.4:
            return {}

        return {
            "policyUri": f"projects/{self.faker.word()}/regions/{self._generate_region()}/autoscalingPolicies/autoscale-policy-{random.randint(1, 100)}",
            "secondaryWorkerConfig": {
                "minInstances": random.choice([0, 2]),
                "maxInstances": random.choice([10, 20, 50, 100]),
                "weight": 1
            }
        }

    def _generate_security_config(self) -> Dict:
        """Generate security configuration"""
        return {
            "kerberosConfig": {
                "enableKerberos": random.choice([True, False]),
                "rootPrincipalPasswordUri": f"gs://{self.faker.word()}-secrets/kerberos-password.encrypted",
                "kmsKeyUri": f"projects/{self.faker.word()}/locations/{self._generate_region()}/keyRings/dataproc/cryptoKeys/kerberos"
            },
            "identityConfig": {
                "userServiceAccountMapping": {
                    f"{self.faker.email()}": f"{self.faker.word()}@{self.faker.word()}.iam.gserviceaccount.com"
                }
            }
        }

    def _generate_metric_config(self) -> List[Dict]:
        """Generate metric configuration"""
        return [
            {
                "metricSource": "SPARK",
                "metricOverrides": [
                    "spark:driver:DAGScheduler.job.allJobs",
                    "spark:driver:DAGScheduler.job.activeJobs",
                    "spark:driver:BlockManager.memory.memUsed_MB",
                    "spark:executor:executor.cpuTime"
                ]
            },
            {
                "metricSource": "YARN",
                "metricOverrides": [
                    "yarn:ResourceManager:QueueMetrics:AppsRunning",
                    "yarn:ResourceManager:QueueMetrics:AllocatedMB",
                    "yarn:ResourceManager:ClusterMetrics:NumActiveNMs"
                ]
            },
            {
                "metricSource": "HDFS",
                "metricOverrides": [
                    "hdfs:NameNode:FilesTotal",
                    "hdfs:NameNode:BlocksTotal",
                    "hdfs:DataNode:BytesWritten"
                ]
            }
        ]

    def _generate_principal_email(self) -> str:
        """Generate principal email"""
        if random.random() < 0.4:
            services = ["dataproc-worker", "dataflow-service", "composer-service", "spark-driver", "airflow-scheduler"]
            project = self.faker.word()
            number = random.randint(100000, 999999)
            return f"{random.choice(services)}@{project}-{number}.iam.gserviceaccount.com"
        else:
            return self.faker.email()

    def _generate_resource_name(
            self,
            project_id: str,
            cluster_name: str,
            region: str,
            event_type: DataprocEventType
    ) -> str:
        """Generate resource name"""
        if event_type.value.startswith("JOB") or event_type.value.startswith("SPARK"):
            job_id = str(uuid.uuid4())
            return f"projects/{project_id}/regions/{region}/jobs/{job_id}"
        elif event_type.value.startswith("BATCH"):
            batch_id = str(uuid.uuid4())
            return f"projects/{project_id}/locations/{region}/batches/{batch_id}"
        elif event_type.value.startswith("SESSION"):
            session_id = str(uuid.uuid4())
            return f"projects/{project_id}/locations/{region}/sessions/{session_id}"
        else:
            return f"projects/{project_id}/regions/{region}/clusters/{cluster_name}"

    def _generate_detailed_error_info(self, error_type: DataprocErrorType) -> List[Dict]:
        """Generate ultra-detailed error information"""
        details = [{
            "@type": "type.googleapis.com/google.rpc.ErrorInfo",
            "reason": error_type.value,
            "domain": "dataproc.googleapis.com",
            "metadata": {
                "errorType": error_type.value,
                "timestamp": datetime.now().isoformat() + "Z"
            }
        }]

        # Add specific error details based on type
        if error_type == DataprocErrorType.OUT_OF_MEMORY:
            details[0]["metadata"].update({
                "executorMemory": random.choice(["4g", "8g", "16g"]),
                "driverMemory": random.choice(["2g", "4g", "8g"]),
                "usedMemory": f"{random.randint(3000, 16000)}MB",
                "maxMemory": f"{random.choice([4096, 8192, 16384])}MB",
                "recommendation": "Increase executor memory or reduce data partition size",
                "failedExecutorId": str(random.randint(1, 100)),
                "spilledBytes": str(random.randint(1000000000, 10000000000)),
                "oomStackTrace": self._generate_stack_trace()
            })

            # Add detailed stack trace
            details.append({
                "@type": "type.googleapis.com/google.rpc.DebugInfo",
                "stackEntries": self._generate_stack_trace(),
                "detail": "OutOfMemoryError: Java heap space during shuffle operation"
            })

        elif error_type == DataprocErrorType.CLUSTER_NOT_FOUND:
            details[0]["metadata"].update({
                "clusterName": self._generate_cluster_name(),
                "clusterUuid": str(uuid.uuid4()),
                "lastKnownState": "DELETED",
                "deletionTime": (datetime.now() - timedelta(hours=random.randint(1, 24))).isoformat() + "Z",
                "recommendation": "Verify cluster exists or create a new cluster"
            })

        elif error_type == DataprocErrorType.INSUFFICIENT_RESOURCES:
            details[0]["metadata"].update({
                "requestedCpus": str(random.randint(100, 500)),
                "availableCpus": str(random.randint(10, 50)),
                "requestedMemoryGB": str(random.randint(500, 2000)),
                "availableMemoryGB": str(random.randint(50, 200)),
                "zone": self._generate_zone(self._generate_region()),
                "recommendation": "Try a different zone or reduce resource requirements"
            })

        elif error_type in [DataprocErrorType.DRIVER_ERROR, DataprocErrorType.EXECUTOR_ERROR]:
            details[0]["metadata"].update({
                "exitCode": str(random.choice([1, 137, 143, 255])),
                "failureReason": random.choice([
                    "Task failed with exception",
                    "Lost connection to executor",
                    "Container killed by YARN",
                    "Application master failed"
                ]),
                "containerLogs": f"gs://{self.faker.word()}-logs/job-{uuid.uuid4()}/container-{random.randint(1, 100)}",
                "lastException": self._generate_exception_details()
            })

        # Add help links
        details.append({
            "@type": "type.googleapis.com/google.rpc.Help",
            "links": [
                {
                    "description": "Dataproc troubleshooting guide",
                    "url": "https://cloud.google.com/dataproc/docs/support/troubleshoot-monitor"
                },
                {
                    "description": "Common errors and solutions",
                    "url": "https://cloud.google.com/dataproc/docs/support/common-errors"
                }
            ]
        })

        return details

    def _generate_stack_trace(self) -> List[str]:
        """Generate realistic Java stack trace"""
        traces = [
            "java.lang.OutOfMemoryError: Java heap space",
            f"\tat org.apache.spark.shuffle.sort.BypassMergeSortShuffleWriter.write(BypassMergeSortShuffleWriter.java:{random.randint(100, 300)})",
            f"\tat org.apache.spark.scheduler.ShuffleMapTask.runTask(ShuffleMapTask.scala:{random.randint(50, 150)})",
            f"\tat org.apache.spark.scheduler.Task.run(Task.scala:{random.randint(100, 200)})",
            f"\tat org.apache.spark.executor.Executor$TaskRunner.run(Executor.scala:{random.randint(300, 500)})",
            "\tat java.util.concurrent.ThreadPoolExecutor.runWorker(ThreadPoolExecutor.java:1149)",
            "\tat java.util.concurrent.ThreadPoolExecutor$Worker.run(ThreadPoolExecutor.java:624)",
            "\tat java.lang.Thread.run(Thread.java:750)"
        ]
        return traces

    def _generate_exception_details(self) -> Dict:
        """Generate exception details"""
        exceptions = [
            "org.apache.spark.SparkException: Task failed while writing rows",
            "java.io.IOException: Connection reset by peer",
            "org.apache.spark.shuffle.FetchFailedException: Failed to fetch shuffle block",
            "java.lang.OutOfMemoryError: GC overhead limit exceeded",
            "org.apache.hadoop.ipc.RemoteException: Access denied for user"
        ]

        return {
            "exceptionClass": random.choice(exceptions).split(':')[0],
            "exceptionMessage": random.choice(exceptions),
            "stackTrace": self._generate_stack_trace(),
            "cause": random.choice([
                "Network timeout",
                "Insufficient memory",
                "Permission denied",
                "Resource unavailable",
                "Configuration error"
            ])
        }

    def _build_ultra_detailed_metadata(
            self,
            project_id: str,
            cluster_name: str,
            region: str,
            event_type: DataprocEventType,
            inject_error: bool,
            timestamp: datetime
    ) -> Dict:
        """Build ultra-detailed metadata based on event type"""

        if event_type.value.startswith("JOB"):
            return self._build_detailed_job_metadata(project_id, cluster_name, region, event_type, inject_error, timestamp)
        elif event_type.value.startswith("CLUSTER"):
            return self._build_detailed_cluster_metadata(project_id, cluster_name, region)
        elif event_type.value.startswith("SPARK"):
            return self._build_spark_application_metadata(project_id, cluster_name, region, event_type, timestamp)
        elif event_type.value.startswith("YARN"):
            return self._build_yarn_metadata(cluster_name)
        elif event_type.value.startswith("HDFS"):
            return self._build_hdfs_metadata()
        elif event_type.value.startswith("AUTOSCALER"):
            return self._build_detailed_autoscaler_metadata(cluster_name, event_type)
        elif event_type.value.startswith("BATCH"):
            return self._build_batch_metadata(project_id, region)
        elif event_type.value.startswith("SESSION"):
            return self._build_session_metadata(project_id, region)
        else:
            return {}

    # Continue in next message due to length...
    def _generate_comprehensive_job_statistics(
            self,
            start_time: datetime,
            end_time: datetime,
            job_type: DataprocJobType
    ) -> Dict:
        """Generate ultra-comprehensive job statistics with Spark metrics"""
        duration_seconds = (end_time - start_time).total_seconds()

        stats = {
            "createTime": (start_time - timedelta(seconds=random.randint(10, 60))).isoformat() + "Z",
            "startTime": start_time.isoformat() + "Z",
            "endTime": end_time.isoformat() + "Z",
            "elapsedTime": f"{duration_seconds:.2f}s",
            "submitTime": (start_time - timedelta(seconds=random.randint(5, 30))).isoformat() + "Z"
        }

        # Add Spark-specific statistics
        if job_type in [DataprocJobType.SPARK, DataprocJobType.PYSPARK, DataprocJobType.SPARK_SQL]:
            stats["sparkStatistics"] = self._generate_detailed_spark_statistics(duration_seconds)

        # Add YARN statistics
        stats["yarnStatistics"] = self._generate_yarn_statistics()

        # Add resource usage statistics
        stats["resourceUsage"] = self._generate_resource_usage_statistics(duration_seconds)

        # Add data processing statistics
        stats["dataStatistics"] = self._generate_data_statistics()

        return stats

    def _build_detailed_job_metadata(
            self,
            project_id: str,
            cluster_name: str,
            region: str,
            event_type: DataprocEventType,
            inject_error: bool,
            timestamp: datetime
    ) -> Dict:
        """Build ultra-detailed job metadata"""
        job_id = str(uuid.uuid4())
        job_type = random.choice([
            DataprocJobType.SPARK,
            DataprocJobType.PYSPARK,
            DataprocJobType.SPARK_SQL,
            DataprocJobType.HIVE
        ])

        if inject_error:
            job_state = DataprocJobState.ERROR
            state_message = "Job failed with errors"
        else:
            job_state = random.choice([
                DataprocJobState.PENDING,
                DataprocJobState.RUNNING,
                DataprocJobState.DONE
            ])
            state_message = f"Job {job_state.lower()}"

        metadata = {
            "jobId": job_id,
            "jobUuid": str(uuid.uuid4()),
            "jobType": job_type,
            "clusterName": cluster_name,
            "region": region,
            "status": {
                "state": job_state,
                "stateStartTime": timestamp.isoformat() + "Z",
                "details": state_message
            },
            "yarnApplications": [{
                "name": f"job-{job_id[:8]}",
                "state": "RUNNING" if job_state == DataprocJobState.RUNNING else "FINISHED",
                "progress": random.uniform(0.0, 1.0),
                "trackingUrl": f"http://cluster-m:8088/proxy/application_{int(timestamp.timestamp())}/"
            }],
            "submittedBy": self._generate_principal_email()
        }

        # Add job config based on type
        if job_type == DataprocJobType.SPARK:
            metadata["sparkJob"] = self._generate_spark_job_config()
        elif job_type == DataprocJobType.PYSPARK:
            metadata["pysparkJob"] = self._generate_pyspark_job_config()

        # Add statistics for completed jobs
        if job_state == DataprocJobState.DONE:
            metadata["jobStatistics"] = self._generate_job_statistics(timestamp)

        return metadata

    def _generate_spark_job_config(self) -> Dict:
        """Generate Spark job configuration"""
        return {
            "mainClass": f"com.{self.faker.company().lower().replace(' ', '')}.Main",
            "mainJarFileUri": f"gs://{self.faker.word()}-jars/spark-job.jar",
            "args": [
                "--input", f"gs://{self.faker.word()}-data/input/",
                "--output", f"gs://{self.faker.word()}-data/output/"
            ],
            "properties": {
                "spark.executor.memory": random.choice(["4g", "8g", "16g"]),
                "spark.executor.cores": str(random.choice([2, 4, 8])),
                "spark.dynamicAllocation.enabled": "true",
                "spark.sql.adaptive.enabled": "true"
            }
        }

    def _generate_pyspark_job_config(self) -> Dict:
        """Generate PySpark job configuration"""
        return {
            "mainPythonFileUri": f"gs://{self.faker.word()}-scripts/main.py",
            "args": [
                "--date", datetime.now().strftime("%Y-%m-%d")
            ],
            "properties": {
                "spark.executor.memory": random.choice(["8g", "16g"]),
                "spark.pyspark.python": "python3"
            }
        }

    def _generate_job_statistics(self, timestamp: datetime) -> Dict:
        """Generate job statistics"""
        duration = random.randint(60, 3600)
        return {
            "startTime": (timestamp - timedelta(seconds=duration)).isoformat() + "Z",
            "endTime": timestamp.isoformat() + "Z",
            "elapsedTime": f"{duration}s",
            "sparkStatistics": {
                "totalStages": random.randint(5, 50),
                "totalTasks": random.randint(100, 10000),
                "totalExecutors": random.randint(5, 100),
                "totalInputBytes": str(random.randint(1_000_000_000, 100_000_000_000)),
                "totalOutputBytes": str(random.randint(1_000_000_000, 100_000_000_000)),
                "shuffleReadBytes": str(random.randint(100_000_000, 10_000_000_000)),
                "shuffleWriteBytes": str(random.randint(100_000_000, 10_000_000_000))
            }
        }

    def _generate_detailed_spark_statistics(self, duration_seconds: float) -> Dict:
        """Generate ultra-detailed Spark application statistics"""
        num_stages = random.randint(5, 50)
        num_tasks = random.randint(100, 10000)
        num_executors = random.randint(5, 100)

        total_input_bytes = random.randint(1_000_000_000, 1_000_000_000_000)  # 1GB to 1TB
        total_shuffle_read = int(total_input_bytes * random.uniform(0.3, 0.8))
        total_shuffle_write = int(total_input_bytes * random.uniform(0.2, 0.6))

        return {
            "applicationId": f"application_{int(datetime.now().timestamp() * 1000)}_{random.randint(1, 9999):04d}",
            "applicationName": f"spark-job-{uuid.uuid4()}",
            "sparkVersion": random.choice(["3.1.3", "3.2.1", "3.3.2", "3.4.0"]),
            "sparkUser": self.faker.user_name(),

            # Stage metrics
            "totalStages": num_stages,
            "completedStages": num_stages,
            "failedStages": random.randint(0, max(1, num_stages // 20)),
            "skippedStages": random.randint(0, max(1, num_stages // 10)),
            "stages": self._generate_spark_stage_details(num_stages),

            # Task metrics
            "totalTasks": num_tasks,
            "completedTasks": num_tasks - random.randint(0, max(1, num_tasks // 100)),
            "failedTasks": random.randint(0, max(1, num_tasks // 50)),
            "killedTasks": random.randint(0, max(1, num_tasks // 200)),
            "skippedTasks": random.randint(0, max(1, num_tasks // 20)),

            # Executor metrics
            "totalExecutors": num_executors,
            "activeExecutors": num_executors - random.randint(0, max(1, num_executors // 10)),
            "failedExecutors": random.randint(0, max(1, num_executors // 20)),
            "removedExecutors": random.randint(0, max(1, num_executors // 10)),
            "totalCores": num_executors * random.choice([4, 8, 16]),
            "maxExecutorMemory": random.choice(["8GB", "16GB", "32GB", "64GB"]),
            "executorMetrics": self._generate_executor_metrics(num_executors),

            # Memory metrics
            "totalMemory": f"{num_executors * random.choice([8, 16, 32])}GB",
            "usedMemory": f"{random.randint(100, 900)}GB",
            "peakMemoryUsage": f"{random.randint(500, 1000)}GB",
            "onHeapMemoryUsed": f"{random.randint(50, 400)}GB",
            "offHeapMemoryUsed": f"{random.randint(10, 100)}GB",
            "memorySpilled": f"{random.randint(0, 50)}GB" if random.random() < 0.3 else "0GB",
            "diskSpilled": f"{random.randint(0, 200)}GB" if random.random() < 0.2 else "0GB",

            # Input/Output metrics
            "totalInputBytes": str(total_input_bytes),
            "totalInputRecords": str(random.randint(1_000_000, 1_000_000_000)),
            "totalOutputBytes": str(random.randint(1_000_000_000, total_input_bytes)),
            "totalOutputRecords": str(random.randint(1_000_000, 1_000_000_000)),

            # Shuffle metrics (detailed)
            "shuffleMetrics": {
                "totalShuffleRead": str(total_shuffle_read),
                "totalShuffleWrite": str(total_shuffle_write),
                "shuffleReadBytes": str(total_shuffle_read),
                "shuffleWriteBytes": str(total_shuffle_write),
                "shuffleReadRecords": str(random.randint(1_000_000, 100_000_000)),
                "shuffleWriteRecords": str(random.randint(1_000_000, 100_000_000)),
                "shuffleReadTime": f"{random.randint(1000, 60000)}ms",
                "shuffleWriteTime": f"{random.randint(1000, 60000)}ms",
                "shuffleFetchWaitTime": f"{random.randint(100, 10000)}ms",
                "shuffleLocalBlocksFetched": str(random.randint(100, 10000)),
                "shuffleRemoteBlocksFetched": str(random.randint(100, 10000)),
                "shuffleCorruptMergedBlockChunks": "0",
                "shuffleMergedFetchFallbackCount": "0"
            },

            # GC and CPU metrics
            "gcMetrics": {
                "totalGCTime": f"{random.randint(1000, 300000)}ms",
                "gcTimePercentage": f"{random.uniform(1, 20):.2f}%",
                "majorGCCount": random.randint(0, 100),
                "majorGCTime": f"{random.randint(0, 60000)}ms",
                "minorGCCount": random.randint(10, 1000),
                "minorGCTime": f"{random.randint(1000, 30000)}ms"
            },

            "cpuMetrics": {
                "totalCpuTime": f"{random.randint(10000, 3600000)}ms",
                "cpuUtilization": f"{random.uniform(40, 95):.2f}%",
                "executorCpuTime": f"{random.randint(5000, 1800000)}ms",
                "driverCpuTime": f"{random.randint(1000, 180000)}ms"
            },

            # Job metrics
            "totalJobs": random.randint(1, 20),
            "completedJobs": random.randint(1, 20),
            "failedJobs": 0,

            # SQL metrics (if applicable)
            "sqlMetrics": self._generate_spark_sql_metrics() if random.random() < 0.7 else {},

            # Performance metrics
            "performanceMetrics": {
                "taskDuration": {
                    "min": f"{random.randint(10, 100)}ms",
                    "max": f"{random.randint(5000, 60000)}ms",
                    "mean": f"{random.randint(500, 5000)}ms",
                    "median": f"{random.randint(400, 4000)}ms",
                    "p75": f"{random.randint(600, 6000)}ms",
                    "p95": f"{random.randint(2000, 20000)}ms",
                    "p99": f"{random.randint(5000, 50000)}ms"
                },
                "taskLocality": {
                    "PROCESS_LOCAL": random.randint(30, 60),
                    "NODE_LOCAL": random.randint(20, 40),
                    "RACK_LOCAL": random.randint(5, 15),
                    "ANY": random.randint(1, 10)
                },
                "schedulerDelay": f"{random.randint(100, 5000)}ms",
                "resultSerializationTime": f"{random.randint(10, 1000)}ms",
                "gettingResultTime": f"{random.randint(0, 100)}ms"
            },

            # DAG visualization info
            "dagVisualization": {
                "numberOfStages": num_stages,
                "numberOfJobs": random.randint(1, 20),
                "sqlQueryExecution": random.randint(0, 10) if random.random() < 0.7 else 0
            },

            # Event log location
            "eventLogPath": f"gs://{self.faker.word()}-spark-events/application_{int(datetime.now().timestamp())}_1",
            "eventLogSize": f"{random.randint(10, 500)}MB",

            # History server URL
            "historyServerUrl": f"https://cluster-{random.randint(1000, 9999)}-m:18080/history/application_{int(datetime.now().timestamp())}_1/jobs/"
        }

    def _generate_spark_stage_details(self, num_stages: int) -> List[Dict]:
        """Generate detailed Spark stage information"""
        stages = []

        for stage_id in range(min(5, num_stages)):  # Sample first 5 stages
            num_tasks = random.randint(10, 1000)

            stage = {
                "stageId": stage_id,
                "attemptId": 0,
                "name": random.choice([
                    "map at main.py:45",
                    "reduceByKey at transformation.py:123",
                    "collect at DataFrame.scala:3472",
                    "saveAsTextFile at main.scala:89",
                    "WholeStageCodegen (2)"
                ]),
                "numTasks": num_tasks,
                "numActiveTasks": 0,
                "numCompleteTasks": num_tasks,
                "numFailedTasks": random.randint(0, max(1, num_tasks // 50)),
                "numKilledTasks": 0,
                "submissionTime": datetime.now().isoformat() + "Z",
                "completionTime": datetime.now().isoformat() + "Z",
                "inputBytes": random.randint(1_000_000, 1_000_000_000),
                "inputRecords": random.randint(10000, 10_000_000),
                "outputBytes": random.randint(1_000_000, 1_000_000_000),
                "outputRecords": random.randint(10000, 10_000_000),
                "shuffleReadBytes": random.randint(0, 500_000_000),
                "shuffleReadRecords": random.randint(0, 5_000_000),
                "shuffleWriteBytes": random.randint(0, 500_000_000),
                "shuffleWriteRecords": random.randint(0, 5_000_000),
                "memoryBytesSpilled": random.randint(0, 100_000_000),
                "diskBytesSpilled": random.randint(0, 500_000_000),
                "executorRunTime": f"{random.randint(1000, 60000)}ms",
                "executorCpuTime": f"{random.randint(500, 50000)}ms",
                "resultSize": random.randint(1000, 1_000_000),
                "jvmGcTime": f"{random.randint(100, 5000)}ms",
                "peakExecutionMemory": random.randint(1_000_000, 1_000_000_000),
                "details": f"org.apache.spark.rdd.RDD.{random.choice(['map', 'filter', 'reduce', 'collect'])}(RDD.scala:{random.randint(100, 900)})"
            }

            stages.append(stage)

        return stages

    def _generate_executor_metrics(self, num_executors: int) -> List[Dict]:
        """Generate detailed executor metrics"""
        executors = []

        for executor_id in range(min(5, num_executors)):  # Sample first 5 executors
            executor = {
                "executorId": str(executor_id),
                "hostPort": f"{self.faker.ipv4()}:{random.randint(40000, 50000)}",
                "isActive": True,
                "rddBlocks": random.randint(0, 100),
                "memoryUsed": random.randint(100_000_000, 8_000_000_000),
                "diskUsed": random.randint(0, 10_000_000_000),
                "totalCores": random.choice([4, 8, 16]),
                "maxTasks": random.choice([4, 8, 16]),
                "activeTasks": 0,
                "failedTasks": random.randint(0, 10),
                "completedTasks": random.randint(100, 10000),
                "totalTasks": random.randint(100, 10000),
                "totalDuration": f"{random.randint(60000, 3600000)}ms",
                "totalGCTime": f"{random.randint(1000, 60000)}ms",
                "totalInputBytes": random.randint(100_000_000, 10_000_000_000),
                "totalShuffleRead": random.randint(100_000_000, 5_000_000_000),
                "totalShuffleWrite": random.randint(100_000_000, 5_000_000_000),
                "maxMemory": random.randint(4_000_000_000, 32_000_000_000),
                "addTime": datetime.now().isoformat() + "Z",
                "executorLogs": {
                    "stdout": f"http://worker-{executor_id}:8042/node/containerlogs/container_{random.randint(1000000000000, 9999999999999)}_01_{executor_id:06d}/stdout",
                    "stderr": f"http://worker-{executor_id}:8042/node/containerlogs/container_{random.randint(1000000000000, 9999999999999)}_01_{executor_id:06d}/stderr"
                },
                "peakMemoryMetrics": {
                    "JVMHeapMemory": random.randint(1_000_000_000, 8_000_000_000),
                    "JVMOffHeapMemory": random.randint(100_000_000, 1_000_000_000),
                    "OnHeapExecutionMemory": random.randint(500_000_000, 4_000_000_000),
                    "OffHeapExecutionMemory": random.randint(0, 1_000_000_000),
                    "OnHeapStorageMemory": random.randint(500_000_000, 4_000_000_000),
                    "OffHeapStorageMemory": random.randint(0, 1_000_000_000),
                    "OnHeapUnifiedMemory": random.randint(1_000_000_000, 8_000_000_000),
                    "OffHeapUnifiedMemory": random.randint(0, 1_000_000_000),
                    "DirectPoolMemory": random.randint(0, 500_000_000),
                    "MappedPoolMemory": random.randint(0, 500_000_000)
                }
            }

            executors.append(executor)

        return executors

    def _generate_spark_sql_metrics(self) -> Dict:
        """Generate Spark SQL execution metrics"""
        return {
            "totalQueries": random.randint(1, 20),
            "completedQueries": random.randint(1, 20),
            "failedQueries": 0,
            "queries": [{
                "queryId": random.randint(0, 100),
                "description": random.choice([
                    "SELECT * FROM table WHERE date = '2025-12-27'",
                    "INSERT INTO output_table SELECT * FROM input_table",
                    "CREATE TABLE result AS SELECT COUNT(*) FROM source"
                ]),
                "submissionTime": datetime.now().isoformat() + "Z",
                "duration": f"{random.randint(1000, 60000)}ms",
                "scanSize": f"{random.randint(1, 100)}GB",
                "numOutputRows": random.randint(1_000, 10_000_000),
                "physicalPlanDescription": f"*(1) FileScan parquet [{random.randint(10, 100)} partitions]"
            }]
        }

    def _generate_yarn_statistics(self) -> Dict:
        """Generate YARN resource manager statistics"""
        allocated_mb = random.randint(10000, 500000)
        allocated_vcores = random.randint(50, 2000)

        return {
            "applicationId": f"application_{int(datetime.now().timestamp() * 1000)}_{random.randint(1, 9999):04d}",
            "applicationName": f"dataproc-job-{uuid.uuid4()}",
            "applicationType": "SPARK",
            "user": self.faker.user_name(),
            "queue": random.choice(["default", "root.users", "root.production"]),
            "state": "FINISHED",
            "finalStatus": "SUCCEEDED",
            "progress": 100.0,
            "allocatedMB": allocated_mb,
            "allocatedVCores": allocated_vcores,
            "reservedMB": 0,
            "reservedVCores": 0,
            "runningContainers": 0,
            "memorySeconds": random.randint(1_000_000, 100_000_000),
            "vcoreSeconds": random.randint(10_000, 1_000_000),
            "preemptedResourceMB": 0,
            "preemptedResourceVCores": 0,
            "numNonAMContainerPreempted": 0,
            "numAMContainerPreempted": 0,
            "clusterUsagePercentage": random.uniform(10, 90),
            "queueUsagePercentage": random.uniform(5, 50),
            "resourceRequests": [{
                "priority": 0,
                "resourceName": "*",
                "capability": {
                    "memory": random.choice([4096, 8192, 16384]),
                    "vCores": random.choice([2, 4, 8])
                },
                "numContainers": random.randint(5, 100)
            }]
        }

    def _generate_resource_usage_statistics(self, duration_seconds: float) -> Dict:
        """Generate resource usage statistics"""
        return {
            "totalCpuSeconds": random.randint(int(duration_seconds * 10), int(duration_seconds * 1000)),
            "totalMemoryMBSeconds": random.randint(int(duration_seconds * 1000), int(duration_seconds * 100000)),
            "totalDiskGBSeconds": random.randint(int(duration_seconds * 10), int(duration_seconds * 1000)),
            "totalNetworkGBTransferred": random.uniform(1, 1000),
            "peakCpuUsage": f"{random.uniform(50, 100):.2f}%",
            "peakMemoryUsage": f"{random.uniform(60, 95):.2f}%",
            "peakDiskUsage": f"{random.uniform(20, 80):.2f}%",
            "averageCpuUsage": f"{random.uniform(40, 70):.2f}%",
            "averageMemoryUsage": f"{random.uniform(50, 70):.2f}%"
        }

    def _generate_data_statistics(self) -> Dict:
        """Generate data processing statistics"""
        input_bytes = random.randint(1_000_000_000, 1_000_000_000_000)

        return {
            "totalInputBytes": str(input_bytes),
            "totalInputRecords": str(random.randint(1_000_000, 1_000_000_000)),
            "totalOutputBytes": str(int(input_bytes * random.uniform(0.3, 1.5))),
            "totalOutputRecords": str(random.randint(1_000_000, 1_000_000_000)),
            "inputDataSources": [
                f"gs://{self.faker.word()}-bucket/input/date={datetime.now().strftime('%Y-%m-%d')}/*"
            ],
            "outputDataSinks": [
                f"gs://{self.faker.word()}-bucket/output/date={datetime.now().strftime('%Y-%m-%d')}/"
            ],
            "compressionRatio": f"{random.uniform(2, 10):.2f}x",
            "dataSkew": {
                "maxPartitionSize": f"{random.randint(100, 10000)}MB",
                "minPartitionSize": f"{random.randint(1, 100)}MB",
                "medianPartitionSize": f"{random.randint(50, 500)}MB"
            }
        }

    def _generate_job_status_history(
            self,
            submit_time: datetime,
            start_time: datetime,
            end_time: datetime
    ) -> List[Dict]:
        """Generate job status transition history"""
        return [
            {
                "state": "PENDING",
                "stateStartTime": submit_time.isoformat() + "Z"
            },
            {
                "state": "SETUP_DONE",
                "stateStartTime": (submit_time + timedelta(seconds=random.randint(5, 30))).isoformat() + "Z"
            },
            {
                "state": "RUNNING",
                "stateStartTime": start_time.isoformat() + "Z"
            },
            {
                "state": "DONE",
                "stateStartTime": end_time.isoformat() + "Z"
            }
        ]

    def _build_detailed_cluster_metadata(
            self,
            project_id: str,
            cluster_name: str,
            region: str
    ) -> Dict:
        """Build ultra-detailed cluster metadata"""
        zone = self._generate_zone(region)
        cluster_uuid = str(uuid.uuid4())

        return {
            "clusterName": cluster_name,
            "clusterUuid": cluster_uuid,
            "projectId": project_id,
            "region": region,
            "zone": zone,
            "config": self._generate_detailed_cluster_config(),
            "status": {
                "state": random.choice(["CREATING", "RUNNING", "UPDATING", "STOPPING", "STOPPED", "DELETING"]),
                "stateStartTime": datetime.now().isoformat() + "Z",
                "detail": random.choice([
                    "Cluster is being provisioned",
                    "All nodes are healthy and running",
                    "Updating cluster configuration",
                    "Shutting down gracefully"
                ])
            },
            "statusHistory": self._generate_cluster_status_history(),
            "metrics": self._generate_cluster_metrics(),
            "nodeGroups": self._generate_node_group_details(),
            "virtualClusterConfig": self._generate_virtual_cluster_config() if random.random() < 0.2 else None
        }

    def _generate_cluster_status_history(self) -> List[Dict]:
        """Generate cluster state transition history"""
        now = datetime.now()
        return [
            {
                "state": "CREATING",
                "stateStartTime": (now - timedelta(hours=2, minutes=30)).isoformat() + "Z",
                "detail": "Cluster creation initiated"
            },
            {
                "state": "RUNNING",
                "stateStartTime": (now - timedelta(hours=2)).isoformat() + "Z",
                "detail": "Cluster is operational"
            }
        ]

    def _generate_cluster_metrics(self) -> Dict:
        """Generate real-time cluster metrics"""
        num_workers = random.randint(2, 100)
        cluster_name = self._generate_cluster_name()

        return {
            "yarnMetrics": {
                "activeNodes": num_workers,
                "lostNodes": 0,
                "unhealthyNodes": random.randint(0, max(1, num_workers // 20)),
                "decommissioningNodes": 0,
                "decommissionedNodes": 0,
                "rebootedNodes": random.randint(0, max(1, num_workers // 50)),
                "allocatedContainers": random.randint(10, 500),
                "reservedContainers": random.randint(0, 50),
                "pendingContainers": random.randint(0, 100),
                "totalMemoryMB": num_workers * random.choice([32768, 65536, 131072]),
                "allocatedMemoryMB": random.randint(10000, 100000),
                "reservedMemoryMB": random.randint(0, 10000),
                "availableMemoryMB": random.randint(5000, 50000),
                "totalVirtualCores": num_workers * random.choice([16, 32, 64]),
                "allocatedVirtualCores": random.randint(50, 500),
                "reservedVirtualCores": random.randint(0, 50),
                "availableVirtualCores": random.randint(20, 200),
                "containersAllocated": random.randint(100, 10000),
                "containersReleased": random.randint(50, 5000),
                "containersPending": random.randint(0, 100),
                "appsSubmitted": random.randint(10, 1000),
                "appsRunning": random.randint(1, 50),
                "appsPending": random.randint(0, 20),
                "appsCompleted": random.randint(10, 500),
                "appsKilled": random.randint(0, 10),
                "appsFailed": random.randint(0, 20)
            },
            "hdfsMetrics": {
                "capacityTotal": f"{random.randint(1000, 100000)}GB",
                "capacityUsed": f"{random.randint(100, 50000)}GB",
                "capacityRemaining": f"{random.randint(500, 50000)}GB",
                "capacityUsedPercentage": f"{random.uniform(10, 90):.2f}%",
                "blockPoolUsed": f"{random.randint(50, 10000)}GB",
                "blockPoolUsedPercentage": f"{random.uniform(5, 50):.2f}%",
                "filesTotal": random.randint(10000, 10000000),
                "blocksTotal": random.randint(100000, 100000000),
                "corruptBlocks": random.randint(0, 10),
                "missingBlocks": random.randint(0, 5),
                "underReplicatedBlocks": random.randint(0, 100),
                "numLiveDataNodes": num_workers,
                "numDeadDataNodes": 0,
                "numStaleDataNodes": random.randint(0, max(1, num_workers // 20)),
                "totalLoad": random.randint(1, 1000),
                "snapshotStats": {
                    "snapshottableDirectories": random.randint(0, 10),
                    "snapshots": random.randint(0, 50)
                }
            },
            "systemMetrics": {
                "nodes": [{
                    "nodeName": f"cluster-{cluster_name}-m",
                    "nodeType": "MASTER",
                    "cpuUsage": f"{random.uniform(20, 80):.2f}%",
                    "memoryUsage": f"{random.uniform(30, 70):.2f}%",
                    "diskUsage": f"{random.uniform(10, 60):.2f}%",
                    "networkRxBytes": random.randint(1000000000, 100000000000),
                    "networkTxBytes": random.randint(1000000000, 100000000000),
                    "uptime": f"{random.randint(1, 720)}h"
                }] + [
                             {
                                 "nodeName": f"cluster-{cluster_name}-w-{i}",
                                 "nodeType": "WORKER",
                                 "cpuUsage": f"{random.uniform(30, 95):.2f}%",
                                 "memoryUsage": f"{random.uniform(40, 90):.2f}%",
                                 "diskUsage": f"{random.uniform(20, 80):.2f}%",
                                 "networkRxBytes": random.randint(1000000000, 100000000000),
                                 "networkTxBytes": random.randint(1000000000, 100000000000),
                                 "uptime": f"{random.randint(1, 720)}h"
                             }
                             for i in range(min(3, num_workers))  # Sample 3 workers
                         ]
            },
            "sparkMetrics": {
                "activeApplications": random.randint(0, 20),
                "completedApplications": random.randint(10, 500),
                "totalExecutors": random.randint(10, 200),
                "activeExecutors": random.randint(5, 150),
                "deadExecutors": random.randint(0, 10)
            }
        }

    def _generate_node_group_details(self) -> List[Dict]:
        """Generate node group configuration details"""
        return [
            {
                "name": "primary-workers",
                "roles": ["WORKER"],
                "numInstances": random.randint(2, 50),
                "instanceGroupConfig": {
                    "machineType": random.choice(["n1-standard-8", "n1-highmem-8", "n2-standard-8"]),
                    "diskConfig": {
                        "bootDiskType": "pd-standard",
                        "bootDiskSizeGb": 500
                    },
                    "preemptibility": "NON_PREEMPTIBLE"
                }
            },
            {
                "name": "secondary-workers",
                "roles": ["WORKER"],
                "numInstances": random.randint(0, 20),
                "instanceGroupConfig": {
                    "machineType": random.choice(["n1-standard-4", "e2-standard-4"]),
                    "diskConfig": {
                        "bootDiskType": "pd-standard",
                        "bootDiskSizeGb": 100
                    },
                    "preemptibility": random.choice(["PREEMPTIBLE", "SPOT"])
                }
            } if random.random() < 0.4 else None
        ]

    def _generate_virtual_cluster_config(self) -> Dict:
        """Generate virtual cluster (GKE) configuration"""
        return {
            "kubernetesClusterConfig": {
                "gkeClusterConfig": {
                    "gkeClusterTarget": f"projects/{self.faker.word()}/locations/{self._generate_region()}/clusters/gke-cluster-{random.randint(1, 100)}",
                    "nodePoolTarget": [{
                        "nodePool": "dataproc-pool",
                        "roles": ["DEFAULT"],
                        "nodePoolConfig": {
                            "config": {
                                "machineType": "n1-standard-4",
                                "diskSizeGb": 100,
                                "diskType": "pd-standard"
                            },
                            "locations": [self._generate_zone(self._generate_region())],
                            "autoscaling": {
                                "minNodeCount": 2,
                                "maxNodeCount": 50
                            }
                        }
                    }]
                },
                "kubernetesNamespace": f"dataproc-namespace-{random.randint(1, 100)}",
                "kubernetesSoftwareConfig": {
                    "componentVersion": {
                        "SPARK": "3.3.2"
                    }
                }
            }
        }

    def _build_spark_application_metadata(
            self,
            project_id: str,
            cluster_name: str,
            region: str,
            event_type: DataprocEventType,
            timestamp: datetime
    ) -> Dict:
        """Build Spark application-level detailed metadata"""
        app_id = f"application_{int(timestamp.timestamp() * 1000)}_{random.randint(1, 9999):04d}"

        metadata = {
            "applicationId": app_id,
            "applicationName": f"spark-app-{uuid.uuid4()}",
            "sparkVersion": random.choice(["3.1.3", "3.2.1", "3.3.2", "3.4.0"]),
            "timestamp": timestamp.isoformat() + "Z",
            "clusterName": cluster_name,
            "region": region
        }

        if event_type == DataprocEventType.SPARK_STAGE_START:
            metadata.update({
                "stageInfo": {
                    "stageId": random.randint(0, 100),
                    "attemptId": 0,
                    "stageName": random.choice([
                        "WholeStageCodegen (1)",
                        "Exchange hashpartitioning",
                        "FileScan parquet",
                        "Aggregate"
                    ]),
                    "numTasks": random.randint(10, 1000),
                    "parentIds": [random.randint(0, 50)] if random.random() < 0.5 else [],
                    "details": "org.apache.spark.sql.execution.aggregate.HashAggregateExec",
                    "rddInfo": [{
                        "rddId": random.randint(0, 1000),
                        "name": random.choice(["MapPartitionsRDD", "ShuffledRowRDD", "FileScanRDD"]),
                        "numPartitions": random.randint(10, 1000),
                        "storageLevel": "NONE",
                        "numCachedPartitions": 0,
                        "memSize": 0,
                        "diskSize": 0
                    }]
                }
            })

        elif event_type == DataprocEventType.SPARK_STAGE_COMPLETE:
            metadata.update({
                "stageInfo": {
                    "stageId": random.randint(0, 100),
                    "attemptId": 0,
                    "completionTime": timestamp.isoformat() + "Z",
                    "failureReason": None,
                    "accumulables": self._generate_stage_accumulables()
                },
                "stageMetrics": {
                    "executorRunTime": random.randint(1000, 60000),
                    "executorCpuTime": random.randint(500, 50000),
                    "executorDeserializeTime": random.randint(10, 1000),
                    "executorDeserializeCpuTime": random.randint(10, 1000),
                    "resultSize": random.randint(1000, 10000000),
                    "jvmGcTime": random.randint(100, 10000),
                    "resultSerializationTime": random.randint(10, 1000),
                    "memoryBytesSpilled": random.randint(0, 1000000000),
                    "diskBytesSpilled": random.randint(0, 10000000000),
                    "peakExecutionMemory": random.randint(1000000, 10000000000),
                    "inputMetrics": {
                        "bytesRead": random.randint(1000000, 10000000000),
                        "recordsRead": random.randint(10000, 100000000)
                    },
                    "outputMetrics": {
                        "bytesWritten": random.randint(1000000, 10000000000),
                        "recordsWritten": random.randint(10000, 100000000)
                    },
                    "shuffleReadMetrics": {
                        "remoteBlocksFetched": random.randint(0, 10000),
                        "localBlocksFetched": random.randint(0, 10000),
                        "fetchWaitTime": random.randint(0, 60000),
                        "remoteBytesRead": random.randint(0, 10000000000),
                        "remoteBytesReadToDisk": random.randint(0, 1000000000),
                        "localBytesRead": random.randint(0, 10000000000),
                        "recordsRead": random.randint(0, 100000000)
                    },
                    "shuffleWriteMetrics": {
                        "bytesWritten": random.randint(0, 10000000000),
                        "writeTime": random.randint(0, 60000),
                        "recordsWritten": random.randint(0, 100000000)
                    }
                }
            })

        elif event_type == DataprocEventType.SPARK_TASK_START:
            metadata.update({
                "taskInfo": {
                    "taskId": random.randint(0, 100000),
                    "index": random.randint(0, 1000),
                    "attemptNumber": 0,
                    "launchTime": timestamp.isoformat() + "Z",
                    "executorId": str(random.randint(1, 100)),
                    "host": f"worker-{random.randint(0, 50)}.internal",
                    "taskLocality": random.choice(["PROCESS_LOCAL", "NODE_LOCAL", "RACK_LOCAL", "ANY"]),
                    "speculative": False
                }
            })

        elif event_type == DataprocEventType.SPARK_TASK_COMPLETE:
            metadata.update({
                "taskInfo": {
                    "taskId": random.randint(0, 100000),
                    "finishTime": timestamp.isoformat() + "Z",
                    "failed": False,
                    "killed": False,
                    "accumulables": []
                },
                "taskMetrics": {
                    "executorDeserializeTime": random.randint(10, 1000),
                    "executorDeserializeCpuTime": random.randint(10, 1000),
                    "executorRunTime": random.randint(100, 60000),
                    "executorCpuTime": random.randint(50, 50000),
                    "resultSize": random.randint(1000, 10000000),
                    "jvmGcTime": random.randint(10, 5000),
                    "resultSerializationTime": random.randint(10, 1000),
                    "memoryBytesSpilled": random.randint(0, 1000000000),
                    "diskBytesSpilled": random.randint(0, 10000000000),
                    "peakExecutionMemory": random.randint(1000000, 1000000000)
                }
            })

        elif event_type == DataprocEventType.SPARK_EXECUTOR_ADDED:
            metadata.update({
                "executorInfo": {
                    "executorId": str(random.randint(1, 100)),
                    "executorHost": f"worker-{random.randint(0, 50)}.internal",
                    "port": random.randint(40000, 50000),
                    "totalCores": random.choice([4, 8, 16]),
                    "logUrlMap": {
                        "stdout": f"http://worker-{random.randint(0, 50)}:8042/node/containerlogs/container_{random.randint(1000000000000, 9999999999999)}/stdout",
                        "stderr": f"http://worker-{random.randint(0, 50)}:8042/node/containerlogs/container_{random.randint(1000000000000, 9999999999999)}/stderr"
                    },
                    "attributes": {},
                    "resources": {
                        "memory": f"{random.choice([8, 16, 32])}GB",
                        "cores": str(random.choice([4, 8, 16]))
                    }
                }
            })

        elif event_type == DataprocEventType.SPARK_EXECUTOR_REMOVED:
            metadata.update({
                "executorId": str(random.randint(1, 100)),
                "removedReason": random.choice([
                    "Command exited with code 1",
                    "Executor heartbeat timed out",
                    "Lost connection to driver",
                    "Container killed by YARN"
                ]),
                "executorHost": f"worker-{random.randint(0, 50)}.internal",
                "port": random.randint(40000, 50000)
            })

        elif event_type == DataprocEventType.SPARK_SQL_QUERY:
            metadata.update({
                "executionId": random.randint(0, 1000),
                "description": random.choice([
                    "SELECT * FROM table WHERE date = '2025-12-27'",
                    "INSERT INTO output_table SELECT * FROM input_table WHERE partition_date >= '2025-01-01'",
                    "CREATE TABLE result AS SELECT user_id, COUNT(*) as cnt FROM events GROUP BY user_id",
                    "UPDATE target_table SET status = 'processed' WHERE job_id = 12345"
                ]),
                "details": "org.apache.spark.sql.execution.datasources.v2.BatchScanExec",
                "physicalPlanDescription": self._generate_physical_plan(),
                "sparkPlanInfo": {
                    "nodeName": "WholeStageCodegen (1)",
                    "simpleString": "WholeStageCodegen (1)",
                    "children": [],
                    "metadata": {},
                    "metrics": self._generate_sql_metrics()
                },
                "modifiedConfigs": {
                    "spark.sql.adaptive.enabled": "true",
                    "spark.sql.shuffle.partitions": "200"
                }
            })

        return metadata

    def _generate_stage_accumulables(self) -> List[Dict]:
        """Generate stage accumulator values"""
        return [
            {
                "id": random.randint(0, 1000),
                "name": "number of output rows",
                "update": str(random.randint(1000, 10000000)),
                "value": str(random.randint(1000, 10000000))
            },
            {
                "id": random.randint(0, 1000),
                "name": "data size",
                "update": f"{random.randint(1, 1000)}MB",
                "value": f"{random.randint(1, 1000)}MB"
            }
        ]

    def _generate_physical_plan(self) -> str:
        """Generate Spark SQL physical plan"""
        plans = [
            """== Physical Plan ==
*(1) FileScan parquet [user_id#1,event_type#2,timestamp#3] 
Batched: true, DataFilters: [], Format: Parquet, Location: InMemoryFileIndex[gs://bucket/data], 
PartitionFilters: [], PushedFilters: [], ReadSchema: struct<user_id:bigint,event_type:string,timestamp:timestamp>""",

            """== Physical Plan ==
*(2) HashAggregate(keys=[user_id#1], functions=[count(1)])
+- Exchange hashpartitioning(user_id#1, 200), ENSURE_REQUIREMENTS, [id=#15]
   +- *(1) HashAggregate(keys=[user_id#1], functions=[partial_count(1)])
      +- *(1) FileScan parquet [user_id#1]""",

            """== Physical Plan ==
*(3) Project [user_id#1, event_count#2]
+- *(3) BroadcastHashJoin [user_id#1], [user_id#10], Inner, BuildLeft, false
   :- BroadcastExchange HashedRelationBroadcastMode(List(input[0, bigint, false])), [id=#25]
   :  +- *(1) FileScan parquet [user_id#1, event_count#2]
   +- *(2) FileScan parquet [user_id#10, additional_data#11]"""
        ]
        return random.choice(plans)

    def _generate_sql_metrics(self) -> List[Dict]:
        """Generate SQL execution metrics"""
        return [
            {
                "name": "number of output rows",
                "accumulatorId": random.randint(0, 1000),
                "metricType": "sum",
                "value": str(random.randint(1000, 10000000))
            },
            {
                "name": "data size",
                "accumulatorId": random.randint(0, 1000),
                "metricType": "size",
                "value": str(random.randint(1000000, 10000000000))
            },
            {
                "name": "scan time",
                "accumulatorId": random.randint(0, 1000),
                "metricType": "timing",
                "value": str(random.randint(100, 60000))
            }
        ]

    def _build_yarn_metadata(self, cluster_name: str) -> Dict:
        """Build detailed YARN ResourceManager metadata"""
        return {
            "component": "hadoop-yarn-resourcemanager",
            "class": "org.apache.hadoop.yarn.server.resourcemanager.ResourceTrackerService",
            "clusterName": cluster_name,
            "nodeManager": {
                "nodeId": f"worker-{random.randint(0, 100)}:8041",
                "host": f"worker-{random.randint(0, 100)}.internal",
                "rackName": f"/default-rack",
                "httpPort": 8042,
                "nodeHealthStatus": {
                    "isNodeHealthy": True,
                    "healthReport": "",
                    "lastHealthReportTime": datetime.now().isoformat() + "Z"
                },
                "capability": {
                    "memory": random.choice([32768, 65536, 131072]),
                    "vCores": random.choice([16, 32, 64])
                },
                "used": {
                    "memory": random.randint(10000, 60000),
                    "vCores": random.randint(5, 50)
                },
                "available": {
                    "memory": random.randint(5000, 50000),
                    "vCores": random.randint(5, 40)
                },
                "numContainers": random.randint(5, 50),
                "nodeLabels": ["CORE"],
                "resourceUtilization": {
                    "nodePhysicalMemoryMB": random.randint(10000, 60000),
                    "nodeVirtualMemoryMB": random.randint(15000, 90000),
                    "nodeCPUUsage": random.uniform(0.3, 0.9),
                    "aggregatedContainersPhysicalMemoryMB": random.randint(8000, 50000),
                    "aggregatedContainersVirtualMemoryMB": random.randint(12000, 75000)
                }
            },
            "message": f"NodeManager from node {self.faker.ipv4()} registered with capability: <memory:{random.choice([32768, 65536])}, vCores:{random.choice([16, 32])}>"
        }

    def _build_hdfs_metadata(self) -> Dict:
        """Build detailed HDFS NameNode/DataNode metadata"""
        return {
            "component": random.choice(["hadoop-hdfs-namenode", "hadoop-hdfs-datanode"]),
            "class": random.choice([
                "org.apache.hadoop.hdfs.StateChange",
                "org.apache.hadoop.hdfs.server.namenode.FSNamesystem",
                "org.apache.hadoop.hdfs.server.datanode.DataNode"
            ]),
            "operation": random.choice([
                "BLOCK_ALLOCATION",
                "BLOCK_REPLICATION",
                "FILE_CREATE",
                "FILE_DELETE",
                "BLOCK_REPORT"
            ]),
            "details": {
                "blockId": f"blk_{random.randint(1000000000, 9999999999)}",
                "blockPoolId": f"BP-{random.randint(1000000000, 9999999999)}-{self.faker.ipv4().replace('.', '-')}-{int(datetime.now().timestamp())}",
                "generationStamp": random.randint(1000, 100000),
                "numBytes": random.randint(67108864, 134217728),  # 64MB to 128MB
                "path": f"/user/{self.faker.user_name()}/data/part-{random.randint(0, 9999):05d}-{uuid.uuid4()}.parquet",
                "replication": random.choice([2, 3]),
                "blockLocations": [
                    {
                        "datanode": f"worker-{i}.internal:50010",
                        "storageType": random.choice(["DISK", "SSD"]),
                        "storageId": f"DS-{uuid.uuid4()}"
                    }
                    for i in range(random.choice([2, 3]))
                ],
                "underReplicated": random.choice([True, False]) if random.random() < 0.05 else False
            },
            "nameNodeMetrics": {
                "capacityTotal": random.randint(10000000000000, 100000000000000),
                "capacityUsed": random.randint(1000000000000, 50000000000000),
                "filesTotal": random.randint(100000, 10000000),
                "blocksTotal": random.randint(1000000, 100000000),
                "missingBlocks": random.randint(0, 10),
                "corruptBlocks": random.randint(0, 5),
                "underReplicatedBlocks": random.randint(0, 1000),
                "pendingReplicationBlocks": random.randint(0, 500),
                "scheduledReplicationBlocks": random.randint(0, 500)
            }
        }

    def _build_detailed_autoscaler_metadata(
            self,
            cluster_name: str,
            event_type: DataprocEventType
    ) -> Dict:
        """Build ultra-detailed autoscaler metadata"""
        current_workers = random.randint(2, 20)

        if event_type == DataprocEventType.AUTOSCALER_SCALE_UP:
            target_workers = current_workers + random.randint(5, 30)
            action = "SCALE_UP"
            reason = random.choice([
                "High YARN memory utilization detected",
                "Pending YARN containers exceeded threshold",
                "CPU utilization above scaling threshold",
                "Application resource demand increased"
            ])
            metrics = {
                "yarnMemoryUtilization": random.uniform(0.85, 0.98),
                "yarnPendingMemoryMB": random.randint(50000, 200000),
                "yarnAvailableMemoryMB": random.randint(1000, 10000),
                "pendingContainers": random.randint(20, 200),
                "cpuUtilization": random.uniform(0.75, 0.95),
                "applicationBacklog": random.randint(5, 50)
            }
        else:
            target_workers = max(2, current_workers - random.randint(2, 10))
            action = "SCALE_DOWN"
            reason = random.choice([
                "Low cluster utilization detected",
                "Idle worker nodes identified",
                "Resource demand decreased",
                "Cost optimization triggered"
            ])
            metrics = {
                "yarnMemoryUtilization": random.uniform(0.10, 0.35),
                "yarnAllocatedMemoryMB": random.randint(5000, 20000),
                "yarnTotalMemoryMB": random.randint(100000, 500000),
                "idleWorkerNodes": random.randint(5, 15),
                "cpuUtilization": random.uniform(0.10, 0.30),
                "idleDurationMinutes": random.randint(10, 60)
            }

        return {
            "clusterName": cluster_name,
            "clusterUuid": str(uuid.uuid4()),
            "action": action,
            "reason": reason,
            "timestamp": datetime.now().isoformat() + "Z",
            "workerConfig": {
                "currentWorkerCount": current_workers,
                "targetWorkerCount": target_workers,
                "minWorkerCount": 2,
                "maxWorkerCount": 100,
                "secondaryWorkerCount": random.randint(0, 10)
            },
            "metrics": metrics,
            "scalingDecision": {
                "decisionTime": datetime.now().isoformat() + "Z",
                "evaluationPeriodMinutes": random.randint(2, 10),
                "cooldownPeriodMinutes": random.randint(2, 5),
                "scaleUpThreshold": 0.80,
                "scaleDownThreshold": 0.30,
                "gracefulDecommissionTimeout": "1h"
            },
            "autoscalingPolicy": {
                "policyId": f"autoscaling-policy-{random.randint(1, 100)}",
                "algorithm": random.choice(["BASIC", "ADVANCED"]),
                "basicAlgorithm": {
                    "yarnConfig": {
                        "scaleUpFactor": random.uniform(1.0, 2.0),
                        "scaleDownFactor": random.uniform(0.5, 1.0),
                        "gracefulDecommissionTimeout": "1h"
                    }
                },
                "secondaryWorkerConfig": {
                    "minInstances": 0,
                    "maxInstances": 50,
                    "weight": 1
                }
            },
            "estimatedCost": {
                "currentHourlyCost": f"${random.uniform(5, 50):.2f}",
                "projectedHourlyCost": f"${random.uniform(5, 50):.2f}",
                "monthlySavings": f"${random.uniform(100, 5000):.2f}" if action == "SCALE_DOWN" else None
            }
        }

    def _build_batch_metadata(self, project_id: str, region: str) -> Dict:
        """Build batch workload metadata"""
        batch_id = str(uuid.uuid4())

        return {
            "batchId": batch_id,
            "batchUuid": str(uuid.uuid4()),
            "name": f"projects/{project_id}/locations/{region}/batches/{batch_id}",
            "type": random.choice(["SPARK", "PYSPARK", "SPARK_R", "SPARK_SQL"]),
            "state": random.choice(["PENDING", "RUNNING", "SUCCEEDED", "FAILED", "CANCELLED"]),
            "stateTime": datetime.now().isoformat() + "Z",
            "creator": self._generate_principal_email(),
            "labels": {
                "environment": random.choice(["prod", "dev"]),
                "team": random.choice(["data-eng", "ml-ops"])
            },
            "runtimeInfo": {
                "approximateUsage": {
                    "milliDcuSeconds": str(random.randint(100000, 10000000)),
                    "shuffleStorageGbSeconds": str(random.randint(100, 10000))
                }
            }
        }

    def _build_session_metadata(self, project_id: str, region: str) -> Dict:
        """Build interactive session metadata"""
        session_id = str(uuid.uuid4())

        return {
            "sessionId": session_id,
            "sessionUuid": str(uuid.uuid4()),
            "name": f"projects/{project_id}/locations/{region}/sessions/{session_id}",
            "sessionType": random.choice(["SPARK", "PYSPARK", "SPARK_R", "SPARK_SQL"]),
            "state": random.choice(["CREATING", "ACTIVE", "IDLE", "TERMINATING", "TERMINATED"]),
            "stateTime": datetime.now().isoformat() + "Z",
            "creator": self._generate_principal_email(),
            "jupyterSession": {
                "kernel": random.choice(["python3", "spark", "pyspark"]),
                "displayName": f"Interactive Session {random.randint(1, 100)}"
            },
            "runtimeInfo": {
                "approximateUsage": {
                    "milliDcuSeconds": str(random.randint(10000, 1000000))
                }
            },
            "environmentConfig": {
                "executionConfig": {
                    "serviceAccount": f"{self.faker.word()}@{project_id}.iam.gserviceaccount.com",
                    "subnetworkUri": f"projects/{project_id}/regions/{region}/subnetworks/default"
                },
                "peripheralsConfig": {
                    "sparkHistoryServerConfig": {
                        "dataprocCluster": f"projects/{project_id}/regions/{region}/clusters/history-server"
                    }
                }
            }
        }
