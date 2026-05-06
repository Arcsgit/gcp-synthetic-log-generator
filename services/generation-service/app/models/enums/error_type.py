from enum import Enum


class ErrorType(str, Enum):
    """
    Common error types for GCP services.
    Based on gRPC status codes and GCP error responses.
    """

    # BigQuery Errors
    PERMISSION_DENIED = "PERMISSION_DENIED"
    NOT_FOUND = "NOT_FOUND"
    INVALID_ARGUMENT = "INVALID_ARGUMENT"
    INTERNAL = "INTERNAL"
    DEADLINE_EXCEEDED = "DEADLINE_EXCEEDED"
    RESOURCE_EXHAUSTED = "RESOURCE_EXHAUSTED"
    ALREADY_EXISTS = "ALREADY_EXISTS"

    # Query Errors
    INVALID_QUERY = "INVALID_QUERY"
    SYNTAX_ERROR = "SYNTAX_ERROR"
    QUOTA_EXCEEDED = "QUOTA_EXCEEDED"

    # Data Errors
    SCHEMA_MISMATCH = "SCHEMA_MISMATCH"
    INVALID_SCHEMA = "INVALID_SCHEMA"
    DATA_CORRUPTION = "DATA_CORRUPTION"

    # Resource Errors
    TABLE_NOT_FOUND = "TABLE_NOT_FOUND"
    DATASET_NOT_FOUND = "DATASET_NOT_FOUND"
    JOB_NOT_FOUND = "JOB_NOT_FOUND"

    # Authentication/Authorization
    UNAUTHENTICATED = "UNAUTHENTICATED"
    AUTHENTICATION_FAILED = "AUTHENTICATION_FAILED"
    AUTHORIZATION_FAILED = "AUTHORIZATION_FAILED"

    # Network/Connection
    UNAVAILABLE = "UNAVAILABLE"
    CONNECTION_ERROR = "CONNECTION_ERROR"
    TIMEOUT = "TIMEOUT"

    def get_code(self) -> int:
        """Get gRPC status code"""
        code_map = {
            "PERMISSION_DENIED": 7,
            "NOT_FOUND": 5,
            "INVALID_ARGUMENT": 3,
            "INTERNAL": 13,
            "DEADLINE_EXCEEDED": 4,
            "RESOURCE_EXHAUSTED": 8,
            "ALREADY_EXISTS": 6,
            "INVALID_QUERY": 3,
            "SYNTAX_ERROR": 3,
            "QUOTA_EXCEEDED": 8,
            "SCHEMA_MISMATCH": 3,
            "INVALID_SCHEMA": 3,
            "DATA_CORRUPTION": 13,
            "TABLE_NOT_FOUND": 5,
            "DATASET_NOT_FOUND": 5,
            "JOB_NOT_FOUND": 5,
            "UNAUTHENTICATED": 16,
            "AUTHENTICATION_FAILED": 16,
            "AUTHORIZATION_FAILED": 7,
            "UNAVAILABLE": 14,
            "CONNECTION_ERROR": 14,
            "TIMEOUT": 4,
        }
        return code_map.get(self.value, 13)

    def get_message(self) -> str:
        """Get human-readable error message"""
        message_map = {
            "PERMISSION_DENIED": "Access Denied: Permission denied to access resource",
            "NOT_FOUND": "Not found: Resource was not found",
            "INVALID_ARGUMENT": "Invalid argument: Request contains invalid parameters",
            "INTERNAL": "Internal error: An internal error occurred",
            "DEADLINE_EXCEEDED": "Deadline exceeded: Operation timed out",
            "RESOURCE_EXHAUSTED": "Resource exhausted: Quota or limit exceeded",
            "ALREADY_EXISTS": "Already exists: Resource already exists",
            "INVALID_QUERY": "Invalid query: Query contains errors",
            "SYNTAX_ERROR": "Syntax error: SQL syntax is incorrect",
            "QUOTA_EXCEEDED": "Quota exceeded: Daily or concurrent quota limit reached",
            "SCHEMA_MISMATCH": "Schema mismatch: Data does not match table schema",
            "INVALID_SCHEMA": "Invalid schema: Schema definition is invalid",
            "DATA_CORRUPTION": "Data corruption: Data is corrupted or unreadable",
            "TABLE_NOT_FOUND": "Table not found: Specified table does not exist",
            "DATASET_NOT_FOUND": "Dataset not found: Specified dataset does not exist",
            "JOB_NOT_FOUND": "Job not found: Specified job does not exist",
            "UNAUTHENTICATED": "Unauthenticated: Authentication credentials are missing or invalid",
            "AUTHENTICATION_FAILED": "Authentication failed: Could not verify identity",
            "AUTHORIZATION_FAILED": "Authorization failed: Insufficient permissions",
            "UNAVAILABLE": "Unavailable: Service is temporarily unavailable",
            "CONNECTION_ERROR": "Connection error: Failed to establish connection",
            "TIMEOUT": "Timeout: Operation took too long to complete",
        }
        return message_map.get(self.value, "Unknown error occurred")

    def get_status(self) -> str:
        """Get status string"""
        return self.value
