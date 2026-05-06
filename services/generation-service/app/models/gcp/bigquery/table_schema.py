"""BigQuery table schema models"""

from dataclasses import dataclass, field
from typing import List, Optional, Dict, Any
from enum import Enum


class FieldMode(Enum):
    """Field mode enumeration"""
    NULLABLE = "NULLABLE"
    REQUIRED = "REQUIRED"
    REPEATED = "REPEATED"


class FieldType(Enum):
    """Field type enumeration"""
    STRING = "STRING"
    BYTES = "BYTES"
    INTEGER = "INTEGER"
    INT64 = "INT64"
    FLOAT = "FLOAT"
    FLOAT64 = "FLOAT64"
    NUMERIC = "NUMERIC"
    BIGNUMERIC = "BIGNUMERIC"
    BOOLEAN = "BOOLEAN"
    BOOL = "BOOL"
    TIMESTAMP = "TIMESTAMP"
    DATE = "DATE"
    TIME = "TIME"
    DATETIME = "DATETIME"
    GEOGRAPHY = "GEOGRAPHY"
    RECORD = "RECORD"
    STRUCT = "STRUCT"
    JSON = "JSON"


@dataclass
class TableFieldSchema:
    """
    Schema for a single BigQuery table field.

    Based on: https://cloud.google.com/bigquery/docs/reference/rest/v2/tables#TableFieldSchema
    """

    name: str
    """Field name"""

    type: str
    """Field data type"""

    mode: str = "NULLABLE"
    """Field mode (NULLABLE, REQUIRED, REPEATED)"""

    description: Optional[str] = None
    """Field description"""

    fields: Optional[List["TableFieldSchema"]] = None
    """Nested fields (for RECORD/STRUCT types)"""

    policy_tags: Optional[Dict[str, Any]] = None
    """Policy tags for column-level security"""

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary"""
        result = {
            "name": self.name,
            "type": self.type,
            "mode": self.mode,
        }

        if self.description:
            result["description"] = self.description

        if self.fields:
            result["fields"] = [f.to_dict() for f in self.fields]

        if self.policy_tags:
            result["policyTags"] = self.policy_tags

        return result


@dataclass
class TableSchema:
    """
    Schema for a BigQuery table.

    Based on: https://cloud.google.com/bigquery/docs/reference/rest/v2/tables#TableSchema
    """

    fields: List[TableFieldSchema] = field(default_factory=list)
    """List of field schemas"""

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary"""
        return {
            "fields": [f.to_dict() for f in self.fields]
        }

    @classmethod
    def create_simple_schema(cls, field_names: List[str]) -> "TableSchema":
        """Factory for simple schema with all STRING fields"""
        return cls(
            fields=[
                TableFieldSchema(name=name, type="STRING", mode="NULLABLE")
                for name in field_names
            ]
        )
