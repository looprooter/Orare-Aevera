"""Packaging Gate validation helpers (REL-2A). Fail closed."""

from __future__ import annotations

import json
from pathlib import Path

from releng.common.hashing import sha256_file
from releng.common.manifests import PACKAGE_MANIFEST_SCHEMA
from releng.common.paths import resolve_repo_path
from releng.common.release_scope import ReleaseScope, parse_release_scope
from releng.common.snapshot import SnapshotError, SnapshotView, load_snapshot


class PackagingGateError(Exception):
    """Packaging Gate failure — abort release output."""


def preflight(
    snapshot_id: str,
    *,
    require_certified: bool = True,
    manifest_path: Path | None = None,
    release_scope: str | ReleaseScope | None = None,
) -> SnapshotView:
    """Load and validate snapshot before packaging. Fail closed."""
    try:
        return load_snapshot(
            snapshot_id,
            require_certified=require_certified,
            manifest_path=manifest_path,
            release_scope=parse_release_scope(release_scope),
        )
    except SnapshotError as exc:
        raise PackagingGateError(str(exc)) from exc


def postflight(
    snapshot: SnapshotView,
    package_path: Path | str,
    manifest_path: Path | str,
    *,
    expected_package_sha256: str | None = None,
) -> None:
    """Validate package + platform manifest after packaging. Fail closed."""
    pkg = Path(package_path)
    if not pkg.is_file():
        raise PackagingGateError(f"Package missing after packaging: {pkg}")

    man = Path(manifest_path)
    if not man.is_file():
        raise PackagingGateError(f"Package manifest missing: {man}")

    try:
        raw = json.loads(man.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise PackagingGateError(f"Package manifest JSON invalid at {man}: {exc}") from exc

    if not isinstance(raw, dict):
        raise PackagingGateError(f"Package manifest root must be an object: {man}")

    if raw.get("schema") != PACKAGE_MANIFEST_SCHEMA:
        raise PackagingGateError(
            f"Invalid package manifest schema {raw.get('schema')!r}; "
            f"expected {PACKAGE_MANIFEST_SCHEMA!r}"
        )

    derived = str(raw.get("derived_from_snapshot_id") or "").strip()
    if derived != snapshot.snapshot_id:
        raise PackagingGateError(
            f"Snapshot ID mismatch: manifest {derived!r} vs snapshot "
            f"{snapshot.snapshot_id!r}"
        )

    declared_hash = str(raw.get("package_sha256") or "").strip().lower()
    if not declared_hash:
        raise PackagingGateError(f"package_sha256 missing in {man}")

    actual = sha256_file(pkg)
    if actual != declared_hash:
        raise PackagingGateError(
            f"Package hash mismatch for {pkg}\n"
            f"manifest: {declared_hash}\n"
            f"actual:   {actual}"
        )

    if expected_package_sha256 is not None:
        expected = expected_package_sha256.strip().lower()
        if actual != expected:
            raise PackagingGateError(
                f"Package hash mismatch vs lifecycle digest for {pkg}\n"
                f"expected: {expected}\n"
                f"actual:   {actual}"
            )

    declared_path = str(raw.get("package_path") or "").strip()
    if declared_path:
        resolved_declared = resolve_repo_path(declared_path).resolve()
        resolved_pkg = pkg.resolve()
        if resolved_declared != resolved_pkg:
            raise PackagingGateError(
                f"Manifest package_path does not match package file:\n"
                f"manifest: {declared_path}\n"
                f"package:  {pkg}"
            )
