"""
Spark job builder for DataProc.
"""

from typing import Dict, Any, Optional
from datetime import datetime
import random

from .base_job_builder import BaseDataProcJobBuilder
from app.models.gcp.dataproc.job_configuration import SparkJobConfig
from app.models.gcp.dataproc.job_metrics import SparkJobMetrics, YarnApplicationMetrics


class SparkJobBuilder(BaseDataProcJobBuilder):
    """
    Builder for Spark jobs.

    Generates realistic Spark job configurations and metrics.
    """

    def build_job_config(
            self,
            complexity: str = "medium",
            **kwargs
    ) -> Dict[str, Any]:
        """
        Build Spark job configuration.

        Args:
            complexity: Job complexity (simple, medium, complex)
            **kwargs: Additional configuration

        Returns:
            Job configuration dictionary
        """
        main_class, jar_uri, jar_files, args = self.dataproc_gen.generate_spark_job_config()

        # Create Spark job config
        spark_config = SparkJobConfig(
            main_class=main_class,
            main_jar_file_uri=jar_uri,
            jar_file_uris=jar_files,
            args=args,
            properties={
                "spark.executor.memory": self._get_executor_memory(complexity),
                "spark.executor.cores": str(self._get_executor_cores(complexity)),
                "spark.dynamicAllocation.enabled": "true",
                "spark.shuffle.service.enabled": "true",
                "spark.sql.adaptive.enabled": "true"
            }
        )

        return spark_config.to_dict()

    def build_spark_metrics(
            self,
            complexity: str = "medium",
            execution_time_ms: int = 300000
    ) -> Dict[str, Any]:
        """
        Build Spark job metrics.

        Args:
            complexity: Job complexity
            execution_time_ms: Execution time in milliseconds

        Returns:
            Spark metrics dictionary
        """
        # Generate metrics
        num_stages, num_tasks, num_executors, input_bytes, output_bytes, shuffle_bytes = \
            self.dataproc_gen.generate_spark_metrics(complexity)

        # Generate application ID
        app_id = self.dataproc_gen.generate_spark_application_id()

        # Calculate derived metrics
        executor_run_time = execution_time_ms * num_executors
        executor_cpu_time = int(executor_run_time * random.uniform(0.6, 0.9))

        peak_memory = self._calculate_peak_memory(complexity, num_executors)
        result_size = random.randint(1024, 1024 * 1024)  # 1KB - 1MB

        input_records = input_bytes // random.randint(100, 500)
        output_records = int(input_records * random.uniform(0.5, 1.5))

        # Create metrics
        metrics = SparkJobMetrics(
            application_id=app_id,
            num_stages=num_stages,
            num_tasks=num_tasks,
            num_executors=num_executors,
            input_bytes=input_bytes,
            output_bytes=output_bytes,
            shuffle_read_bytes=shuffle_bytes,
            shuffle_write_bytes=int(shuffle_bytes * random.uniform(0.8, 1.2)),
            executor_run_time_ms=executor_run_time,
            executor_cpu_time_ms=executor_cpu_time,
            peak_execution_memory_bytes=peak_memory,
            result_size_bytes=result_size,
            input_records=input_records,
            output_records=output_records
        )

        return metrics.to_dict()

    def build_yarn_metrics(
            self,
            num_executors: int,
            complexity: str = "medium"
    ) -> Dict[str, Any]:
        """
        Build YARN application metrics.

        Args:
            num_executors: Number of executors
            complexity: Job complexity

        Returns:
            YARN metrics dictionary
        """
        app_id = self.dataproc_gen.generate_yarn_application_id()

        # Calculate resources
        memory_per_executor = self._get_executor_memory_mb(complexity)
        cores_per_executor = self._get_executor_cores(complexity)

        allocated_mb = memory_per_executor * num_executors
        allocated_vcores = cores_per_executor * num_executors
        running_containers = num_executors + 1  # +1 for driver

        # Generate tracking URL
        tracking_url = (
            f"http://{self.dataproc_gen.get_random_cluster()}-m:8088/proxy/{app_id}/"
        )

        metrics = YarnApplicationMetrics(
            application_id=app_id,
            tracking_url=tracking_url,
            allocated_mb=allocated_mb,
            allocated_vcores=allocated_vcores,
            running_containers=running_containers,
            progress=1.0  # Completed
        )

        return metrics.to_dict()

    def _get_executor_memory(self, complexity: str) -> str:
        """Get executor memory based on complexity"""
        memory_map = {
            "simple": ["2g", "4g"],
            "medium": ["4g", "8g", "16g"],
            "complex": ["16g", "32g", "64g"]
        }
        return random.choice(memory_map.get(complexity, memory_map["medium"]))

    def _get_executor_memory_mb(self, complexity: str) -> int:
        """Get executor memory in MB"""
        memory_str = self._get_executor_memory(complexity)
        gb = int(memory_str[:-1])
        return gb * 1024

    def _get_executor_cores(self, complexity: str) -> int:
        """Get executor cores based on complexity"""
        cores_map = {
            "simple": [2, 4],
            "medium": [4, 8],
            "complex": [8, 16]
        }
        return random.choice(cores_map.get(complexity, cores_map["medium"]))

    def _calculate_peak_memory(self, complexity: str, num_executors: int) -> int:
        """Calculate peak execution memory"""
        base_memory_map = {
            "simple": 1024 * 1024 * 512,  # 512 MB
            "medium": 1024 * 1024 * 2048,  # 2 GB
            "complex": 1024 * 1024 * 8192  # 8 GB
        }

        base_memory = base_memory_map.get(complexity, base_memory_map["medium"])
        return base_memory * num_executors
