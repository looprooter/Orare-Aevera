"""Release Snapshot Reader (REL-2A).

Consumes dist/release/snapshots/<id>/snapshot_manifest.json.
Never creates, repairs, or regenerates snapshots or artifacts.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Mapping

from releng.common.hashing import sha256_file
from releng.common.paths import resolve_repo_path, snapshot_manifest_path

SNAPSHOT_SCHEMA = "orae.release_snapshot/v1"


class SnapshotError(Exception):
    """Fail-closed snapshot load / validation error."""


@dataclass(frozen=True)
class ArtifactRef:
    role: str
    path: str
    sha256: str | None = None
    manifest_path: str | None = None
    manifest_sha256: str | None = None
    optional: bool = False


@dataclass(frozen=True)
class WitnessRef:
    role: str
    path: str | None = None
    sha256: str | None = None
    extra: Mapping[str, Any] | None = None


@dataclass(frozen=True)
class RuntimeCertificationRef:
    path: str | None
    status: str


@dataclass(frozen=True)
class SnapshotView:
    """Immutable view of a Release Snapshot."""

    snapshot_id: str
    product_name: str
    product_version: str
    architecture_runtime: str
    architecture_calendar: str
    architecture_cosmology: str
    artifacts: Mapping[str, ArtifactRef]
    witnesses: Mapping[str, WitnessRef]
    runtime_certification: RuntimeCertificationRef
    source_commit: str | None
    created_at_utc: str | None
    manifest_path: Path
    raw: Mapping[str, Any]


def load_snapshot(
    snapshot_id: str,
    *,
    require_certified: bool = True,
    manifest_path: Path | None = None,
) -> SnapshotView:
    """Load and validate a Release Snapshot. Fail closed on any defect."""
    path = manifest_path if manifest_path is not None else snapshot_manifest_path(snapshot_id)
    if not path.is_file():
        raise SnapshotError(f"Release snapshot missing: {path}")

    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise SnapshotError(f"Snapshot JSON invalid at {path}: {exc}") from exc

    if not isinstance(raw, dict):
        raise SnapshotError(f"Snapshot root must be an object: {path}")

    schema = raw.get("schema")
    if schema != SNAPSHOT_SCHEMA:
        raise SnapshotError(
            f"Invalid snapshot schema {schema!r}; expected {SNAPSHOT_SCHEMA!r} ({path})"
        )

    sid = str(raw.get("snapshot_id") or "").strip()
    if not sid:
        raise SnapshotError(f"snapshot_id required in {path}")
    if manifest_path is None and sid != snapshot_id:
        raise SnapshotError(
            f"snapshot_id mismatch: path id {snapshot_id!r} vs manifest {sid!r}"
        )

    product = raw.get("product")
    if not isinstance(product, dict):
        raise SnapshotError(f"product object required in {path}")
    product_version = str(product.get("version") or "").strip()
    if not product_version:
        raise SnapshotError(f"product.version required in {path}")
    product_name = str(product.get("name") or "Orae Aevara").strip() or "Orae Aevara"

    architecture = raw.get("architecture")
    if not isinstance(architecture, dict):
        raise SnapshotError(f"architecture object required in {path}")
    arch_runtime = str(architecture.get("runtime") or "").strip()
    arch_calendar = str(architecture.get("calendar") or "").strip()
    arch_cosmology = str(architecture.get("cosmology") or "").strip()
    if not arch_runtime or not arch_calendar or not arch_cosmology:
        raise SnapshotError(
            f"architecture.runtime, architecture.calendar, and "
            f"architecture.cosmology are required in {path}"
        )

    core_artifacts = raw.get("core_artifacts")
    if not isinstance(core_artifacts, dict) or not core_artifacts:
        raise SnapshotError(f"core_artifacts object required in {path}")

    artifacts: dict[str, ArtifactRef] = {}
    for role, entry in core_artifacts.items():
        artifacts[str(role)] = _parse_artifact_ref(str(role), entry, path)

    witnesses_raw = raw.get("witnesses")
    if not isinstance(witnesses_raw, dict):
        raise SnapshotError(f"witnesses object required in {path}")
    witnesses: dict[str, WitnessRef] = {}
    for role, entry in witnesses_raw.items():
        witnesses[str(role)] = _parse_witness_ref(str(role), entry, path)

    runtime_cert = _parse_runtime_certification(raw.get("runtime_certification"), path)
    if require_certified and runtime_cert.status.upper() != "PASS":
        raise SnapshotError(
            "Runtime certification must be PASS for certified packaging track; "
            f"got {runtime_cert.status!r} ({path})"
        )

    _verify_artifacts(artifacts)
    _verify_witness_paths(witnesses)
    if runtime_cert.path:
        cert_path = resolve_repo_path(runtime_cert.path)
        if not cert_path.exists():
            raise SnapshotError(
                f"Runtime certification path missing: {runtime_cert.path}"
            )

    return SnapshotView(
        snapshot_id=sid,
        product_name=product_name,
        product_version=product_version,
        architecture_runtime=arch_runtime,
        architecture_calendar=arch_calendar,
        architecture_cosmology=arch_cosmology,
        artifacts=artifacts,
        witnesses=witnesses,
        runtime_certification=runtime_cert,
        source_commit=_optional_str(raw.get("source_commit")),
        created_at_utc=_optional_str(raw.get("created_at_utc")),
        manifest_path=path.resolve(),
        raw=raw,
    )


def _optional_str(value: Any) -> str | None:
    if value is None:
        return None
    text = str(value).strip()
    return text or None


def _parse_artifact_ref(role: str, entry: Any, snapshot_path: Path) -> ArtifactRef:
    if not isinstance(entry, dict):
        raise SnapshotError(
            f"core_artifacts.{role} must be an object in {snapshot_path}"
        )
    path = str(entry.get("path") or "").strip()
    if not path:
        raise SnapshotError(f"core_artifacts.{role}.path required in {snapshot_path}")
    sha = _optional_str(entry.get("sha256"))
    manifest_path = _optional_str(entry.get("manifest_path"))
    manifest_sha = _optional_str(entry.get("manifest_sha256"))
    optional = bool(entry.get("optional", False))
    if not optional and sha is None and manifest_sha is None:
        raise SnapshotError(
            f"core_artifacts.{role} requires sha256 or manifest_sha256 in {snapshot_path}"
        )
    return ArtifactRef(
        role=role,
        path=path,
        sha256=sha,
        manifest_path=manifest_path,
        manifest_sha256=manifest_sha,
        optional=optional,
    )


def _parse_witness_ref(role: str, entry: Any, snapshot_path: Path) -> WitnessRef:
    if not isinstance(entry, dict):
        raise SnapshotError(f"witnesses.{role} must be an object in {snapshot_path}")
    path = _optional_str(entry.get("path"))
    sha = _optional_str(entry.get("sha256"))
    reserved = {"path", "sha256"}
    extra = {k: v for k, v in entry.items() if k not in reserved}
    return WitnessRef(role=role, path=path, sha256=sha, extra=extra or None)


def _parse_runtime_certification(entry: Any, snapshot_path: Path) -> RuntimeCertificationRef:
    if not isinstance(entry, dict):
        raise SnapshotError(f"runtime_certification object required in {snapshot_path}")
    status = str(entry.get("status") or "").strip()
    if not status:
        raise SnapshotError(
            f"runtime_certification.status required in {snapshot_path}"
        )
    return RuntimeCertificationRef(
        path=_optional_str(entry.get("path")),
        status=status,
    )


def _verify_artifacts(artifacts: Mapping[str, ArtifactRef]) -> None:
    for ref in artifacts.values():
        target = resolve_repo_path(ref.path)
        if ref.optional and not target.exists():
            continue
        if not target.exists():
            raise SnapshotError(
                f"Release snapshot incomplete. Required artifact missing:\n{ref.path}"
            )
        if ref.sha256 is not None:
            if not target.is_file():
                raise SnapshotError(
                    f"Artifact path for hash verification is not a file: {ref.path}"
                )
            actual = sha256_file(target)
            if actual != ref.sha256.lower():
                raise SnapshotError(
                    f"Artifact Gate failed. Digest mismatch for {ref.path}\n"
                    f"expected: {ref.sha256}\n"
                    f"actual:   {actual}"
                )
        if ref.manifest_path is not None:
            mpath = resolve_repo_path(ref.manifest_path)
            if not mpath.is_file():
                if ref.optional:
                    continue
                raise SnapshotError(
                    f"Release snapshot incomplete. Required artifact missing:\n"
                    f"{ref.manifest_path}"
                )
            if ref.manifest_sha256 is not None:
                actual_m = sha256_file(mpath)
                if actual_m != ref.manifest_sha256.lower():
                    raise SnapshotError(
                        f"Artifact Gate failed. Digest mismatch for {ref.manifest_path}\n"
                        f"expected: {ref.manifest_sha256}\n"
                        f"actual:   {actual_m}"
                    )


def _verify_witness_paths(witnesses: Mapping[str, WitnessRef]) -> None:
    for ref in witnesses.values():
        if not ref.path:
            continue
        target = resolve_repo_path(ref.path)
        if not target.exists():
            raise SnapshotError(
                f"Required witness missing: {ref.path}"
            )
        if ref.sha256 is not None:
            if not target.is_file():
                raise SnapshotError(
                    f"Witness path for hash verification is not a file: {ref.path}"
                )
            actual = sha256_file(target)
            if actual != ref.sha256.lower():
                raise SnapshotError(
                    f"Witness digest mismatch for {ref.path}\n"
                    f"expected: {ref.sha256}\n"
                    f"actual:   {actual}"
                )
