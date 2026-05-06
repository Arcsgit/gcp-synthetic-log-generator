"""
BigQuery job statistics models.

Contains detailed performance metrics, billing information, and execution statistics.
"""

from dataclasses import dataclass, field
from typing import Optional, List, Dict, Any
from datetime import datetime

from .table_reference import TableReference


@dataclass
class QueryStatistics:
    """
    Statistics for a query job.

    Based on: https://cloud.google.com/bigquery/docs/reference/rest/v2/Job#JobStatistics2
    """

    # Bytes metrics
    total_bytes_processed: int
    """Total bytes processed by the query"""

    total_bytes_billed: int
    """Total bytes billed for the query"""

    billing_tier: int
    """Billing tier for the query"""

    # Slot time
    total_slot_ms: int
    """Total slot milliseconds consumed"""

    # Cache
    cache_hit: bool
    """Whether the query result was from cache"""

    # Query plan
    statement_type: str
    """Type of SQL statement (SELECT, INSERT, UPDATE, etc.)"""

    # DDL
    ddl_operation_performed: Optional[str] = None
    """DDL operation performed (CREATE, ALTER, DROP)"""

    ddl_target_table: Optional[TableReference] = None
    """Target table for DDL operation"""

    # DML
    dml_stats: Optional[Dict[str, Any]] = None
    """DML statistics (rows inserted/updated/deleted)"""

    # Performance
    estimated_bytes_processed: Optional[int] = None
    """Estimated bytes that would be processed"""

    total_partitions_processed: int = 0
    """Number of partitions processed"""

    total_bytes_processed_accuracy: str = "EXACT"
    """Accuracy of bytes processed (EXACT, LOWER_BOUND, UPPER_BOUND)"""

    # Query plan stages
    query_plan: Optional[List[Dict[str, Any]]] = field(default_factory=list)
    """Query execution plan stages"""

    timeline: Optional[List[Dict[str, Any]]] = field(default_factory=list)
    """Query execution timeline"""

    # Referenced resources
    referenced_tables: Optional[List[TableReference]] = field(default_factory=list)
    """Tables referenced by the query"""

    referenced_views: Optional[List[TableReference]] = field(default_factory=list)
    """Views referenced by the query"""

    referenced_routines: Optional[List[str]] = field(default_factory=list)
    """Routines (UDFs) referenced by the query"""

    # Output
    num_dml_affected_rows: int = 0
    """Number of rows affected by DML statement"""

    output_row_count: int = 0
    """Number of rows in query output"""

    # Schema
    schema: Optional[Dict[str, Any]] = None
    """Schema of the query results"""

    # Undeclared query parameters
    undeclared_query_parameters: Optional[List[Dict[str, Any]]] = None
    """Undeclared query parameters detected"""

    # BI Engine
    bi_engine_statistics: Optional[Dict[str, Any]] = None
    """BI Engine acceleration statistics"""

    # Materialized view
    materialized_view_statistics: Optional[Dict[str, Any]] = None
    """Materialized view statistics"""

    # Metadata cache
    metadata_cache_statistics: Optional[Dict[str, Any]] = None
    """Metadata cache statistics"""

    # Reservation
    reservation_usage: Optional[List[Dict[str, Any]]] = None
    """Slot reservation usage"""

    # Search statistics
    search_statistics: Optional[Dict[str, Any]] = None
    """Search query statistics"""

    # Performance insights
    performance_insights: Optional[Dict[str, Any]] = None
    """Performance optimization insights"""

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary"""
        result = {
            "totalBytesProcessed": str(self.total_bytes_processed),
            "totalBytesBilled": str(self.total_bytes_billed),
            "billingTier": self.billing_tier,
            "totalSlotMs": str(self.total_slot_ms),
            "cacheHit": self.cache_hit,
            "statementType": self.statement_type,
            "totalPartitionsProcessed": str(self.total_partitions_processed),
            "totalBytesProcessedAccuracy": self.total_bytes_processed_accuracy,
        }

        if self.estimated_bytes_processed:
            result["estimatedBytesProcessed"] = str(self.estimated_bytes_processed)

        if self.ddl_operation_performed:
            result["ddlOperationPerformed"] = self.ddl_operation_performed

        if self.ddl_target_table:
            result["ddlTargetTable"] = self.ddl_target_table.to_dict()

        if self.dml_stats:
            result["dmlStats"] = self.dml_stats

        if self.query_plan:
            result["queryPlan"] = self.query_plan

        if self.timeline:
            result["timeline"] = self.timeline

        if self.referenced_tables:
            result["referencedTables"] = [t.to_dict() for t in self.referenced_tables]

        if self.referenced_views:
            result["referencedViews"] = [v.to_dict() for v in self.referenced_views]

        if self.referenced_routines:
            result["referencedRoutines"] = self.referenced_routines

        if self.num_dml_affected_rows > 0:
            result["numDmlAffectedRows"] = str(self.num_dml_affected_rows)

        if self.output_row_count > 0:
            result["outputRowCount"] = str(self.output_row_count)

        if self.schema:
            result["schema"] = self.schema

        if self.undeclared_query_parameters:
            result["undeclaredQueryParameters"] = self.undeclared_query_parameters

        if self.bi_engine_statistics:
            result["biEngineStatistics"] = self.bi_engine_statistics

        if self.materialized_view_statistics:
            result["materializedViewStatistics"] = self.materialized_view_statistics

        if self.metadata_cache_statistics:
            result["metadataCacheStatistics"] = self.metadata_cache_statistics

        if self.reservation_usage:
            result["reservationUsage"] = self.reservation_usage

        if self.search_statistics:
            result["searchStatistics"] = self.search_statistics

        if self.performance_insights:
            result["performanceInsights"] = self.performance_insights

        return result

    @property
    def cost_usd(self) -> float:
        """
        Calculate approximate query cost in USD.
        BigQuery pricing: $5 per TB processed (on-demand)
        """
        tb_processed = self.total_bytes_billed / (1024 ** 4)
        return tb_processed * 5.0

    @property
    def cache_savings_usd(self) -> float:
        """Calculate cost savings from cache hit"""
        if self.cache_hit:
            return self.cost_usd
        return 0.0


@dataclass
class LoadStatistics:
    """
    Statistics for a load job.

    Based on: https://cloud.google.com/bigquery/docs/reference/rest/v2/Job#JobStatistics3
    """

    # Input files
    input_files: int
    """Number of input files"""

    input_file_bytes: int
    """Total bytes from input files"""

    # Output rows
    output_rows: int
    """Number of rows loaded"""

    output_bytes: int
    """Total bytes loaded"""

    # Bad records
    bad_records: int = 0
    """Number of bad records encountered"""

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary"""
        return {
            "inputFiles": str(self.input_files),
            "inputFileBytes": str(self.input_file_bytes),
            "outputRows": str(self.output_rows),
            "outputBytes": str(self.output_bytes),
            "badRecords": str(self.bad_records),
        }


