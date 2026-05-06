from pydantic import BaseModel, Field
from datetime import datetime
from typing import Optional, Dict, Any


class LogEntry(BaseModel):
    """Main audit log entry model matching GCP BigQuery audit log format"""

    timestamp: datetime = Field(..., description="Log entry timestamp in ISO format")
    receive_timestamp: datetime = Field(
        ...,
        alias="receiveTimestamp",
        description="Timestamp when log was received"
    )
    log_name: str = Field(..., alias="logName", description="Full log name path")
    severity: str = Field(..., description="Log severity (INFO, WARNING, ERROR)")
    insert_id: str = Field(..., alias="insertId", description="Unique insert ID")
    resource: Dict[str, Any] = Field(..., description="GCP resource information")
    # trace: str = Field(..., description="Trace ID for distributed tracing")
    # span_id: str = Field(..., alias="spanId", description="Span ID for distributed tracing")
    # labels: Optional[Dict[str, str]] = Field(None, description="Custom labels")
    trace: Optional[str] = Field(
        default=None,
        description="Cloud Trace trace ID (optional)"
    )
    span_id: Optional[str] = Field(
        default=None,
        description="Cloud Trace span ID (optional)"
    )

    labels: Dict[str, str] = Field(
        default_factory=dict,
        description="User-defined labels attached to the log entry"
    )
    proto_payload: Dict[str, Any] = Field(
        ...,
        alias="protoPayload",
        description="Audit log payload"
    )

    class Config:
        populate_by_name = True
        json_schema_extra = {
            "example": {
                "timestamp": "2025-12-22T06:18:20.473350Z",
                "receiveTimestamp": "2025-12-22T06:18:20.972350Z",
                "logName": "projects/error-902687/logs/cloudaudit.googleapis.com%2Factivity",
                "severity": "INFO",
                "insertId": "5e2b7713-5937-4ff5-a03b-a12abdb0dc1d",
                "resource": {
                    "type": "bigquery_dataset",
                    "labels": {
                        "project_id": "error-902687",
                        "dataset_id": "raw_sales",
                        "location": "europe-west3"
                    }
                },
                "trace": "d1015e8d-c6ad-47eb-838a-8678d0ca091b",
                "spanId": "7740965992061751",
                "labels": {
                    "compute.googleapis.com/resource_name": "debitis"
                },
                "protoPayload": {
                    "methodName": "google.cloud.bigquery.v2.DatasetService.InsertDataset",
                    "resourceName": "projects/error-902687/datasets/raw_sales",
                    "authenticationInfo": {
                        "principalEmail": "christopher.dietrich@yahoo.com"
                    },
                    "requestMetadata": {
                        "callerIp": "2.50.62.85",
                        "callerSuppliedUserAgent": "Tableau/2023.3"
                    },
                    "status": {
                        "code": 0
                    },
                    "metadata": {
                        "datasetChange": {
                            "reason": "UPDATE",
                            "dataset": {
                                "projectId": "nihil-project",
                                "datasetId": "voluptates_dataset"
                            }
                        }
                    }
                }
            }
        }
