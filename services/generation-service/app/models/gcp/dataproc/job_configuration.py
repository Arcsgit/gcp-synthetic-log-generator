"""
DataProc job configuration model.
"""

from dataclasses import dataclass, field
from typing import Optional, List, Dict, Any


@dataclass
class SparkJobConfig:
    """
    Spark job configuration.
    """

    main_class: Optional[str] = None
    """Main class for Spark job"""

    main_jar_file_uri: Optional[str] = None
    """Main JAR file URI"""

    jar_file_uris: List[str] = field(default_factory=list)
    """JAR file URIs"""

    file_uris: List[str] = field(default_factory=list)
    """File URIs"""

    archive_uris: List[str] = field(default_factory=list)
    """Archive URIs"""

    args: List[str] = field(default_factory=list)
    """Job arguments"""

    properties: Dict[str, str] = field(default_factory=dict)
    """Spark properties"""

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary"""
        result = {}

        if self.main_class:
            result["mainClass"] = self.main_class

        if self.main_jar_file_uri:
            result["mainJarFileUri"] = self.main_jar_file_uri

        if self.jar_file_uris:
            result["jarFileUris"] = self.jar_file_uris

        if self.file_uris:
            result["fileUris"] = self.file_uris

        if self.archive_uris:
            result["archiveUris"] = self.archive_uris

        if self.args:
            result["args"] = self.args

        if self.properties:
            result["properties"] = self.properties

        return result


@dataclass
class PySparkJobConfig:
    """
    PySpark job configuration.
    """

    main_python_file_uri: str
    """Main Python file URI"""

    python_file_uris: List[str] = field(default_factory=list)
    """Python file URIs"""

    jar_file_uris: List[str] = field(default_factory=list)
    """JAR file URIs"""

    file_uris: List[str] = field(default_factory=list)
    """File URIs"""

    archive_uris: List[str] = field(default_factory=list)
    """Archive URIs"""

    args: List[str] = field(default_factory=list)
    """Job arguments"""

    properties: Dict[str, str] = field(default_factory=dict)
    """Spark properties"""

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary"""
        result = {
            "mainPythonFileUri": self.main_python_file_uri
        }

        if self.python_file_uris:
            result["pythonFileUris"] = self.python_file_uris

        if self.jar_file_uris:
            result["jarFileUris"] = self.jar_file_uris

        if self.file_uris:
            result["fileUris"] = self.file_uris

        if self.archive_uris:
            result["archiveUris"] = self.archive_uris

        if self.args:
            result["args"] = self.args

        if self.properties:
            result["properties"] = self.properties

        return result


@dataclass
class JobConfiguration:
    """
    Complete job configuration.
    """

    job_type: str
    """Job type (SPARK, PYSPARK, HADOOP, HIVE, etc.)"""

    spark_job: Optional[SparkJobConfig] = None
    """Spark job configuration"""

    pyspark_job: Optional[PySparkJobConfig] = None
    """PySpark job configuration"""

    labels: Dict[str, str] = field(default_factory=dict)
    """Job labels"""

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary"""
        result = {
            "type": self.job_type
        }

        if self.spark_job:
            result["sparkJob"] = self.spark_job.to_dict()

        if self.pyspark_job:
            result["pysparkJob"] = self.pyspark_job.to_dict()

        if self.labels:
            result["labels"] = self.labels

        return result
