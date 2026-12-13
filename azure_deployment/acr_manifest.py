"""ACR manifest resolution — tag-specific linux/amd64 digest continuity."""

from __future__ import annotations

import json
import re
from dataclasses import dataclass
from typing import Any


DIGEST_RE = re.compile(r"^sha256:[a-f0-9]{64}$")


@dataclass(frozen=True)
class AcrManifestResolution:
    repository: str
    tag: str
    matches: int
    linux_amd64_manifest_digest: str | None
    image_configuration_digest: str | None
    oci_index_digest: str | None
    ambiguous: bool
    failure_reason: str | None = None

    def deployment_digest_ref(self, login_server: str) -> str | None:
        if not self.linux_amd64_manifest_digest:
            return None
        return f"{login_server}/{self.repository}@{self.linux_amd64_manifest_digest}"


def build_acr_manifest_show_by_digest_argv(
    *,
    registry_name: str,
    repository: str,
    manifest_digest: str,
) -> list[str]:
    image_ref = f"{repository}@{manifest_digest}"
    return [
        "az",
        "acr",
        "manifest",
        "show",
        "--name",
        registry_name,
        "--image",
        image_ref,
        "-o",
        "json",
    ]


def build_acr_manifest_resolve_argv(
    *,
    registry_name: str,
    repository: str,
    tag: str,
) -> list[str]:
    image_ref = f"{repository}:{tag}"
    return [
        "az",
        "acr",
        "manifest",
        "show",
        "--name",
        registry_name,
        "--image",
        image_ref,
        "-o",
        "json",
    ]


def build_acr_manifest_list_argv(
    *,
    registry_name: str,
    repository: str,
    tag: str,
) -> list[str]:
    return [
        "az",
        "acr",
        "repository",
        "show-manifests",
        "--name",
        registry_name,
        "--repository",
        repository,
        "--query",
        f"[?contains(tags, '{tag}')]".replace("'", '"'),
        "-o",
        "json",
    ]


def _normalise_digest(value: str | None) -> str | None:
    if not value:
        return None
    text = value.strip()
    if not text.startswith("sha256:"):
        text = f"sha256:{text}"
    return text if DIGEST_RE.match(text) else None


def evaluate_manifest_show_payload(
    payload: dict[str, Any],
    *,
    repository: str,
    tag: str,
    expected_linux_amd64_manifest_digest: str | None = None,
    expected_configuration_digest: str | None = None,
) -> AcrManifestResolution:
    """Parse `az acr manifest show` JSON for linux/amd64 deployment binding."""
    config_digest = _normalise_digest(payload.get("config", {}).get("digest"))
    manifest_digest = _normalise_digest(payload.get("digest"))
    media_type = str(payload.get("mediaType") or "")
    amd64_digest: str | None = None
    index_digest: str | None = None
    matches = 0
    ambiguous = False

    manifests = payload.get("manifests")
    if isinstance(manifests, list) and manifests:
        index_digest = manifest_digest
        amd64_candidates: list[str] = []
        for item in manifests:
            platform = item.get("platform") or {}
            if platform.get("os") == "linux" and platform.get("architecture") == "amd64":
                dig = _normalise_digest(item.get("digest"))
                if dig:
                    amd64_candidates.append(dig)
        matches = len(amd64_candidates)
        if matches == 1:
            amd64_digest = amd64_candidates[0]
        elif matches > 1:
            ambiguous = True
    elif "linux/amd64" in media_type or media_type.endswith("docker.manifest.v2+json"):
        amd64_digest = manifest_digest
        matches = 1
    elif manifest_digest and config_digest:
        amd64_digest = manifest_digest
        matches = 1

    failure: str | None = None
    if matches == 0:
        failure = "MANIFEST_TAG_NOT_RESOLVED"
    if ambiguous:
        failure = "MANIFEST_AMBIGUOUS_FOR_AMD64"
    expected_amd64 = _normalise_digest(expected_linux_amd64_manifest_digest)
    expected_config = _normalise_digest(expected_configuration_digest)
    if expected_amd64 and amd64_digest and expected_amd64 != amd64_digest:
        failure = "MANIFEST_AMD64_DIGEST_MISMATCH"
    if expected_config and config_digest and expected_config != config_digest:
        failure = "MANIFEST_CONFIG_DIGEST_MISMATCH"
    if index_digest and amd64_digest and config_digest is None and expected_config:
        failure = failure or "MANIFEST_CONFIG_DIGEST_ABSENT_ON_INDEX"

    return AcrManifestResolution(
        repository=repository,
        tag=tag,
        matches=matches,
        linux_amd64_manifest_digest=amd64_digest,
        image_configuration_digest=config_digest,
        oci_index_digest=index_digest,
        ambiguous=ambiguous,
        failure_reason=failure,
    )