@dataclass
class ExtractStatistics:
    """
    Statistics for an extract job.

    Based on: https://cloud.google.com/bigquery/docs/reference/rest/v2/Job#JobStatistics4
    """

    # Output files
    destination_uri_file_counts: List[int]
    """Number of files per destination URI"""

    # Rows
    input_rows: int = 0
    """Number of rows extracted"""

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary"""
        return {
            "destinationUriFileCounts": [str(c) for c in self.destination_uri_file_counts],
            "inputRows": str(self.input_rows),
        }


@dataclass
class CopyStatistics:
    """
    Statistics for a copy job.
    """

    rows_copied: int
    """Number of rows copied"""

    bytes_copied: int
    """Total bytes copied"""

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary"""
        return {
            "rowsCopied": str(self.rows_copied),
            "bytesCopied": str(self.bytes_copied),
        }


@dataclass
class ScriptStatistics:
    """
    Statistics for multi-statement SQL scripts.

    Based on: https://cloud.google.com/bigquery/docs/reference/rest/v2/Job#ScriptStatistics
    """

    stack_frames: List[Dict[str, Any]]
    """Stack frames for script execution"""

    evaluation_kind: str = "STATEMENT"
    """Evaluation kind (STATEMENT, EXPRESSION)"""

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary"""
        return {
            "stackFrames": self.stack_frames,
            "evaluationKind": self.evaluation_kind,
        }


@dataclass
class SessionInfo:
    """
    Information about the BigQuery session.
    """

    session_id: str
    """Session identifier"""

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary"""
        return {"sessionId": self.session_id}


