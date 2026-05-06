"""
Generator for realistic DataProc data.
"""

import random
from typing import List, Tuple
from datetime import datetime

from .base_data_generator import BaseDataGenerator


class DataProcDataGenerator(BaseDataGenerator):
    """Generates realistic DataProc job data"""

    # Cluster name patterns
    CLUSTER_PREFIXES = [
        "spark-cluster", "hadoop-cluster", "etl-cluster",
        "ml-training", "data-pipeline", "analytics-cluster",
        "batch-processing", "streaming-cluster"
    ]

    # Spark application names
    SPARK_APP_NAMES = [
        "ETL Pipeline", "Data Transformation", "Feature Engineering",
        "Model Training", "Batch Processing", "Stream Processing",
        "Data Aggregation", "Join Operation", "Data Validation"
    ]

    # Main classes for Spark jobs
    MAIN_CLASSES = [
        "com.example.spark.ETLPipeline",
        "com.company.analytics.DataProcessor",
        "com.data.pipeline.TransformJob",
        "com.ml.training.ModelTrainer",
        "com.batch.processor.BatchJob",
        "com.streaming.app.StreamProcessor"
    ]

    # PySpark script names
    PYSPARK_SCRIPTS = [
        "etl_pipeline.py", "data_transform.py", "feature_extraction.py",
        "model_training.py", "batch_process.py", "stream_process.py",
        "data_validation.py", "aggregation.py"
    ]

    def __init__(self, project_id: str, seed: int = None):
        """Initialize DataProc data generator"""
        super().__init__(seed)
        self.project_id = project_id
        self._cluster_cache: List[str] = []

    def generate_cluster_name(self) -> str:
        """Generate realistic cluster name"""
        prefix = random.choice(self.CLUSTER_PREFIXES)
        suffix = random.randint(1, 999)
        env = random.choice(["prod", "dev", "staging", "test"])

        cluster_name = f"{prefix}-{env}-{suffix}"

        if cluster_name not in self._cluster_cache:
            self._cluster_cache.append(cluster_name)

        return cluster_name

    def get_random_cluster(self) -> str:
        """Get random cluster from cache or generate new"""
        if self._cluster_cache and random.random() > 0.3:
            return random.choice(self._cluster_cache)
        return self.generate_cluster_name()

    def generate_job_id(self) -> str:
        """Generate realistic job ID"""
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        random_suffix = self.generate_id(length=8)
        return f"job_{timestamp}_{random_suffix}"

    def generate_spark_application_id(self) -> str:
        """Generate Spark application ID"""
        timestamp = int(datetime.now().timestamp() * 1000)
        app_num = random.randint(1, 9999)
        return f"application_{timestamp}_{app_num:04d}"

    def generate_yarn_application_id(self) -> str:
        """Generate YARN application ID"""
        timestamp = int(datetime.now().timestamp())
        app_num = random.randint(1, 9999)
        return f"application_{timestamp}_{app_num:04d}"

    def generate_spark_job_config(self) -> Tuple[str, str, List[str], List[str]]:
        """
        Generate Spark job configuration.

        Returns:
            Tuple of (main_class, jar_uri, jar_files, args)
        """
        main_class = random.choice(self.MAIN_CLASSES)

        # Generate JAR URIs
        bucket = f"gs://{self.project_id}-spark-jobs"
        jar_uri = f"{bucket}/jars/spark-job-1.0.jar"

        jar_files = [
            f"{bucket}/libs/spark-core-3.5.0.jar",
            f"{bucket}/libs/spark-sql-3.5.0.jar"
        ]

        # Generate arguments
        args = [
            "--input", f"gs://{self.project_id}-data/input",
            "--output", f"gs://{self.project_id}-data/output",
            "--date", datetime.now().strftime("%Y-%m-%d"),
            "--partitions", str(random.randint(10, 100))
        ]

        return main_class, jar_uri, jar_files, args

    def generate_pyspark_job_config(self) -> Tuple[str, List[str], List[str]]:
        """
        Generate PySpark job configuration.

        Returns:
            Tuple of (main_script, python_files, args)
        """
        script_name = random.choice(self.PYSPARK_SCRIPTS)
        bucket = f"gs://{self.project_id}-pyspark-jobs"

        main_script = f"{bucket}/scripts/{script_name}"

        python_files = [
            f"{bucket}/libs/utils.py",
            f"{bucket}/libs/transformations.py"
        ]

        args = [
            "--input-path", f"gs://{self.project_id}-data/raw",
            "--output-path", f"gs://{self.project_id}-data/processed",
            "--date", datetime.now().strftime("%Y-%m-%d")
        ]

        return main_script, python_files, args

    def generate_spark_metrics(
            self,
            complexity: str = "medium"
    ) -> Tuple[int, int, int, int, int, int]:
        """
        Generate realistic Spark metrics.

        Args:
            complexity: Job complexity (simple, medium, complex)

        Returns:
            Tuple of (stages, tasks, executors, input_bytes, output_bytes, shuffle_bytes)
        """
        complexity_map = {
            "simple": {
                "stages": (1, 5),
                "tasks": (10, 100),
                "executors": (2, 5),
                "input_mb": (10, 1000),
                "output_mb": (5, 500),
                "shuffle_mb": (1, 100)
            },
            "medium": {
                "stages": (5, 20),
                "tasks": (100, 1000),
                "executors": (5, 20),
                "input_mb": (1000, 50000),
                "output_mb": (500, 25000),
                "shuffle_mb": (100, 10000)
            },
            "complex": {
                "stages": (20, 100),
                "tasks": (1000, 10000),
                "executors": (20, 100),
                "input_mb": (50000, 500000),
                "output_mb": (25000, 250000),
                "shuffle_mb": (10000, 100000)
            }
        }

        params = complexity_map.get(complexity, complexity_map["medium"])

        num_stages = random.randint(*params["stages"])
        num_tasks = random.randint(*params["tasks"])
        num_executors = random.randint(*params["executors"])

        input_bytes = random.randint(*params["input_mb"]) * 1024 * 1024
        output_bytes = random.randint(*params["output_mb"]) * 1024 * 1024
        shuffle_bytes = random.randint(*params["shuffle_mb"]) * 1024 * 1024

        return num_stages, num_tasks, num_executors, input_bytes, output_bytes, shuffle_bytes
