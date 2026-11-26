"""Typed contracts for canonical enterprise entities (Milestone 4)."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Literal


@dataclass(frozen=True)
class Employee:
    employee_id: str
    display_name: str
    department_id: str
    site_id: str
    employment_status: Literal["active", "leavers"]
    synthetic: bool = True


@dataclass(frozen=True)
class EntraUser:
    entra_object_id_synthetic: str
    user_principal_name: str
    employee_id: str
    account_enabled: bool
    mfa_registered: bool
    synthetic: bool = True


@dataclass(frozen=True)
class ServiceCase:
    case_id: str
    title: str
    status: str
    queue_id: str
    requester_employee_id: str
    synthetic: bool = True


@dataclass(frozen=True)
class PurchaseOrder:
    po_id: str
    requisition_id: str
    supplier_id: str
    amount_gbp: float
    status: Literal["pending_approval", "approved", "received", "cancelled"]
    synthetic: bool = True


@dataclass(frozen=True)
class AgentDefinition:
    agent_id: str
    name: str
    owner_persona_id: str
    technical_owner_persona_id: str
    status: str
    synthetic: bool = True


@dataclass(frozen=True)
class GuestIdentity:
    identity_id: str
    user_principal_name: str
    partner_id: str | None
    account_enabled: bool
    synthetic: bool = True


@dataclass(frozen=True)
class WorkloadIdentity:
    identity_id: str
    display_name: str
    permission_mode: Literal["application", "managed_identity"]
    granted_scopes: tuple[str, ...]
    synthetic: bool = True


@dataclass(frozen=True)
class LifecycleStage:
    """Joiner, mover, leaver marker for simulated workflows."""

    employee_id: str
    stage: Literal["joiner", "mover", "leaver"]
    synthetic: bool = True