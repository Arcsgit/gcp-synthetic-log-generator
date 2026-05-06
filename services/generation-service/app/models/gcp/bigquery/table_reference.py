"""BigQuery table and dataset reference models"""

from dataclasses import dataclass
from typing import Optional, Dict, Any


@dataclass
class DatasetReference:
    """
    Reference to a BigQuery dataset.

    Based on: https://cloud.google.com/bigquery/docs/reference/rest/v2/DatasetReference
    """

    project_id: str
    """Project ID"""

    dataset_id: str
    """Dataset ID"""

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary"""
        return {
            "projectId": self.project_id,
            "datasetId": self.dataset_id,
        }

    @property
    def resource_name(self) -> str:
        """Get full resource name"""
        return f"projects/{self.project_id}/datasets/{self.dataset_id}"

    @property
    def full_id(self) -> str:
        """Get full ID in format: project_id.dataset_id"""
        return f"{self.project_id}.{self.dataset_id}"


@dataclass
class TableReference:
    """
    Reference to a BigQuery table.

    Based on: https://cloud.google.com/bigquery/docs/reference/rest/v2/TableReference
    """

    project_id: str
    """Project ID"""

    dataset_id: str
    """Dataset ID"""

    table_id: str
    """Table ID"""

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary"""
        return {
            "projectId": self.project_id,
            "datasetId": self.dataset_id,
            "tableId": self.table_id,
        }

    @property
    def resource_name(self) -> str:
        """Get full resource name"""
        return f"projects/{self.project_id}/datasets/{self.dataset_id}/tables/{self.table_id}"

    @property
    def full_id(self) -> str:
        """Get full ID in SQL format: project_id.dataset_id.table_id"""
        return f"{self.project_id}.{self.dataset_id}.{self.table_id}"

    @property
    def legacy_sql_id(self) -> str:
        """Get legacy SQL format: [project_id:dataset_id.table_id]"""
        return f"[{self.project_id}:{self.dataset_id}.{self.table_id}]"

    @property
    def standard_sql_id(self) -> str:
        """Get standard SQL format with backticks"""
        return f"`{self.project_id}.{self.dataset_id}.{self.table_id}`"

    @property
    def dataset_reference(self) -> DatasetReference:
        """Get the dataset reference"""
        return DatasetReference(
            project_id=self.project_id,
            dataset_id=self.dataset_id
        )

    def to_string(self) -> str:
        """
        Convert to standard BigQuery table reference string.

        Format: project_id.dataset_id.table_id
        or: project_id:dataset_id.table_id (legacy format)

        Returns:
            String representation of table reference
        """
        return f"{self.project_id}.{self.dataset_id}.{self.table_id}"

    def to_legacy_string(self) -> str:
        """
        Convert to legacy BigQuery table reference string.

        Format: project_id:dataset_id.table_id

        Returns:
            Legacy string representation
        """
        return f"{self.project_id}:{self.dataset_id}.{self.table_id}"

    @classmethod
    def from_string(cls, reference_string: str) -> "TableReference":
        """
        Parse a table reference string into TableReference object.

        Supports both formats:
        - project_id.dataset_id.table_id
        - project_id:dataset_id.table_id

        Args:
            reference_string: Table reference string

        Returns:
            TableReference object

        Raises:
            ValueError: If string format is invalid
        """
        # Replace legacy separator
        reference_string = reference_string.replace(":", ".")

        parts = reference_string.split(".")

        if len(parts) != 3:
            raise ValueError(
                f"Invalid table reference string: {reference_string}. "
                f"Expected format: project_id.dataset_id.table_id"
            )

        return cls(
            project_id=parts[0],
            dataset_id=parts[1],
            table_id=parts[2]
        )

    def __str__(self) -> str:
        """String representation"""
        return self.to_string()

    def __repr__(self) -> str:
        """Developer representation"""
        return f"TableReference({self.project_id}.{self.dataset_id}.{self.table_id})"