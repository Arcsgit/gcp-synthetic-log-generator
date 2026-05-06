from typing import Optional
from pydantic import BaseModel, Field

from app.models.bigquery.job_config import JobConfig
from app.models.bigquery.job_statistics import JobStatistics
from app.models.bigquery.job_status import JobStatus

class JobName(BaseModel):
    """Job name identifier"""
    project_id: str = Field(alias="projectId")
    job_id: str = Field(alias="jobId")
    location: str

    class Config:
        populate_by_name = True


class Job(BaseModel):
    """Complete job information"""
    job_name: JobName = Field(alias="jobName")
    job_config: JobConfig = Field(alias="jobConfig")
    job_stats: Optional[JobStatistics] = Field(None, alias="jobStats")
    job_status: JobStatus = Field(alias="jobStatus")

    class Config:
        populate_by_name = True


class JobChange(BaseModel):
    """
    Job change event containing state transitions.
    Reference: https://cloud.google.com/bigquery/docs/reference/auditlogs/rest/Shared.Types/BigQueryAuditMetadata.JobChange
    """
    before: str  # PENDING, RUNNING
    after: str  # DONE, FAILED
    job: Job

    class Config:
        populate_by_name = True