@dataclass
class TransactionInfo:
    """
    Information about the transaction.
    """

    transaction_id: str
    """Transaction identifier"""

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary"""
        return {"transactionId": self.transaction_id}


@dataclass
class JobStatistics:
    """
    Complete job statistics.

    Based on: https://cloud.google.com/bigquery/docs/reference/rest/v2/Job#JobStatistics
    """

    # Timestamps (milliseconds since epoch)
    creation_time: int
    """Job creation timestamp"""

    start_time: int
    """Job start timestamp"""

    end_time: int
    """Job completion timestamp"""

    # Slot time
    total_slot_ms: int
    """Total slot milliseconds consumed across all stages"""

    # Reservation
    reservation_id: Optional[str] = None
    """Reservation used for this job"""

    # Specific statistics based on job type
    query: Optional[QueryStatistics] = None
    """Query job statistics"""

    load: Optional[LoadStatistics] = None
    """Load job statistics"""

    extract: Optional[ExtractStatistics] = None
    """Extract job statistics"""

    copy: Optional[CopyStatistics] = None
    """Copy job statistics"""

    # Script
    script_statistics: Optional[ScriptStatistics] = None
    """Script statistics for multi-statement queries"""

    # Row-level security
    row_level_security_statistics: Optional[Dict[str, Any]] = None
    """Row-level security statistics"""

    # Data masking
    data_masking_statistics: Optional[Dict[str, Any]] = None
    """Data masking statistics"""

    # Completion ratio
    completion_ratio: Optional[float] = None
    """Job completion ratio (0.0 to 1.0)"""

    # Parent job
    parent_job_id: Optional[str] = None
    """Parent job ID if this is a child job"""

    # Session
    session_info: Optional[SessionInfo] = None
    """Session information"""

    # Transaction
    transaction_info: Optional[TransactionInfo] = None
    """Transaction information"""

    # Finalized
    final_execution_duration_ms: Optional[int] = None
    """Final execution duration"""

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary"""
        result = {
            "creationTime": str(self.creation_time),
            "startTime": str(self.start_time),
            "endTime": str(self.end_time),
            "totalSlotMs": str(self.total_slot_ms),
        }

        if self.reservation_id:
            result["reservationId"] = self.reservation_id

        if self.query:
            result["query"] = self.query.to_dict()

        if self.load:
            result["load"] = self.load.to_dict()

        if self.extract:
            result["extract"] = self.extract.to_dict()

        if self.copy:
            result["copy"] = self.copy.to_dict()

        if self.script_statistics:
            result["scriptStatistics"] = self.script_statistics.to_dict()

        if self.row_level_security_statistics:
            result["rowLevelSecurityStatistics"] = self.row_level_security_statistics

        if self.data_masking_statistics:
            result["dataMaskingStatistics"] = self.data_masking_statistics

        if self.completion_ratio is not None:
            result["completionRatio"] = self.completion_ratio

        if self.parent_job_id:
            result["parentJobId"] = self.parent_job_id

        if self.session_info:
            result["sessionInfo"] = self.session_info.to_dict()

        if self.transaction_info:
            result["transactionInfo"] = self.transaction_info.to_dict()

        if self.final_execution_duration_ms:
            result["finalExecutionDurationMs"] = str(self.final_execution_duration_ms)

        return result

    @property
    def duration_seconds(self) -> float:
        """Calculate job duration in seconds"""
        return (self.end_time - self.start_time) / 1000.0

    @property
    def duration_ms(self) -> int:
        """Calculate job duration in milliseconds"""
        return self.end_time - self.start_time

    @property
    def queue_time_ms(self) -> int:
        """Calculate time spent in queue"""
        return self.start_time - self.creation_time

    @classmethod
    def create_for_query(
            cls,
            creation_time: int,
            start_time: int,
            end_time: int,
            total_slot_ms: int,
            query_stats: QueryStatistics
    ) -> "JobStatistics":
        """Factory for query job statistics"""
        return cls(
            creation_time=creation_time,
            start_time=start_time,
            end_time=end_time,
            total_slot_ms=total_slot_ms,
            query=query_stats
        )

    @classmethod
    def create_for_load(
            cls,
            creation_time: int,
            start_time: int,
            end_time: int,
            total_slot_ms: int,
            load_stats: LoadStatistics
    ) -> "JobStatistics":
        """Factory for load job statistics"""
        return cls(
            creation_time=creation_time,
            start_time=start_time,
            end_time=end_time,
            total_slot_ms=total_slot_ms,
            load=load_stats
        )

    @classmethod
    def create_for_extract(
            cls,
            creation_time: int,
            start_time: int,
            end_time: int,
            total_slot_ms: int,
            extract_stats: ExtractStatistics
    ) -> "JobStatistics":
        """Factory for extract job statistics"""
        return cls(
            creation_time=creation_time,
            start_time=start_time,
            end_time=end_time,
            total_slot_ms=total_slot_ms,
            extract=extract_stats
        )
