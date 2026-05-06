from typing import Optional, List
from pydantic import BaseModel, Field


class TableDataRead(BaseModel):
    """
    Table data read event.
    Reference: https://cloud.google.com/bigquery/docs/reference/auditlogs/rest/Shared.Types/BigQueryAuditMetadata.TableDataRead
    """
    reason: str  # JOB, TABLEDATA_LIST, GET
    job_name: Optional[str] = Field(None, alias="jobName")
    session_name: Optional[str] = Field(None, alias="sessionName")
    fields: Optional[List[str]] = None
    categories: Optional[List[str]] = None

    class Config:
        populate_by_name = True
