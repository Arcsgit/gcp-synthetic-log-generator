"""
Authentication information for GCP audit logs.

This model represents who made the API request, including:
- User identity (email, service account)
- Authentication method
- Delegated credentials
"""

from dataclasses import dataclass, field
from typing import Optional, Dict, Any
from datetime import datetime


@dataclass
class AuthenticationInfo:
    """
    Authentication information for audit log entries.

    Represents the authenticated identity that made the API request.
    Based on: google.cloud.audit.AuthenticationInfo
    """

    principal_email: str
    """Email address of the authenticated user or service account"""

    authority_selector: Optional[str] = None
    """Authority selector for the authentication provider"""

    service_account_key_name: Optional[str] = None
    """Full resource name of the service account key if applicable"""

    service_account_delegation_info: Optional[list] = field(default_factory=list)
    """Chain of service account delegation"""

    principal_subject: Optional[str] = None
    """Subject identifier (e.g., 'user:email@example.com')"""

    third_party_principal: Optional[Dict[str, Any]] = None
    """Third-party identity provider information"""

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for JSON serialization"""
        result = {
            "principalEmail": self.principal_email,
        }

        if self.authority_selector:
            result["authoritySelector"] = self.authority_selector

        if self.service_account_key_name:
            result["serviceAccountKeyName"] = self.service_account_key_name

        if self.service_account_delegation_info:
            result["serviceAccountDelegationInfo"] = self.service_account_delegation_info

        if self.principal_subject:
            result["principalSubject"] = self.principal_subject

        if self.third_party_principal:
            result["thirdPartyPrincipal"] = self.third_party_principal

        return result

    @classmethod
    def create_user_auth(cls, email: str) -> "AuthenticationInfo":
        """Factory method for user authentication"""
        return cls(
            principal_email=email,
            principal_subject=f"user:{email}"
        )

    @classmethod
    def create_service_account_auth(
            cls,
            email: str,
            project_id: str,
            key_id: Optional[str] = None
    ) -> "AuthenticationInfo":
        """Factory method for service account authentication"""
        key_name = None
        if key_id:
            key_name = f"projects/{project_id}/serviceAccounts/{email}/keys/{key_id}"

        return cls(
            principal_email=email,
            service_account_key_name=key_name,
            principal_subject=f"serviceAccount:{email}"
        )
