"""Release Snapshot Reader (REL-2A + Phase B/C platform_artifacts).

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
from releng.common.release_scope import (
    ReleaseScope,
    artifact_role_in_scope,
    parse_release_scope,
)

SNAPSHOT_SCHEMA = "orae.release_snapshot/v1"

ROLE_WINDOWS_DESKTOP_SHELL = "windows.desktop_shell"
ROLE_LINUX_DESKTOP_SHELL = "linux.desktop_shell"
ROLE_MACOS_APPLICATION_BUNDLE = "macos.application_bundle"
ROLE_ANDROID_APPLICATION_PACKAGE = "android.application_package"
ROLE_IOS_APPLICATION_PACKAGE = "ios.application_package"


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
    platform: str | None = None
    architecture: str | None = None
    kind: str | None = None
    nested_artifacts: Mapping[str, Mapping[str, Any]] | None = None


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
    platform_artifacts: Mapping[str, Mapping[str, ArtifactRef]]
    witnesses: Mapping[str, WitnessRef]
    runtime_certification: RuntimeCertificationRef
    source_commit: str | None
    created_at_utc: str | None
    manifest_path: Path
    raw: Mapping[str, Any]
    release_scope: ReleaseScope | None = None


def load_snapshot(
    snapshot_id: str,
    *,
    require_certified: bool = True,
    manifest_path: Path | None = None,
    release_scope: str | ReleaseScope | None = None,
) -> SnapshotView:
    """Load and validate a Release Snapshot. Fail closed on any defect.

    ``release_scope`` narrows *platform* Artifact Gate participation.
    Science roles (Runtime Bundle / Calendar / COSMOLOGY / UAEC) always verify.
    Default / ``all-platforms`` verifies every platform artifact (conservative).
    """
    scope = parse_release_scope(release_scope)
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
    platform_artifacts: dict[str, dict[str, ArtifactRef]] = {}

    for role, entry in core_artifacts.items():
        role_key = str(role)
        if role_key == "platform_artifacts":
            platform_artifacts = _parse_platform_artifacts(entry, path)
            for plat, kinds in platform_artifacts.items():
                for kind, pref in kinds.items():
                    artifacts[pref.role] = pref
            continue
        artifacts[role_key] = _parse_artifact_ref(role_key, entry, path)

    _reconcile_legacy_desktop_shell(artifacts, platform_artifacts, path)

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

    _verify_artifacts(artifacts, release_scope=scope)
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
        platform_artifacts=platform_artifacts,
        witnesses=witnesses,
        runtime_certification=runtime_cert,
        source_commit=_optional_str(raw.get("source_commit")),
        created_at_utc=_optional_str(raw.get("created_at_utc")),
        manifest_path=path.resolve(),
        raw=raw,
        release_scope=scope,
    )


def get_platform_artifact(
    snapshot: SnapshotView,
    platform: str,
    kind: str,
) -> ArtifactRef | None:
    """Resolve platform_artifacts.<platform>.<kind> (no cross-platform fallback)."""
    kinds = snapshot.platform_artifacts.get(platform)
    if kinds is None:
        return None
    return kinds.get(kind)


def resolve_windows_desktop_shell(snapshot: SnapshotView) -> ArtifactRef | None:
    """Prefer nested windows.desktop_shell; legacy flat desktop_shell is Windows-only."""
    nested = get_platform_artifact(snapshot, "windows", "desktop_shell")
    if nested is not None:
        return nested
    flat = snapshot.artifacts.get("desktop_shell")
    if flat is not None:
        return flat
    return snapshot.artifacts.get(ROLE_WINDOWS_DESKTOP_SHELL)


def resolve_linux_desktop_shell_ref(snapshot: SnapshotView) -> ArtifactRef | None:
    """Linux only — never falls back to Windows."""
    nested = get_platform_artifact(snapshot, "linux", "desktop_shell")
    if nested is not None:
        return nested
    return snapshot.artifacts.get(ROLE_LINUX_DESKTOP_SHELL)


def resolve_macos_application_bundle(snapshot: SnapshotView) -> ArtifactRef | None:
    nested = get_platform_artifact(snapshot, "macos", "application_bundle")
    if nested is not None:
        return nested
    return snapshot.artifacts.get(ROLE_MACOS_APPLICATION_BUNDLE)


def resolve_android_application_package(snapshot: SnapshotView) -> ArtifactRef | None:
    """Android only — never falls back to desktop or iOS roles."""
    nested = get_platform_artifact(snapshot, "android", "application_package")
    if nested is not None:
        return nested
    return snapshot.artifacts.get(ROLE_ANDROID_APPLICATION_PACKAGE)


def resolve_ios_application_package(snapshot: SnapshotView) -> ArtifactRef | None:
    """iOS only — never falls back to desktop or Android roles."""
    nested = get_platform_artifact(snapshot, "ios", "application_package")
    if nested is not None:
        return nested
    return snapshot.artifacts.get(ROLE_IOS_APPLICATION_PACKAGE)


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
        platform=_optional_str(entry.get("platform")),
        architecture=_optional_str(entry.get("architecture")),
        kind=_optional_str(entry.get("kind")),
        nested_artifacts=_parse_nested_artifacts(entry.get("artifacts")),
    )


def _parse_nested_artifacts(
    entry: Any,
) -> Mapping[str, Mapping[str, Any]] | None:
    if entry is None:
        return None
    if not isinstance(entry, dict):
        raise SnapshotError("artifacts nested object must be a mapping")
    out: dict[str, Mapping[str, Any]] = {}
    for key, value in entry.items():
        if not isinstance(value, dict):
            raise SnapshotError(f"artifacts.{key} must be an object")
        out[str(key)] = dict(value)
    return out or None


def _parse_platform_artifacts(
    entry: Any, snapshot_path: Path
) -> dict[str, dict[str, ArtifactRef]]:
    if not isinstance(entry, dict):
        raise SnapshotError(
            f"core_artifacts.platform_artifacts must be an object in {snapshot_path}"
        )
    nested: dict[str, dict[str, ArtifactRef]] = {}
    for platform, kinds in entry.items():
        platform_key = str(platform)
        if not isinstance(kinds, dict):
            raise SnapshotError(
                f"core_artifacts.platform_artifacts.{platform_key} must be an object "
                f"in {snapshot_path}"
            )
        nested[platform_key] = {}
        for kind, kind_entry in kinds.items():
            kind_key = str(kind)
            role = f"{platform_key}.{kind_key}"
            ref = _parse_artifact_ref(role, kind_entry, snapshot_path)
            # Ensure platform/kind metadata even if omitted in older writers
            if ref.platform is None or ref.kind is None:
                ref = ArtifactRef(
                    role=ref.role,
                    path=ref.path,
                    sha256=ref.sha256,
                    manifest_path=ref.manifest_path,
                    manifest_sha256=ref.manifest_sha256,
                    optional=ref.optional,
                    platform=ref.platform or platform_key,
                    architecture=ref.architecture,
                    kind=ref.kind or kind_key,
                    nested_artifacts=ref.nested_artifacts,
                )
            nested[platform_key][kind_key] = ref
    return nested


def _reconcile_legacy_desktop_shell(
    artifacts: dict[str, ArtifactRef],
    platform_artifacts: dict[str, dict[str, ArtifactRef]],
    snapshot_path: Path,
) -> None:
    """
    Compatibility:
      flat desktop_shell ↔ windows.desktop_shell

    Conflict (hashes disagree) → fail closed.
    """
    flat = artifacts.get("desktop_shell")
    windows_map = platform_artifacts.setdefault("windows", {})
    nested = windows_map.get("desktop_shell") or artifacts.get(ROLE_WINDOWS_DESKTOP_SHELL)

    if flat is not None and nested is not None:
        flat_digest = (flat.sha256 or flat.manifest_sha256 or "").lower()
        nested_digest = (nested.sha256 or nested.manifest_sha256 or "").lower()
        if flat_digest and nested_digest and flat_digest != nested_digest:
            raise SnapshotError(
                "Snapshot conflict: core_artifacts.desktop_shell and "
                "platform_artifacts.windows.desktop_shell disagree.\n"
                f"desktop_shell: {flat_digest}\n"
                f"windows.desktop_shell: {nested_digest}\n"
                f"({snapshot_path})"
            )
        # Prefer nested path metadata; keep flat for legacy consumers
        artifacts[ROLE_WINDOWS_DESKTOP_SHELL] = nested
        windows_map["desktop_shell"] = nested
        return

    if nested is not None:
        artifacts[ROLE_WINDOWS_DESKTOP_SHELL] = nested
        windows_map["desktop_shell"] = nested
        # Compatibility mirror for Windows packaging still reading desktop_shell
        if "desktop_shell" not in artifacts:
            artifacts["desktop_shell"] = ArtifactRef(
                role="desktop_shell",
                path=nested.path,
                sha256=nested.sha256,
                manifest_path=nested.manifest_path,
                manifest_sha256=nested.manifest_sha256,
                optional=True,
                platform="windows",
                architecture=nested.architecture,
                kind="desktop_shell",
            )
        return

    if flat is not None:
        # Legacy snapshot: treat flat desktop_shell as Windows only
        win_ref = ArtifactRef(
            role=ROLE_WINDOWS_DESKTOP_SHELL,
            path=flat.path,
            sha256=flat.sha256,
            manifest_path=flat.manifest_path,
            manifest_sha256=flat.manifest_sha256,
            optional=True,
            platform="windows",
            architecture=flat.architecture,
            kind="desktop_shell",
        )
        artifacts[ROLE_WINDOWS_DESKTOP_SHELL] = win_ref
        windows_map["desktop_shell"] = win_ref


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


def _verify_artifacts(
    artifacts: Mapping[str, ArtifactRef],
    *,
    release_scope: ReleaseScope,
) -> None:
    for ref in artifacts.values():
        if not artifact_role_in_scope(
            ref.role,
            release_scope,
            explicit_platform=ref.platform,
        ):
            # Out-of-scope platform artifacts must not block this release.
            continue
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
