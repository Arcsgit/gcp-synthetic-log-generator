from typing import Optional, List
from datetime import datetime
from pydantic import BaseModel, Field


class TableReference(BaseModel):
    """Table reference"""
    project_id: str = Field(alias="projectId")
    dataset_id: str = Field(alias="datasetId")
    table_id: str = Field(alias="tableId")

    class Config:
        populate_by_name = True


class QueryStatistics(BaseModel):
    """Query-specific statistics"""
    total_processed_bytes: Optional[int] = Field(None, alias="totalProcessedBytes")
    total_billed_bytes: Optional[int] = Field(None, alias="totalBilledBytes")
    billing_tier: Optional[int] = Field(None, alias="billingTier")
    referenced_tables: Optional[List[TableReference]] = Field(None, alias="referencedTables")
    referenced_views: Optional[List[TableReference]] = Field(None, alias="referencedViews")
    output_row_count: Optional[int] = Field(None, alias="outputRowCount")
    cache_hit: Optional[bool] = Field(None, alias="cacheHit")

    class Config:
        populate_by_name = True


class LoadStatistics(BaseModel):
    """Load job statistics"""
    total_output_bytes: Optional[int] = Field(None, alias="totalOutputBytes")
    output_rows: Optional[int] = Field(None, alias="outputRows")

    class Config:
        populate_by_name = True


class JobStatistics(BaseModel):
    """
    Job execution statistics.
    Reference: https://cloud.google.com/bigquery/docs/reference/auditlogs/rest/Shared.Types/BigQueryAuditMetadata.JobStatistics
    """
    create_time: Optional[datetime] = Field(None, alias="createTime")
    start_time: Optional[datetime] = Field(None, alias="startTime")
    end_time: Optional[datetime] = Field(None, alias="endTime")
    total_slot_ms: Optional[int] = Field(None, alias="totalSlotMs")
    total_processed_bytes: Optional[int] = Field(None, alias="totalProcessedBytes")
    total_billed_bytes: Optional[int] = Field(None, alias="totalBilledBytes")
    billing_tier: Optional[int] = Field(None, alias="billingTier")
    total_tables_processed: Optional[int] = Field(None, alias="totalTablesProcessed")
    query_output_row_count: Optional[int] = Field(None, alias="queryOutputRowCount")
    referenced_tables: Optional[List[TableReference]] = Field(None, alias="referencedTables")
    referenced_views: Optional[List[TableReference]] = Field(None, alias="referencedViews")
    query_stats: Optional[QueryStatistics] = Field(None, alias="queryStats")
    load_stats: Optional[LoadStatistics] = Field(None, alias="loadStats")

    class Config:
        populate_by_name = True
        json_encoders = {
            datetime: lambda v: v.isoformat() + 'Z' if v else None
        }
