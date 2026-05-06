from typing import Optional
from pydantic import BaseModel, Field

from app.models.bigquery.job_change import JobChange
from app.models.bigquery.table_data_read import TableDataRead
from app.models.bigquery.table_data_change import TableDataChange


class DatasetInfo(BaseModel):
    """Dataset information"""
    project_id: str = Field(alias="projectId")
    dataset_id: str = Field(alias="datasetId")

    class Config:
        populate_by_name = True


class DatasetChange(BaseModel):
    """Dataset change event"""
    reason: str  # CREATE, UPDATE, DELETE
    dataset: DatasetInfo

    class Config:
        populate_by_name = True


class TableInfo(BaseModel):
    """Table information"""
    project_id: str = Field(alias="projectId")
    dataset_id: str = Field(alias="datasetId")
    table_id: str = Field(alias="tableId")

    class Config:
        populate_by_name = True


class TableCreation(BaseModel):
    """Table creation event"""
    table: TableInfo
    reason: str  # JOB, QUERY

    class Config:
        populate_by_name = True


class BigQueryAuditMetadata(BaseModel):
    """
    BigQuery Audit Metadata following official GCP schema.
    Reference: https://cloud.google.com/bigquery/docs/reference/auditlogs
    """
    type: str = Field(
        default="type.googleapis.com/google.cloud.audit.BigQueryAuditMetadata",
        alias="@type"
    )
    job_change: Optional[JobChange] = Field(None, alias="jobChange")
    table_data_read: Optional[TableDataRead] = Field(None, alias="tableDataRead")
    table_data_change: Optional[TableDataChange] = Field(None, alias="tableDataChange")
    dataset_change: Optional[DatasetChange] = Field(None, alias="datasetChange")
    table_creation: Optional[TableCreation] = Field(None, alias="tableCreation")

    class Config:
        populate_by_name = True
