from typing import Optional
from pydantic import BaseModel, Field


class TableDataChange(BaseModel):
    """
    Table data change event (insert/update/delete).
    Reference: https://cloud.google.com/bigquery/docs/reference/auditlogs/rest/Shared.Types/BigQueryAuditMetadata.TableDataChange
    """
    reason: str  # JOB, STREAMING_API, QUERY
    job_name: Optional[str] = Field(None, alias="jobName")
    inserted_rows_count: Optional[int] = Field(None, alias="insertedRowsCount")
    deleted_rows_count: Optional[int] = Field(None, alias="deletedRowsCount")
    updated_rows_count: Optional[int] = Field(None, alias="updatedRowsCount")
    truncated: Optional[bool] = None

    class Config:
        populate_by_name = True
