"""Release tree discovery helpers (Phase 26E.3)."""

from __future__ import annotations

from pathlib import Path

from release.constants import ROOT


def release_dist_root() -> Path:
    return ROOT / "dist" / "release"


def discover_release_version_roots(base: Path | None = None) -> list[Path]:
    """Return versioned release trees under dist/release (e.g. v1.0.1/)."""
    root = base or release_dist_root()
    if not root.is_dir():
        return []

    versioned = sorted(
        path
        for path in root.iterdir()
        if path.is_dir() and path.name.startswith("v") and (path / "manifest.json").is_file()
    )
    if versioned:
        return versioned

    if (root / "manifest.json").is_file():
        return [root]
    return []
