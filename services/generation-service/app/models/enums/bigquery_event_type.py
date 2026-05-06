from enum import Enum


class BigQueryEventType(str, Enum):
    """
    BigQuery event types based on official audit log documentation.
    Reference: https://cloud.google.com/bigquery/docs/reference/auditlogs
    """

    # Job Events
    QUERY_JOB = "QUERY_JOB"
    LOAD_JOB = "LOAD_JOB"
    EXTRACT_JOB = "EXTRACT_JOB"
    COPY_JOB = "COPY_JOB"

    # Table Events
    TABLE_READ = "TABLE_READ"
    TABLE_CHANGE = "TABLE_CHANGE"
    TABLE_INSERT = "TABLE_INSERT"
    TABLE_UPDATE = "TABLE_UPDATE"
    TABLE_DELETE = "TABLE_DELETE"

    # Dataset Events
    DATASET_OPERATION = "DATASET_OPERATION"
    DATASET_INSERT = "DATASET_INSERT"
    DATASET_UPDATE = "DATASET_UPDATE"
    DATASET_DELETE = "DATASET_DELETE"

    # Query Events
    GET_QUERY_RESULTS = "GET_QUERY_RESULTS"

    def get_method_name(self) -> str:
        """Get corresponding GCP API method name"""
        method_map = {
            "QUERY_JOB": "google.cloud.bigquery.v2.JobService.InsertJob",
            "LOAD_JOB": "google.cloud.bigquery.v2.JobService.InsertJob",
            "EXTRACT_JOB": "google.cloud.bigquery.v2.JobService.InsertJob",
            "COPY_JOB": "google.cloud.bigquery.v2.JobService.InsertJob",
            "TABLE_READ": "google.cloud.bigquery.v2.TableDataService.List",
            "TABLE_CHANGE": "google.cloud.bigquery.v2.JobService.InsertJob",
            "TABLE_INSERT": "google.cloud.bigquery.v2.TableService.InsertTable",
            "TABLE_UPDATE": "google.cloud.bigquery.v2.TableService.UpdateTable",
            "TABLE_DELETE": "google.cloud.bigquery.v2.TableService.DeleteTable",
            "DATASET_OPERATION": "google.cloud.bigquery.v2.DatasetService.InsertDataset",
            "DATASET_INSERT": "google.cloud.bigquery.v2.DatasetService.InsertDataset",
            "DATASET_UPDATE": "google.cloud.bigquery.v2.DatasetService.UpdateDataset",
            "DATASET_DELETE": "google.cloud.bigquery.v2.DatasetService.DeleteDataset",
            "GET_QUERY_RESULTS": "google.cloud.bigquery.v2.JobService.GetQueryResults",
        }
        return method_map.get(self.value, "google.cloud.bigquery.v2.JobService.InsertJob")

    def get_display_name(self) -> str:
        """Get human-readable display name"""
        display_map = {
            "QUERY_JOB": "Query Job",
            "LOAD_JOB": "Load Job",
            "EXTRACT_JOB": "Extract Job",
            "COPY_JOB": "Copy Job",
            "TABLE_READ": "Table Data Read",
            "TABLE_CHANGE": "Table Data Change",
            "TABLE_INSERT": "Table Insert",
            "TABLE_UPDATE": "Table Update",
            "TABLE_DELETE": "Table Delete",
            "DATASET_OPERATION": "Dataset Operation",
            "DATASET_INSERT": "Dataset Insert",
            "DATASET_UPDATE": "Dataset Update",
            "DATASET_DELETE": "Dataset Delete",
            "GET_QUERY_RESULTS": "Get Query Results",
        }
        return display_map.get(self.value, self.value)
