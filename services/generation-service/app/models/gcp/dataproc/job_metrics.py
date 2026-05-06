"""
DataProc job metrics model.
"""

from dataclasses import dataclass, field
from typing import Dict, Any, Optional


@dataclass
class SparkJobMetrics:
    """
    Spark-specific job metrics.
    """

    # Application metrics
    application_id: str
    """Spark application ID"""

    # Stage metrics
    num_stages: int = 0
    """Number of stages"""

    num_tasks: int = 0
    """Number of tasks"""

    num_executors: int = 0
    """Number of executors"""

    # Data metrics
    input_bytes: int = 0
    """Input bytes read"""

    output_bytes: int = 0
    """Output bytes written"""

    shuffle_read_bytes: int = 0
    """Shuffle read bytes"""

    shuffle_write_bytes: int = 0
    """Shuffle write bytes"""

    # Execution metrics
    executor_run_time_ms: int = 0
    """Executor run time in milliseconds"""

    executor_cpu_time_ms: int = 0
    """Executor CPU time in milliseconds"""

    # Memory metrics
    peak_execution_memory_bytes: int = 0
    """Peak execution memory"""

    result_size_bytes: int = 0
    """Result size"""

    # Record metrics
    input_records: int = 0
    """Input records"""

    output_records: int = 0
    """Output records"""

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary"""
        return {
            "applicationId": self.application_id,
            "numStages": self.num_stages,
            "numTasks": self.num_tasks,
            "numExecutors": self.num_executors,
            "inputBytes": str(self.input_bytes),
            "outputBytes": str(self.output_bytes),
            "shuffleReadBytes": str(self.shuffle_read_bytes),
            "shuffleWriteBytes": str(self.shuffle_write_bytes),
            "executorRunTimeMs": str(self.executor_run_time_ms),
            "executorCpuTimeMs": str(self.executor_cpu_time_ms),
            "peakExecutionMemoryBytes": str(self.peak_execution_memory_bytes),
            "resultSizeBytes": str(self.result_size_bytes),
            "inputRecords": str(self.input_records),
            "outputRecords": str(self.output_records)
        }


@dataclass
class YarnApplicationMetrics:
    """
    YARN application metrics.
    """

    application_id: str
    """YARN application ID"""

    tracking_url: Optional[str] = None
    """Application tracking URL"""

    allocated_mb: int = 0
    """Allocated memory in MB"""

    allocated_vcores: int = 0
    """Allocated virtual cores"""

    running_containers: int = 0
    """Number of running containers"""

    progress: float = 0.0
    """Progress percentage (0.0 to 1.0)"""

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary"""
        result = {
            "applicationId": self.application_id,
            "allocatedMB": self.allocated_mb,
            "allocatedVCores": self.allocated_vcores,
            "runningContainers": self.running_containers,
            "progress": self.progress
        }

        if self.tracking_url:
            result["trackingUrl"] = self.tracking_url

        return result


@dataclass
class JobMetrics:
    """
    Complete job metrics.
    """

    spark_metrics: Optional[SparkJobMetrics] = None
    """Spark job metrics"""

    yarn_metrics: Optional[YarnApplicationMetrics] = None
    """YARN application metrics"""

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary"""
        result = {}

        if self.spark_metrics:
            result["sparkMetrics"] = self.spark_metrics.to_dict()

        if self.yarn_metrics:
            result["yarnMetrics"] = self.yarn_metrics.to_dict()

        return result
