from typing import Optional, Dict, Any
from pydantic import BaseModel, Field

from app.models.bigquery.audit_metadata import BigQueryAuditMetadata


class AuthenticationInfo(BaseModel):
    """Authentication information"""
    principal_email: str = Field(alias="principalEmail")
    principal_subject: Optional[str] = Field(None, alias="principalSubject")
    service_account_delegation_info: Optional[list] = Field(
        default_factory=list,
        alias="serviceAccountDelegationInfo"
    )

    class Config:
        populate_by_name = True


class RequestAttributes(BaseModel):
    """Request attributes"""
    time: Optional[str] = None
    reason: Optional[str] = None
    auth: Optional[Dict[str, Any]] = None

    class Config:
        populate_by_name = True


class RequestMetadata(BaseModel):
    """Request metadata"""
    caller_ip: str = Field(alias="callerIp")
    caller_supplied_user_agent: str = Field(alias="callerSuppliedUserAgent")
    caller_network: Optional[str] = Field(None, alias="callerNetwork")
    request_attributes: Optional[RequestAttributes] = Field(None, alias="requestAttributes")
    destination_attributes: Optional[Dict[str, Any]] = Field(
        default_factory=dict,
        alias="destinationAttributes"
    )

    class Config:
        populate_by_name = True


class AuthorizationInfo(BaseModel):
    """Authorization information"""
    permission: str
    granted: bool
    resource_attributes: Optional[Dict[str, Any]] = Field(None, alias="resourceAttributes")

    class Config:
        populate_by_name = True


class Status(BaseModel):
    """Status information"""
    code: int
    message: Optional[str] = None
    details: Optional[list] = None

    class Config:
        populate_by_name = True


class ServiceData(BaseModel):
    """Service data"""
    type: str = Field(
        default="type.googleapis.com/google.cloud.bigquery.logging.v1.AuditData",
        alias="@type"
    )

    class Config:
        populate_by_name = True


class ProtoPayload(BaseModel):
    """
    Proto payload for BigQuery audit logs.
    Reference: https://cloud.google.com/logging/docs/reference/audit/auditlog/rest/Shared.Types/AuditLog
    """
    type: str = Field(
        default="type.googleapis.com/google.cloud.audit.AuditLog",
        alias="@type"
    )
    service_name: str = Field(default="bigquery.googleapis.com", alias="serviceName")
    method_name: str = Field(alias="methodName")
    resource_name: str = Field(alias="resourceName")
    authentication_info: AuthenticationInfo = Field(alias="authenticationInfo")
    authorization_info: Optional[list] = Field(default_factory=list, alias="authorizationInfo")
    request_metadata: RequestMetadata = Field(alias="requestMetadata")
    request: Optional[Dict[str, Any]] = None
    response: Optional[Dict[str, Any]] = Field(default_factory=dict)
    status: Status
    service_data: Optional[ServiceData] = Field(None, alias="serviceData")
    metadata: BigQueryAuditMetadata

    class Config:
        populate_by_name = True
