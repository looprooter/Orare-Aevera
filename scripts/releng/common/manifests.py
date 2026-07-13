"""Platform package manifest writer (REL-2A).

Emits dist/release/platforms/<platform>/package_manifest.json.
Does not rewrite science witnesses or invent artifact identities.
"""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Mapping

from releng.common.paths import platform_manifest_path, to_repo_relative
from releng.common.snapshot import SnapshotView

PACKAGE_MANIFEST_SCHEMA = "orae.platform_package_manifest/v1"


def write_platform_package_manifest(
    platform: str,
    package_path: Path | str,
    package_sha256: str,
    snapshot: SnapshotView,
    builder_identity: Mapping[str, Any] | str,
    *,
    created_at_utc: str | None = None,
) -> Path:
    """Write orae.platform_package_manifest/v1 and return its path."""
    digest = str(package_sha256).strip().lower()
    if len(digest) != 64 or any(c not in "0123456789abcdef" for c in digest):
        raise ValueError(f"package_sha256 must be 64 lowercase hex chars; got {package_sha256!r}")

    pkg = Path(package_path)
    package_rel = to_repo_relative(pkg) if pkg.is_absolute() or pkg.exists() else Path(package_path).as_posix()

    builder = _normalize_builder(builder_identity)
    timestamp = created_at_utc or datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

    payload: dict[str, Any] = {
        "schema": PACKAGE_MANIFEST_SCHEMA,
        "platform": str(platform).strip().lower(),
        "package_path": package_rel,
        "package_sha256": digest,
        "derived_from_snapshot_id": snapshot.snapshot_id,
        "product": {
            "name": snapshot.product_name,
            "version": snapshot.product_version,
        },
        "architecture": {
            "runtime": snapshot.architecture_runtime,
            "calendar": snapshot.architecture_calendar,
            "cosmology": snapshot.architecture_cosmology,
        },
        "builder": builder,
        "created_at_utc": timestamp,
    }

    out = platform_manifest_path(platform)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(payload, indent=2, sort_keys=False) + "\n", encoding="utf-8")
    return out


def _normalize_builder(builder_identity: Mapping[str, Any] | str) -> dict[str, Any]:
    if isinstance(builder_identity, str):
        return {"name": builder_identity}
    if not isinstance(builder_identity, Mapping):
        raise TypeError("builder_identity must be a mapping or string")
    name = builder_identity.get("name")
    if not name:
        raise ValueError("builder_identity.name is required")
    return dict(builder_identity)
