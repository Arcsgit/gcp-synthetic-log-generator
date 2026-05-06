"""BigQuery job configuration models"""

from dataclasses import dataclass, field
from typing import Optional, List, Dict, Any
from enum import Enum

from .table_reference import TableReference


class Priority(Enum):
    """Job priority enumeration"""
    INTERACTIVE = "INTERACTIVE"
    BATCH = "BATCH"


class WriteDisposition(Enum):
    """Write disposition enumeration"""
    WRITE_TRUNCATE = "WRITE_TRUNCATE"
    WRITE_APPEND = "WRITE_APPEND"
    WRITE_EMPTY = "WRITE_EMPTY"


class CreateDisposition(Enum):
    """Create disposition enumeration"""
    CREATE_IF_NEEDED = "CREATE_IF_NEEDED"
    CREATE_NEVER = "CREATE_NEVER"


class SourceFormat(Enum):
    """Source format for load jobs"""
    CSV = "CSV"
    NEWLINE_DELIMITED_JSON = "NEWLINE_DELIMITED_JSON"
    AVRO = "AVRO"
    PARQUET = "PARQUET"
    ORC = "ORC"


class DestinationFormat(Enum):
    """Destination format for extract jobs"""
    CSV = "CSV"
    NEWLINE_DELIMITED_JSON = "NEWLINE_DELIMITED_JSON"
    AVRO = "AVRO"
    PARQUET = "PARQUET"


@dataclass
class QueryConfiguration:
    """
    Configuration for a query job.

    Based on: https://cloud.google.com/bigquery/docs/reference/rest/v2/Job#JobConfigurationQuery
    """

    query: str
    """SQL query to execute"""

    use_legacy_sql: bool = False
    """Use legacy SQL syntax"""

    use_query_cache: bool = True
    """Use cached results if available"""

    destination_table: Optional[TableReference] = None
    """Destination table for query results"""

    create_disposition: str = "CREATE_IF_NEEDED"
    """Table creation mode"""

    write_disposition: str = "WRITE_TRUNCATE"
    """Table write mode"""

    priority: str = "INTERACTIVE"
    """Job priority"""

    allow_large_results: bool = False
    """Allow large result sets"""

    flatten_results: bool = True
    """Flatten nested/repeated fields"""

    maximum_billing_tier: int = 1
    """Maximum billing tier"""

    maximum_bytes_billed: Optional[int] = None
    """Maximum bytes that will be billed"""

    parameter_mode: Optional[str] = None
    """Parameter mode (POSITIONAL or NAMED)"""

    query_parameters: Optional[List[Dict[str, Any]]] = field(default_factory=list)
    """Query parameters for parameterized queries"""

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary"""
        result = {
            "query": self.query,
            "useLegacySql": self.use_legacy_sql,
            "useQueryCache": self.use_query_cache,
            "createDisposition": self.create_disposition,
            "writeDisposition": self.write_disposition,
            "priority": self.priority,
            "allowLargeResults": self.allow_large_results,
            "flattenResults": self.flatten_results,
            "maximumBillingTier": self.maximum_billing_tier,
        }

        if self.destination_table:
            result["destinationTable"] = self.destination_table.to_dict()

        if self.maximum_bytes_billed:
            result["maximumBytesBilled"] = str(self.maximum_bytes_billed)

        if self.parameter_mode:
            result["parameterMode"] = self.parameter_mode

        if self.query_parameters:
            result["queryParameters"] = self.query_parameters

        return result


@dataclass
class LoadConfiguration:
    """
    Configuration for a load job.

    Based on: https://cloud.google.com/bigquery/docs/reference/rest/v2/Job#JobConfigurationLoad
    """

    source_uris: List[str]
    """URIs of source files"""

    destination_table: TableReference
    """Destination table"""

    source_format: str = "CSV"
    """Source data format"""

    create_disposition: str = "CREATE_IF_NEEDED"
    """Table creation mode"""

    write_disposition: str = "WRITE_TRUNCATE"
    """Table write mode"""

    skip_leading_rows: int = 0
    """Number of header rows to skip (CSV only)"""

    field_delimiter: str = ","
    """Field delimiter (CSV only)"""

    allow_quoted_newlines: bool = False
    """Allow quoted newlines (CSV only)"""

    allow_jagged_rows: bool = False
    """Allow rows with missing trailing columns (CSV only)"""

    ignore_unknown_values: bool = False
    """Ignore extra values not in schema"""

    max_bad_records: int = 0
    """Maximum number of bad records to allow"""

    autodetect: bool = False
    """Auto-detect schema"""

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary"""
        return {
            "sourceUris": self.source_uris,
            "destinationTable": self.destination_table.to_dict(),
            "sourceFormat": self.source_format,
            "createDisposition": self.create_disposition,
            "writeDisposition": self.write_disposition,
            "skipLeadingRows": self.skip_leading_rows,
            "fieldDelimiter": self.field_delimiter,
            "allowQuotedNewlines": self.allow_quoted_newlines,
            "allowJaggedRows": self.allow_jagged_rows,
            "ignoreUnknownValues": self.ignore_unknown_values,
            "maxBadRecords": self.max_bad_records,
            "autodetect": self.autodetect,
        }


