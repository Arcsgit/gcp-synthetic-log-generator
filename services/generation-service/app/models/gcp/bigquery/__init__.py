"""
BigQuery-specific models for audit logs.

These models represent BigQuery API structures as documented at:
https://cloud.google.com/bigquery/docs/reference/rest/v2
"""

from .job_reference import JobReference
from .table_reference import TableReference, DatasetReference
from .job_configuration import (
    JobConfiguration,
    QueryConfiguration,
    LoadConfiguration,
    ExtractConfiguration,
    CopyConfiguration
)
from .job_statistics import (
    JobStatistics,
    QueryStatistics,
    LoadStatistics,
    ExtractStatistics,
    ScriptStatistics
)
from .job_status import JobStatus, ErrorResult
from .table_schema import TableSchema, TableFieldSchema

__all__ = [
    "JobReference",
    "TableReference",
    "DatasetReference",
    "JobConfiguration",
    "QueryConfiguration",
    "LoadConfiguration",
    "ExtractConfiguration",
    "CopyConfiguration",
    "JobStatistics",
    "QueryStatistics",
    "LoadStatistics",
    "ExtractStatistics",
    "ScriptStatistics",
    "JobStatus",
    "ErrorResult",
    "TableSchema",
    "TableFieldSchema",
]
