"""
Hadoop MapReduce job builder for DataProc.
"""

from typing import Dict, Any, List
import random

from .base_job_builder import BaseDataProcJobBuilder


class HadoopJobBuilder(BaseDataProcJobBuilder):
    """
    Builder for Hadoop MapReduce jobs.
    """

    def build_job_config(
            self,
            complexity: str = "medium",
            **kwargs
    ) -> Dict[str, Any]:
        """
        Build Hadoop job configuration.

        Args:
            complexity: Job complexity
            **kwargs: Additional configuration

        Returns:
            Job configuration dictionary
        """
        bucket = f"gs://{self.project_id}-hadoop-jobs"

        # Generate main JAR
        main_jar = f"{bucket}/jars/hadoop-job-1.0.jar"

        # Generate input/output paths
        input_path = f"gs://{self.project_id}-data/input"
        output_path = f"gs://{self.project_id}-data/output"

        # Generate job arguments
        args = [
            main_jar,
            "com.example.hadoop.WordCount",
            input_path,
            output_path
        ]

        # Hadoop properties
        properties = {
            "mapreduce.job.maps": str(self._get_num_mappers(complexity)),
            "mapreduce.job.reduces": str(self._get_num_reducers(complexity)),
            "mapreduce.map.memory.mb": str(self._get_mapper_memory_mb(complexity)),
            "mapreduce.reduce.memory.mb": str(self._get_reducer_memory_mb(complexity)),
            "mapreduce.task.io.sort.mb": "256",
            "mapreduce.task.io.sort.factor": "100"
        }

        return {
            "mainJarFileUri": main_jar,
            "args": args,
            "properties": properties,
            "jarFileUris": [
                f"{bucket}/libs/hadoop-common-3.3.0.jar",
                f"{bucket}/libs/hadoop-mapreduce-client-core-3.3.0.jar"
            ]
        }

    def build_hadoop_metrics(
            self,
            complexity: str = "medium",
            execution_time_ms: int = 300000
    ) -> Dict[str, Any]:
        """
        Build Hadoop job metrics.

        Args:
            complexity: Job complexity
            execution_time_ms: Execution time in milliseconds

        Returns:
            Hadoop metrics dictionary
        """
        num_mappers = self._get_num_mappers(complexity)
        num_reducers = self._get_num_reducers(complexity)

        # Calculate data volumes
        input_bytes = self._get_input_bytes(complexity)
        output_bytes = int(input_bytes * random.uniform(0.3, 0.8))

        # Calculate records
        input_records = input_bytes // random.randint(100, 500)
        output_records = int(input_records * random.uniform(0.5, 1.2))

        return {
            "applicationId": self.dataproc_gen.generate_yarn_application_id(),
            "numMappers": num_mappers,
            "numReducers": num_reducers,
            "inputBytes": str(input_bytes),
            "outputBytes": str(output_bytes),
            "inputRecords": str(input_records),
            "outputRecords": str(output_records),
            "mapTimeMs": str(int(execution_time_ms * 0.6)),
            "reduceTimeMs": str(int(execution_time_ms * 0.4)),
            "shuffleBytes": str(int(input_bytes * random.uniform(0.5, 1.0)))
        }

    def _get_num_mappers(self, complexity: str) -> int:
        """Get number of mappers based on complexity"""
        mappers_map = {
            "simple": random.randint(2, 10),
            "medium": random.randint(10, 50),
            "complex": random.randint(50, 200)
        }
        return mappers_map.get(complexity, mappers_map["medium"])

    def _get_num_reducers(self, complexity: str) -> int:
        """Get number of reducers based on complexity"""
        reducers_map = {
            "simple": random.randint(1, 5),
            "medium": random.randint(5, 20),
            "complex": random.randint(20, 100)
        }
        return reducers_map.get(complexity, reducers_map["medium"])

    def _get_mapper_memory_mb(self, complexity: str) -> int:
        """Get mapper memory in MB"""
        memory_map = {
            "simple": 1024,
            "medium": 2048,
            "complex": 4096
        }
        return memory_map.get(complexity, memory_map["medium"])

    def _get_reducer_memory_mb(self, complexity: str) -> int:
        """Get reducer memory in MB"""
        memory_map = {
            "simple": 2048,
            "medium": 4096,
            "complex": 8192
        }
        return memory_map.get(complexity, memory_map["medium"])

    def _get_input_bytes(self, complexity: str) -> int:
        """Get input data size in bytes"""
        size_map = {
            "simple": random.randint(10, 1000) * 1024 * 1024,  # 10MB - 1GB
            "medium": random.randint(1000, 50000) * 1024 * 1024,  # 1GB - 50GB
            "complex": random.randint(50000, 500000) * 1024 * 1024  # 50GB - 500GB
        }
        return size_map.get(complexity, size_map["medium"])
