"""
PySpark job builder for DataProc.
"""

from typing import Dict, Any
from datetime import datetime
import random

from .spark_job_builder import SparkJobBuilder
from app.models.gcp.dataproc.job_configuration import PySparkJobConfig


class PySparkJobBuilder(SparkJobBuilder):
    """
    Builder for PySpark jobs.

    Extends SparkJobBuilder with Python-specific configuration.
    """

    def build_job_config(
            self,
            complexity: str = "medium",
            **kwargs
    ) -> Dict[str, Any]:
        """
        Build PySpark job configuration.

        Args:
            complexity: Job complexity
            **kwargs: Additional configuration

        Returns:
            Job configuration dictionary
        """
        main_script, python_files, args = self.dataproc_gen.generate_pyspark_job_config()

        # Create PySpark job config
        pyspark_config = PySparkJobConfig(
            main_python_file_uri=main_script,
            python_file_uris=python_files,
            args=args,
            properties={
                "spark.executor.memory": self._get_executor_memory(complexity),
                "spark.executor.cores": str(self._get_executor_cores(complexity)),
                "spark.python.version": "3",
                "spark.pyspark.python": "/usr/bin/python3",
                "spark.pyspark.driver.python": "/usr/bin/python3",
                "spark.dynamicAllocation.enabled": "true",
                "spark.shuffle.service.enabled": "true"
            }
        )

        return pyspark_config.to_dict()
