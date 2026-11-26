"""Identity catalogue — reads M4 canonical data plus M6 overlay fixtures (no mutation)."""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Literal

from entra.paths import CANONICAL_DATASET, DATA_DIR

IdentityKind = Literal["human", "guest", "administrator", "workload", "service_principal"]
PermissionMode = Literal["delegated", "application", "managed_identity"]


@dataclass(frozen=True)
class IdentityRecord:
    identity_id: str
    kind: IdentityKind
    user_principal_name: str | None = None
    employee_id: str | None = None
    account_enabled: bool = True
    mfa_registered: bool = False
    directory_roles: tuple[str, ...] = field(default_factory=tuple)
    permission_mode: PermissionMode | None = None
    granted_scopes: tuple[str, ...] = field(default_factory=tuple)
    synthetic: bool = True


@dataclass
class IdentityCatalogue:
    humans: dict[str, IdentityRecord]
    guests: dict[str, IdentityRecord]
    administrators: dict[str, IdentityRecord]
    workloads: dict[str, IdentityRecord]
    service_principals: dict[str, IdentityRecord]
    group_ids: set[str]
    delegated_vs_application_notes: dict[str, str]

    def get(self, identity_id: str) -> IdentityRecord | None:
        for pool in (
            self.humans,
            self.guests,
            self.administrators,
            self.workloads,
            self.service_principals,
        ):
            if identity_id in pool:
                return pool[identity_id]
        return None


def load_identity_catalogue(
    dataset_path: Path | None = None,
    fixtures_path: Path | None = None,
) -> IdentityCatalogue:
    dataset_path = dataset_path or CANONICAL_DATASET
    fixtures_path = fixtures_path or DATA_DIR / "identity_fixtures.json"
    dataset = json.loads(dataset_path.read_text(encoding="utf-8"))
    fixtures = json.loads(fixtures_path.read_text(encoding="utf-8"))

    humans: dict[str, IdentityRecord] = {}
    for user in dataset["identity"]["entra_users"]:
        oid = user["entra_object_id_synthetic"]
        humans[oid] = IdentityRecord(
            identity_id=oid,
            kind="human",
            user_principal_name=user.get("user_principal_name"),
            employee_id=user.get("employee_id"),
            account_enabled=bool(user.get("account_enabled", True)),
            mfa_registered=bool(user.get("mfa_registered", False)),
            synthetic=True,
        )

    guests: dict[str, IdentityRecord] = {}
    for guest in fixtures.get("guest_identities", []):
        gid = guest["identity_id"]
        guests[gid] = IdentityRecord(
            identity_id=gid,
            kind="guest",
            user_principal_name=guest.get("user_principal_name"),
            account_enabled=bool(guest.get("account_enabled", True)),
            mfa_registered=bool(guest.get("mfa_registered", False)),
            synthetic=True,
        )

    administrators: dict[str, IdentityRecord] = {}
    for admin in fixtures.get("administrator_identities", []):
        aid = admin["identity_id"]
        administrators[aid] = IdentityRecord(
            identity_id=aid,
            kind="administrator",
            employee_id=admin.get("employee_id"),
            account_enabled=bool(admin.get("account_enabled", True)),
            mfa_registered=bool(admin.get("mfa_registered", False)),
            directory_roles=tuple(admin.get("directory_roles", [])),
            synthetic=True,
        )

    workloads: dict[str, IdentityRecord] = {}
    service_principals: dict[str, IdentityRecord] = {}
    for wl in fixtures.get("workload_identities", []):
        wid = wl["identity_id"]
        mode: PermissionMode = wl.get("permission_mode", "application")
        record = IdentityRecord(
            identity_id=wid,
            kind="workload" if mode == "managed_identity" else "service_principal",
            permission_mode=mode,
            granted_scopes=tuple(wl.get("granted_scopes", [])),
            synthetic=True,
        )
        if mode == "managed_identity":
            workloads[wid] = record
        else:
            service_principals[wid] = record

    for em in fixtures.get("emergency_access", []):
        eid = em["identity_id"]
        administrators[eid] = IdentityRecord(
            identity_id=eid,
            kind="administrator",
            account_enabled=bool(em.get("account_enabled", True)),
            mfa_registered=bool(em.get("mfa_registered", False)),
            synthetic=True,
        )

    group_ids = {g["group_id"] for g in dataset["identity"]["entra_groups"]}
    notes = {
        "delegated": "User-present access; scopes apply to the signed-in principal only.",
        "application": "Daemon or automation using app-only permissions; no user context unless OBO is modelled separately.",
        "managed_identity": "Azure-hosted workload identity reference pattern; not a user principal.",
    }
    return IdentityCatalogue(
        humans=humans,
        guests=guests,
        administrators=administrators,
        workloads=workloads,
        service_principals=service_principals,
        group_ids=group_ids,
        delegated_vs_application_notes=notes,
    )


def device_compliance_for_employee(dataset: dict[str, Any], employee_id: str, device_id: str | None) -> str:
    devices = dataset.get("digital_workplace", {}).get("devices", [])
    if device_id:
        for d in devices:
            if d.get("device_id") == device_id:
                return d.get("compliance_state", "unknown")
    for d in devices:
        if d.get("employee_id") == employee_id:
            return d.get("compliance_state", "unknown")
    return "unknown"