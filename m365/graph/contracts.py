"""Typed Graph request/response contracts (v1.0 paths)."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Literal

HttpMethod = Literal["GET", "POST", "PATCH", "DELETE"]


@dataclass(frozen=True)
class GraphEndpoint:
    """Microsoft Graph v1.0 path (verify against Microsoft Learn at implementation time)."""

    path: str
    permission_notes: str
    delegated_scopes: tuple[str, ...]
    application_permissions: tuple[str, ...]
    beta: bool = False

    @property
    def versioned_path(self) -> str:
        prefix = "/beta" if self.beta else "/v1.0"
        return f"{prefix}{self.path}"


# Representative v1.0 endpoints used in this milestone (read-heavy).
ENDPOINTS = {
    "organization": GraphEndpoint(
        "/organization",
        "Organisation profile",
        ("Organization.Read.All",),
        ("Organization.Read.All",),
    ),
    "users": GraphEndpoint(
        "/users",
        "User directory read",
        ("User.Read.All",),
        ("User.Read.All",),
    ),
    "user": GraphEndpoint(
        "/users/{id}",
        "Single user",
        ("User.Read.All",),
        ("User.Read.All",),
    ),
    "groups": GraphEndpoint(
        "/groups",
        "Groups",
        ("Group.Read.All",),
        ("Group.Read.All",),
    ),
    "group_members": GraphEndpoint(
        "/groups/{id}/members",
        "Group membership",
        ("GroupMember.Read.All",),
        ("GroupMember.Read.All",),
    ),
    "subscribed_skus": GraphEndpoint(
        "/subscribedSkus",
        "Tenant SKUs",
        ("Organization.Read.All",),
        ("Organization.Read.All",),
    ),
    "directory_roles": GraphEndpoint(
        "/directoryRoles",
        "Directory roles",
        ("RoleManagement.Read.Directory",),
        ("RoleManagement.Read.Directory",),
    ),
    "license_details": GraphEndpoint(
        "/users/{id}/licenseDetails",
        "User licence detail",
        ("User.Read.All",),
        ("User.Read.All",),
    ),
}


@dataclass
class GraphRequest:
    endpoint_key: str
    method: HttpMethod = "GET"
    path_params: dict[str, str] = field(default_factory=dict)
    query: dict[str, str] = field(default_factory=dict)
    body: dict[str, Any] | None = None
    correlation_id: str | None = None


@dataclass
class GraphResponse:
    status_code: int
    data: dict[str, Any] | list[Any]
    correlation_id: str
    next_link: str | None = None
    synthetic: bool = True