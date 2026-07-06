#!/usr/bin/env python3
"""Build a Pyodide-mountable COSMOLOGY source bundle (Phase 5F)."""

from __future__ import annotations

import json
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT_DIR = ROOT / "dist" / "artifacts" / "pyodide"
OUT_ZIP = OUT_DIR / "cosmology_bundle.zip"

# Runtime-critical COSMOLOGY packages only (no audit / network tooling).
INCLUDE_PREFIXES = (
    "COSMOLOGY/public/",
    "COSMOLOGY/core/",
    "COSMOLOGY/ephemeris/",
    "COSMOLOGY/astronomy/",
    "COSMOLOGY/orientation/",
    "COSMOLOGY/time/",
    "COSMOLOGY/utils/",
    "COSMOLOGY/output/",
    "COSMOLOGY/metadata/",
    "COSMOLOGY/reference/",
    "COSMOLOGY/bodies/",
    "COSMOLOGY/diagnostics/",
    "COSMOLOGY/models/",
    "COSMOLOGY/__init__.py",
)

EXCLUDE_DIR_NAMES = {
    "observatory",
    "accuracy",
    "stability",
    "validation",
    "api",
    "engine",
}


def _allowed(rel_posix: str) -> bool:
    if not rel_posix.startswith("COSMOLOGY/"):
        return False
    parts = rel_posix.split("/")
    if any(part in EXCLUDE_DIR_NAMES for part in parts):
        return False
    return any(rel_posix.startswith(prefix) for prefix in INCLUDE_PREFIXES)


def build_bundle() -> Path:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    manifest: list[str] = []
    tmp = OUT_ZIP.with_suffix(".zip.tmp")
    with zipfile.ZipFile(tmp, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for path in sorted(ROOT.rglob("COSMOLOGY/**/*.py")):
            rel = path.relative_to(ROOT).as_posix()
            if not _allowed(rel):
                continue
            zf.write(path, rel)
            manifest.append(rel)
        zf.writestr(
            "pyodide_manifest.json",
            json.dumps({"schema": "orae-pyodide-cosmology/v1", "files": manifest}, indent=2)
            + "\n",
        )
    tmp.replace(OUT_ZIP)
    print(f"Wrote {OUT_ZIP} ({len(manifest)} Python modules)")
    return OUT_ZIP


if __name__ == "__main__":
    build_bundle()
