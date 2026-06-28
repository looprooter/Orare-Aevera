"""Validation file provenance manifest (Phase 7+, paths Phase 8)."""

from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

from DATA.paths import REPO_ROOT, paths


def _meta_for(path: Path) -> dict[str, str]:
    name = path.name
    parent = path.parent.name
    if parent == "vectors":
        return {
            "epoch": name.replace(".json", ""),
            "source": "NASA/JPL Horizons DE441",
            "query_method": "VECTORS heliocentric J2000",
            "frame": "J2000 ecliptic",
            "timescale": "TDB",
        }
    if name.startswith("horizons_"):
        epoch = name.replace("horizons_", "").replace(".json", "")
        return {
            "epoch": epoch,
            "source": "NASA/JPL Horizons DE441",
            "query_method": "OBSERVER geocentric ecliptic apparent",
            "frame": "ECLIPTIC_OF_DATE",
            "timescale": "TDB",
        }
    return {
        "epoch": name.replace(".json", ""),
        "source": "NASA/JPL Horizons DE441",
        "query_method": "documented in file",
        "frame": "ECLIPTIC_OF_DATE",
        "timescale": "TDB",
    }


def _collect_data_files() -> list[Path]:
    out: list[Path] = []
    for d in (paths.validation, paths.horizons, paths.horizons_vectors):
        if d.is_dir():
            out.extend(sorted(d.glob("*.json")))
    return out


def build_validation_manifest() -> dict:
    files = []
    for path in _collect_data_files():
        if not path.is_file():
            continue
        raw = path.read_bytes()
        inner = json.loads(raw.decode("utf-8")) if path.suffix == ".json" else {}
        rel = paths.manifest_relative(path)
        files.append(
            {
                "file": rel,
                "checksum_sha256": hashlib.sha256(raw).hexdigest(),
                "size_bytes": len(raw),
                "generated_at": inner.get("provenance", {}).get("extraction_date_utc")
                or inner.get("generated_utc"),
                **_meta_for(path),
            }
        )
    return {
        "generated_utc": datetime.now(timezone.utc).isoformat(),
        "source_authority": "NASA/JPL Horizons DE441 (ssd.jpl.nasa.gov/horizons)",
        "repo_root": str(REPO_ROOT),
        "files": files,
    }


def write_validation_manifest() -> Path:
    paths.reference.mkdir(parents=True, exist_ok=True)
    out = paths.reference / "validation_manifest.json"
    out.write_text(json.dumps(build_validation_manifest(), indent=2) + "\n", encoding="utf-8")
    return out