@dataclass
class ExtractConfiguration:
    """
    Configuration for an extract job.

    Based on: https://cloud.google.com/bigquery/docs/reference/rest/v2/Job#JobConfigurationExtract
    """

    source_table: TableReference
    """Source table to extract"""

    destination_uris: List[str]
    """Destination URIs in Cloud Storage"""

    destination_format: str = "CSV"
    """Output format"""

    compression: str = "NONE"
    """Compression type (NONE, GZIP, SNAPPY)"""

    field_delimiter: str = ","
    """Field delimiter (CSV only)"""

    print_header: bool = True
    """Print header row (CSV only)"""

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary"""
        return {
            "sourceTable": self.source_table.to_dict(),
            "destinationUris": self.destination_uris,
            "destinationFormat": self.destination_format,
            "compression": self.compression,
            "fieldDelimiter": self.field_delimiter,
            "printHeader": self.print_header,
        }


@dataclass
class CopyConfiguration:
    """
    Configuration for a copy job.

    Based on: https://cloud.google.com/bigquery/docs/reference/rest/v2/Job#JobConfigurationTableCopy
    """

    source_tables: List[TableReference]
    """Source tables"""

    destination_table: TableReference
    """Destination table"""

    create_disposition: str = "CREATE_IF_NEEDED"
    """Table creation mode"""

    write_disposition: str = "WRITE_TRUNCATE"
    """Table write mode"""

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary"""
        return {
            "sourceTables": [t.to_dict() for t in self.source_tables],
            "destinationTable": self.destination_table.to_dict(),
            "createDisposition": self.create_disposition,
            "writeDisposition": self.write_disposition,
        }


@dataclass
class JobConfiguration:
    """
    Complete job configuration.

    Based on: https://cloud.google.com/bigquery/docs/reference/rest/v2/Job#JobConfiguration
    """

    job_type: str
    """Job type (QUERY, LOAD, EXTRACT, COPY)"""

    query: Optional[QueryConfiguration] = None
    load: Optional[LoadConfiguration] = None
    extract: Optional[ExtractConfiguration] = None
    copy: Optional[CopyConfiguration] = None

    dry_run: bool = False
    """If true, validate but don't execute"""

    labels: Optional[Dict[str, str]] = None
    """Job labels"""

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary"""
        result = {
            "jobType": self.job_type,
            "dryRun": self.dry_run,
        }

        if self.query:
            result["query"] = self.query.to_dict()
        if self.load:
            result["load"] = self.load.to_dict()
        if self.extract:
            result["extract"] = self.extract.to_dict()
        if self.copy:
            result["copy"] = self.copy.to_dict()
        if self.labels:
            result["labels"] = self.labels

        return result