def evaluate_show_manifests_payload(
    rows: list[dict[str, Any]],
    *,
    repository: str,
    tag: str,
    expected_linux_amd64_manifest_digest: str | None = None,
) -> AcrManifestResolution:
    if not rows:
        return AcrManifestResolution(
            repository=repository,
            tag=tag,
            matches=0,
            linux_amd64_manifest_digest=None,
            image_configuration_digest=None,
            oci_index_digest=None,
            ambiguous=False,
            failure_reason="MANIFEST_TAG_NOT_RESOLVED",
        )
    digests = [_normalise_digest(row.get("digest")) for row in rows]
    digests = [d for d in digests if d]
    ambiguous = len(digests) > 1
    amd64_digest = digests[0] if len(digests) == 1 else None
    failure = None
    if not digests:
        failure = "MANIFEST_TAG_NOT_RESOLVED"
    if ambiguous:
        failure = "MANIFEST_AMBIGUOUS_FOR_AMD64"
    expected = _normalise_digest(expected_linux_amd64_manifest_digest)
    if expected and amd64_digest and expected != amd64_digest:
        failure = "MANIFEST_AMD64_DIGEST_MISMATCH"
    return AcrManifestResolution(
        repository=repository,
        tag=tag,
        matches=len(digests),
        linux_amd64_manifest_digest=amd64_digest,
        image_configuration_digest=None,
        oci_index_digest=None,
        ambiguous=ambiguous,
        failure_reason=failure,
    )


def resolution_from_stdout(
    stdout: str,
    *,
    repository: str,
    tag: str,
    expected_linux_amd64_manifest_digest: str | None = None,
    expected_configuration_digest: str | None = None,
) -> AcrManifestResolution:
    try:
        payload = json.loads(stdout)
    except json.JSONDecodeError:
        return AcrManifestResolution(
            repository=repository,
            tag=tag,
            matches=0,
            linux_amd64_manifest_digest=None,
            image_configuration_digest=None,
            oci_index_digest=None,
            ambiguous=False,
            failure_reason="MANIFEST_JSON_INVALID",
        )
    if isinstance(payload, list):
        return evaluate_show_manifests_payload(
            payload,
            repository=repository,
            tag=tag,
            expected_linux_amd64_manifest_digest=expected_linux_amd64_manifest_digest,
        )
    if isinstance(payload, dict):
        return evaluate_manifest_show_payload(
            payload,
            repository=repository,
            tag=tag,
            expected_linux_amd64_manifest_digest=expected_linux_amd64_manifest_digest,
            expected_configuration_digest=expected_configuration_digest,
        )
    return AcrManifestResolution(
        repository=repository,
        tag=tag,
        matches=0,
        linux_amd64_manifest_digest=None,
        image_configuration_digest=None,
        oci_index_digest=None,
        ambiguous=False,
        failure_reason="MANIFEST_PAYLOAD_UNEXPECTED",
    )


def merge_platform_manifest_config(
    resolution: AcrManifestResolution,
    platform_payload: dict[str, Any],
) -> AcrManifestResolution:
    """Attach linux/amd64 image configuration digest from a platform manifest `show` call."""
    config_digest = _normalise_digest(platform_payload.get("config", {}).get("digest"))
    manifest_digest = _normalise_digest(platform_payload.get("digest"))
    failure = resolution.failure_reason
    if failure == "MANIFEST_CONFIG_DIGEST_ABSENT_ON_INDEX" and config_digest:
        failure = None
    if resolution.linux_amd64_manifest_digest and manifest_digest:
        if manifest_digest != resolution.linux_amd64_manifest_digest:
            failure = "MANIFEST_AMD64_DIGEST_MISMATCH"
    if config_digest is None:
        failure = failure or "MANIFEST_CONFIG_DIGEST_ABSENT"
    return AcrManifestResolution(
        repository=resolution.repository,
        tag=resolution.tag,
        matches=resolution.matches,
        linux_amd64_manifest_digest=resolution.linux_amd64_manifest_digest or manifest_digest,
        image_configuration_digest=config_digest or resolution.image_configuration_digest,
        oci_index_digest=resolution.oci_index_digest,
        ambiguous=resolution.ambiguous,
        failure_reason=failure,
    )


def evaluate_acr_publication_acceptance(
    resolution: AcrManifestResolution,
    *,
    expected_linux_amd64_manifest_digest: str | None,
    expected_configuration_digest: str | None,
) -> str | None:
    """Fail closed when registry publication identity cannot be proven (tag name alone is insufficient)."""
    expected_amd64 = _normalise_digest(expected_linux_amd64_manifest_digest)
    expected_config = _normalise_digest(expected_configuration_digest)
    if not expected_amd64:
        return "ACCEPTED_AMD64_MANIFEST_DIGEST_NOT_CONFIGURED"
    if not expected_config:
        return "ACCEPTED_IMAGE_CONFIG_DIGEST_NOT_CONFIGURED"
    if resolution.failure_reason:
        return resolution.failure_reason
    if not resolution.linux_amd64_manifest_digest:
        return "MANIFEST_TAG_NOT_RESOLVED"
    if resolution.ambiguous:
        return "MANIFEST_AMBIGUOUS_FOR_AMD64"
    if resolution.linux_amd64_manifest_digest != expected_amd64:
        return "MANIFEST_AMD64_DIGEST_MISMATCH"
    if not resolution.image_configuration_digest:
        return "MANIFEST_CONFIG_DIGEST_ABSENT"
    if resolution.image_configuration_digest != expected_config:
        return "MANIFEST_CONFIG_DIGEST_MISMATCH"
    return None