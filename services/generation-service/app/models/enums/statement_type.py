from enum import Enum


class StatementType(str, Enum):
    """
    SQL statement types for BigQuery queries.
    Reference: https://cloud.google.com/bigquery/docs/reference/auditlogs
    """

    # DML (Data Manipulation Language)
    SELECT = "SELECT"
    INSERT = "INSERT"
    UPDATE = "UPDATE"
    DELETE = "DELETE"
    MERGE = "MERGE"
    TRUNCATE = "TRUNCATE"

    # DDL (Data Definition Language)
    CREATE_TABLE = "CREATE_TABLE"
    CREATE_VIEW = "CREATE_VIEW"
    CREATE_MATERIALIZED_VIEW = "CREATE_MATERIALIZED_VIEW"
    CREATE_SCHEMA = "CREATE_SCHEMA"
    CREATE_DATASET = "CREATE_DATASET"
    CREATE_FUNCTION = "CREATE_FUNCTION"
    CREATE_PROCEDURE = "CREATE_PROCEDURE"

    DROP_TABLE = "DROP_TABLE"
    DROP_VIEW = "DROP_VIEW"
    DROP_MATERIALIZED_VIEW = "DROP_MATERIALIZED_VIEW"
    DROP_SCHEMA = "DROP_SCHEMA"
    DROP_DATASET = "DROP_DATASET"
    DROP_FUNCTION = "DROP_FUNCTION"
    DROP_PROCEDURE = "DROP_PROCEDURE"

    ALTER_TABLE = "ALTER_TABLE"
    ALTER_VIEW = "ALTER_VIEW"
    ALTER_MATERIALIZED_VIEW = "ALTER_MATERIALIZED_VIEW"
    ALTER_SCHEMA = "ALTER_SCHEMA"
    ALTER_DATASET = "ALTER_DATASET"

    # DCL (Data Control Language)
    GRANT = "GRANT"
    REVOKE = "REVOKE"

    # Other
    SCRIPT = "SCRIPT"
    CALL = "CALL"
    DECLARE = "DECLARE"
    SET = "SET"
    EXPORT_DATA = "EXPORT_DATA"
    EXPORT_MODEL = "EXPORT_MODEL"

    def is_dml(self) -> bool:
        """Check if this is a DML statement"""
        return self in [
            StatementType.SELECT,
            StatementType.INSERT,
            StatementType.UPDATE,
            StatementType.DELETE,
            StatementType.MERGE,
            StatementType.TRUNCATE,
        ]

    def is_ddl(self) -> bool:
        """Check if this is a DDL statement"""
        return self.value.startswith(("CREATE", "DROP", "ALTER"))

    def is_dcl(self) -> bool:
        """Check if this is a DCL statement"""
        return self in [StatementType.GRANT, StatementType.REVOKE]

    def modifies_data(self) -> bool:
        """Check if this statement modifies data"""
        return self in [
            StatementType.INSERT,
            StatementType.UPDATE,
            StatementType.DELETE,
            StatementType.MERGE,
            StatementType.TRUNCATE,
        ]
