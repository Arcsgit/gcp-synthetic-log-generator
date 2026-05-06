"""
Networking resource reference models.
"""

from typing import Optional
from pydantic import BaseModel, Field


class VpcReference(BaseModel):
    """Reference to a VPC network and subnet."""

    project_id: str
    vpc_name: str
    subnet_name: str
    region: str
    subnetwork_uri: str = Field(description="Full URI: projects/.../subnetworks/...")
    network_uri: str = Field(description="Full URI: projects/.../networks/...")

    class Config:
        json_schema_extra = {
            "example": {
                "project_id": "my-project",
                "vpc_name": "vpc-prod",
                "subnet_name": "subnet-prod",
                "region": "us-central1",
                "subnetwork_uri": "projects/my-project/regions/us-central1/subnetworks/subnet-prod",
                "network_uri": "projects/my-project/global/networks/vpc-prod"
            }
        }


class InstanceReference(BaseModel):
    """Reference to a Compute Engine instance (flow log endpoint)."""

    project_id: str
    zone: str
    instance_name: str
    instance_id: str
    machine_type: str
    internal_ip: str
    external_ip: Optional[str] = None
