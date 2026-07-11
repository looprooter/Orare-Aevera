"""Cosmology Backend bundle build + provenance (Phase R-2B1)."""

from __future__ import annotations

import json
import zipfile
from pathlib import Path
from typing import Any

from buildlib.constants import ROOT
from buildlib.dist_layout import ARTIFACT_COSMOLOGY_BUNDLE, ARTIFACT_PYODIDE
from buildlib.hash_utils import sha256_file

COSMOLOGY_BUNDLE_FILENAME = "cosmology_bundle.zip"
PROVENANCE_FILENAME = ".orae-cosmology-bundle-provenance.json"
PROVENANCE_SCHEMA = "orae-cosmology-bundle-provenance/v1"
PYODIDE_MANIFEST_INSIDE_ZIP = "pyodide_manifest.json"
PYODIDE_MANIFEST_SCHEMA = "orae-pyodide-cosmology/v1"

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

EXCLUDE_DIR_NAMES = frozenset(
    {
        "observatory",
        "accuracy",
        "stability",
        "validation",
        "api",
        "engine",
    }
)


class PyodideBundleError(RuntimeError):
    """Hard failure — cosmology bundle build or provenance invalid."""


def provenance_path(*, bundle_dir: Path | None = None) -> Path:
    return (bundle_dir or ARTIFACT_PYODIDE) / PROVENANCE_FILENAME


def bundle_output_path(*, bundle_dir: Path | None = None) -> Path:
    return bundle_dir or ARTIFACT_COSMOLOGY_BUNDLE


def _allowed(rel_posix: str) -> bool:
    if not rel_posix.startswith("COSMOLOGY/"):
        return False
    parts = rel_posix.split("/")
    if any(part in EXCLUDE_DIR_NAMES for part in parts):
        return False
    return any(rel_posix.startswith(prefix) for prefix in INCLUDE_PREFIXES)


def build_cosmology_bundle(*, out_path: Path | None = None) -> Path:
    """Build canonical cosmology_bundle.zip and write provenance witness."""
    dest = out_path or ARTIFACT_COSMOLOGY_BUNDLE
    dest.parent.mkdir(parents=True, exist_ok=True)

    manifest_files: list[str] = []
    tmp = dest.with_suffix(".zip.tmp")
    with zipfile.ZipFile(tmp, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for path in sorted(ROOT.rglob("COSMOLOGY/**/*.py")):
            rel = path.relative_to(ROOT).as_posix()
            if not _allowed(rel):
                continue
            zf.write(path, rel)
            manifest_files.append(rel)
        zf.writestr(
            PYODIDE_MANIFEST_INSIDE_ZIP,
            json.dumps(
                {"schema": PYODIDE_MANIFEST_SCHEMA, "files": manifest_files},
                indent=2,
                sort_keys=True,
            )
            + "\n",
        )
    tmp.replace(dest)

    bundle_sha256 = sha256_file(dest)
    record = {
        "schema": PROVENANCE_SCHEMA,
        "bundle_file": COSMOLOGY_BUNDLE_FILENAME,
        "bundle_sha256": bundle_sha256,
        "module_count": len(manifest_files),
        "pyodide_manifest_schema": PYODIDE_MANIFEST_SCHEMA,
    }
    write_cosmology_bundle_provenance(record, bundle_dir=dest.parent)
    try:
        label = dest.relative_to(ROOT)
    except ValueError:
        label = dest
    print(
        f"Wrote {label} ({len(manifest_files)} Python modules, sha256={bundle_sha256[:16]}...)"
    )
    return dest


def write_cosmology_bundle_provenance(
    record: dict[str, Any],
    *,
    bundle_dir: Path | None = None,
) -> Path:
    out = provenance_path(bundle_dir=bundle_dir)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(record, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return out


def read_cosmology_bundle_provenance(*, bundle_dir: Path | None = None) -> dict[str, Any]:
    path = provenance_path(bundle_dir=bundle_dir)
    if not path.is_file():
        raise PyodideBundleError(f"missing cosmology bundle provenance: {path}")
    return json.loads(path.read_text(encoding="utf-8"))


def assert_cosmology_bundle_provenance(*, bundle_dir: Path | None = None) -> dict[str, Any]:
    """Verify bundle file exists and matches provenance witness."""
    bundle_dir = bundle_dir or ARTIFACT_PYODIDE
    bundle_path = bundle_dir / COSMOLOGY_BUNDLE_FILENAME
    if not bundle_path.is_file():
        raise PyodideBundleError(f"missing cosmology bundle: {bundle_path}")

    record = read_cosmology_bundle_provenance(bundle_dir=bundle_dir)
    if record.get("schema") != PROVENANCE_SCHEMA:
        raise PyodideBundleError(f"invalid provenance schema: {record.get('schema')!r}")

    live_sha = sha256_file(bundle_path)
    locked_sha = record.get("bundle_sha256")
    if not locked_sha:
        raise PyodideBundleError("provenance missing bundle_sha256")
    if live_sha != locked_sha:
        raise PyodideBundleError(
            f"cosmology bundle SHA mismatch: provenance={locked_sha} live={live_sha}"
        )
    return record
