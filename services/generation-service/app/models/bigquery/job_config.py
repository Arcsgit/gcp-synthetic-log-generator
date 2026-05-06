from typing import Optional, List
from pydantic import BaseModel, Field
from enum import Enum


class StatementType(str, Enum):
    """SQL statement types"""
    SELECT = "SELECT"
    INSERT = "INSERT"
    UPDATE = "UPDATE"
    DELETE = "DELETE"
    CREATE_TABLE = "CREATE_TABLE"
    CREATE_VIEW = "CREATE_VIEW"
    DROP_TABLE = "DROP_TABLE"
    MERGE = "MERGE"
    SCRIPT = "SCRIPT"
    CREATE_DATASET = "CREATE_DATASET"
    ALTER_TABLE = "ALTER_TABLE"


class QueryConfig(BaseModel):
    """Query job configuration"""
    query: str
    statement_type: StatementType = Field(alias="statementType")
    destination_table: Optional[str] = Field(None, alias="destinationTable")
    default_dataset: Optional[str] = Field(None, alias="defaultDataset")
    priority: Optional[str] = None  # INTERACTIVE, BATCH
    use_query_cache: Optional[bool] = Field(None, alias="useQueryCache")
    use_legacy_sql: Optional[bool] = Field(None, alias="useLegacySql")
    create_disposition: Optional[str] = Field(None, alias="createDisposition")
    write_disposition: Optional[str] = Field(None, alias="writeDisposition")

    class Config:
        populate_by_name = True
        use_enum_values = True


class LoadConfig(BaseModel):
    """Load job configuration"""
    source_uris: List[str] = Field(alias="sourceUris")
    destination_table: str = Field(alias="destinationTable")
    source_format: str = Field(alias="sourceFormat")  # CSV, JSON, AVRO, PARQUET
    autodetect: Optional[bool] = None
    write_disposition: Optional[str] = Field(None, alias="writeDisposition")
    create_disposition: Optional[str] = Field(None, alias="createDisposition")
    schema_json: Optional[str] = Field(None, alias="schemaJson")

    class Config:
        populate_by_name = True


class ExtractConfig(BaseModel):
    """Extract job configuration"""
    source_table: str = Field(alias="sourceTable")
    destination_uris: List[str] = Field(alias="destinationUris")
    destination_format: str = Field(alias="destinationFormat")  # CSV, JSON, AVRO
    compression: Optional[str] = None  # NONE, GZIP, SNAPPY

    class Config:
        populate_by_name = True


class JobConfig(BaseModel):
    """
    Job configuration for different job types.
    Reference: https://cloud.google.com/bigquery/docs/reference/auditlogs/rest/Shared.Types/BigQueryAuditMetadata.JobConfig
    """
    type: str  # QUERY, LOAD, EXTRACT
    query_config: Optional[QueryConfig] = Field(None, alias="queryConfig")
    load_config: Optional[LoadConfig] = Field(None, alias="loadConfig")
    extract_config: Optional[ExtractConfig] = Field(None, alias="extractConfig")
    labels: Optional[dict] = None

    class Config:
        populate_by_name = True
