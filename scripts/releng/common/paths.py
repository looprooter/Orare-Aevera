"""Canonical release path authority (REL-2A).

Aligns artifact roots with buildlib.dist_layout.
Adds release-plane paths per REL-1D.

Does not create directories, move files, or invent alternate roots.
"""

from __future__ import annotations

from pathlib import Path

from buildlib.constants import ROOT
from buildlib.dist_layout import (
    ARTIFACTS,
    DIST,
    PACKAGES,
    RUNTIME_BUNDLE,
)

RELEASE = DIST / "release"
SNAPSHOTS = RELEASE / "snapshots"
PLATFORM_EVIDENCE = RELEASE / "platforms"
CHECKSUMS = RELEASE / "checksums"
MANIFESTS = RELEASE / "manifests"
CERTIFICATES = RELEASE / "certificates"
SIGNATURES = RELEASE / "signatures"
AUDIT = RELEASE / "audit"
CANDIDATES = RELEASE / "candidates"

KNOWN_PLATFORMS = frozenset({"windows", "linux", "macos", "android", "ios"})


def repo_root() -> Path:
    return ROOT


def packages_dir(platform: str) -> Path:
    """Return dist/packages/<platform>/ (path object only; does not create)."""
    _require_platform(platform)
    return PACKAGES / platform


def platform_manifest_path(platform: str) -> Path:
    """Return dist/release/platforms/<platform>/package_manifest.json."""
    _require_platform(platform)
    return PLATFORM_EVIDENCE / platform / "package_manifest.json"


def release_candidate_dir(release_id: str) -> Path:
    """Return dist/release/candidates/<release_id>/."""
    rid = _require_snapshot_id(release_id)  # same path-safety rules
    return CANDIDATES / rid


def release_candidate_manifest_path(release_id: str) -> Path:
    return release_candidate_dir(release_id) / "release_candidate.json"


def release_evidence_path(release_id: str) -> Path:
    return release_candidate_dir(release_id) / "evidence" / "evidence_manifest.json"


def snapshot_dir(snapshot_id: str) -> Path:
    """Return dist/release/snapshots/<snapshot_id>/."""
    sid = _require_snapshot_id(snapshot_id)
    return SNAPSHOTS / sid


def snapshot_manifest_path(snapshot_id: str) -> Path:
    """Return dist/release/snapshots/<snapshot_id>/snapshot_manifest.json."""
    return snapshot_dir(snapshot_id) / "snapshot_manifest.json"


def resolve_repo_path(relative_or_absolute: str | Path) -> Path:
    """Resolve a path relative to repo root, or return absolute paths unchanged."""
    path = Path(relative_or_absolute)
    if path.is_absolute():
        return path
    return (ROOT / path).resolve()


def to_repo_relative(path: Path) -> str:
    """Return a posix path relative to repo root when possible."""
    resolved = path.resolve()
    try:
        return resolved.relative_to(ROOT.resolve()).as_posix()
    except ValueError:
        return resolved.as_posix()


def _require_platform(platform: str) -> str:
    name = str(platform).strip().lower()
    if name not in KNOWN_PLATFORMS:
        raise ValueError(
            f"Unknown platform {platform!r}. Expected one of: {sorted(KNOWN_PLATFORMS)}"
        )
    return name


def _require_snapshot_id(snapshot_id: str) -> str:
    sid = str(snapshot_id).strip()
    if not sid or sid in {".", ".."} or "/" in sid or "\\" in sid:
        raise ValueError(f"Invalid snapshot_id: {snapshot_id!r}")
    return sid
