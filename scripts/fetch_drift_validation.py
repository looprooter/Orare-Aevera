#!/usr/bin/env python3
"""Fetch or copy Phase 11 drift validation Horizons snapshots."""

from __future__ import annotations

import argparse
import hashlib
import json
import shutil
from datetime import datetime, timezone
from pathlib import Path

from COSMOLOGY.reference.drift_epochs import DRIFT_VALIDATION_EPOCHS
from DATA.paths import paths

REPO = paths.root.parent
import sys

sys.path.insert(0, str(REPO))
DRIFT_DIR = paths.horizons_drift_validation
VECTORS_DIR = DRIFT_DIR / "vectors"

# Import fetch helpers from existing script
from scripts.fetch_reference_data import (  # noqa: E402
    BODY_IDS,
    HELIO_PLANETS,
    _horizons_time_window,
    _jd_for_utc_iso,
    fetch_body_ecliptic,
    horizons_provenance,
    horizons_text,
    parse_horizons_vectors,
)

ALL_ANGLE_BODIES = (
    "sun",
    "moon",
    "mercury",
    "venus",
    "mars",
    "jupiter",
    "saturn",
    "uranus",
    "neptune",
)


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _copy_legacy(epoch_id: str, meta: dict) -> bool:
    """Copy existing horizons/vectors into drift_validation if available."""
    copied = False
    leg_h = meta.get("legacy_horizons_file")
    if leg_h:
        src = paths.horizons / leg_h
        if src.is_file():
            dst = DRIFT_DIR / f"horizons_{epoch_id}.json"
            shutil.copy2(src, dst)
            copied = True
    leg_v = meta.get("legacy_vectors_file")
    if leg_v:
        src = paths.horizons_vectors / leg_v
        if src.is_file():
            VECTORS_DIR.mkdir(parents=True, exist_ok=True)
            shutil.copy2(src, VECTORS_DIR / f"{epoch_id}.json")
            copied = True
    return copied


def _fetch_angle_snapshot(epoch_id: str, meta: dict) -> Path:
    stamp = meta["utc_stamp"]
    bodies: dict = {}
    for name in ALL_ANGLE_BODIES:
        bid = BODY_IDS[name]
        try:
            bodies[name] = fetch_body_ecliptic(bid, stamp)
            print(f"  angle {epoch_id}/{name}")
        except Exception as exc:
            print(f"  angle {epoch_id}/{name} FAILED: {exc}")
    payload = {
        "id": f"horizons_{epoch_id}",
        "label": meta["label"],
        "utc_iso": meta["utc_iso"],
        "utc_stamp_horizons": stamp,
        "description": f"Phase 11 drift validation ({epoch_id})",
        "sources": [
            {
                "name": "NASA/JPL Horizons On-Line Ephemeris System",
                "ephemeris": "DE441",
                "url": "https://ssd.jpl.nasa.gov/horizons/",
            }
        ],
        "provenance": horizons_provenance(
            {
                "EPHEM_TYPE": "OBSERVER",
                "CENTER": "500@399",
                "REF_PLANE": "ECLIPTIC",
                "utc": stamp,
                "phase": "phase11_drift_validation",
            }
        ),
        "bodies": bodies,
    }
    DRIFT_DIR.mkdir(parents=True, exist_ok=True)
    out = DRIFT_DIR / f"horizons_{epoch_id}.json"
    out.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    return out


def _fetch_vector_snapshot(epoch_id: str, meta: dict) -> Path:
    stamp = meta["utc_stamp"]
    start, stop = _horizons_time_window(stamp)
    target_jd = _jd_for_utc_iso(meta["utc_iso"])
    bodies: dict = {}
    for name in HELIO_PLANETS:
        cmd = BODY_IDS[name]
        try:
            parsed = parse_horizons_vectors(
                horizons_text(
                    {
                        "format": "text",
                        "COMMAND": cmd,
                        "EPHEM_TYPE": "VECTORS",
                        "CENTER": "500@10",
                        "START_TIME": f"'{start}'",
                        "STOP_TIME": f"'{stop}'",
                        "STEP_SIZE": "'1 m'",
                        "REF_PLANE": "ECLIPTIC",
                        "REF_SYSTEM": "J2000",
                        "OUT_UNITS": "AU-D",
                        "VEC_TABLE": "2",
                        "VEC_LABELS": "NO",
                        "CAL_FORMAT": "CAL",
                    }
                ),
                target_jd=target_jd,
            )
            vel = parsed.get("velocity")
            bodies[name] = {
                "position": parsed["position"],
                "velocity": {
                    "vx": vel["vx"],
                    "vy": vel["vy"],
                    "vz": vel["vz"],
                }
                if vel
                else None,
                "jd_tdb": parsed["jd_tdb"],
                "frame": "J2000 ecliptic heliocentric",
                "origin": "SUN",
            }
            print(f"  vector {epoch_id}/{name}")
        except Exception as exc:
            print(f"  vector {epoch_id}/{name} FAILED: {exc}")
    VECTORS_DIR.mkdir(parents=True, exist_ok=True)
    payload = {
        "epoch_id": epoch_id,
        "utc_iso": meta["utc_iso"],
        "target_jd_tdb": target_jd,
        "source": "NASA/JPL Horizons DE441",
        "provenance": horizons_provenance(
            {
                "EPHEM_TYPE": "VECTORS",
                "CENTER": "500@10",
                "REF_SYSTEM": "J2000",
                "phase": "phase11_drift_validation",
            }
        ),
        "bodies": bodies,
    }
    out = VECTORS_DIR / f"{epoch_id}.json"
    out.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    return out


def ensure_epoch(epoch_id: str, *, fetch_missing: bool = True) -> None:
    meta = DRIFT_VALIDATION_EPOCHS[epoch_id]
    h_path = DRIFT_DIR / f"horizons_{epoch_id}.json"
    v_path = VECTORS_DIR / f"{epoch_id}.json"
    if h_path.is_file() and v_path.is_file():
        print(f"  {epoch_id}: already present")
        return
    if _copy_legacy(epoch_id, meta) and h_path.is_file() and v_path.is_file():
        print(f"  {epoch_id}: copied from legacy")
        return
    if not fetch_missing:
        print(f"  {epoch_id}: missing (use --fetch)")
        return
    print(f"Fetching {epoch_id}...")
    if not h_path.is_file():
        _fetch_angle_snapshot(epoch_id, meta)
    if not v_path.is_file():
        _fetch_vector_snapshot(epoch_id, meta)


def write_manifest() -> Path:
    DRIFT_DIR.mkdir(parents=True, exist_ok=True)
    files: list[dict] = []
    for epoch_id in DRIFT_VALIDATION_EPOCHS:
        for rel in (
            f"horizons_{epoch_id}.json",
            f"vectors/{epoch_id}.json",
        ):
            p = DRIFT_DIR / rel
            if p.is_file():
                files.append(
                    {
                        "path": rel.replace("\\", "/"),
                        "epoch_id": epoch_id,
                        "checksum_sha256": _sha256(p),
                        "size_bytes": p.stat().st_size,
                    }
                )
    manifest = {
        "generated_utc": datetime.now(timezone.utc).isoformat(),
        "phase": "phase11",
        "source_authority": "NASA/JPL Horizons DE441",
        "epoch_count": len(DRIFT_VALIDATION_EPOCHS),
        "files": files,
    }
    out = DRIFT_DIR / "manifest.json"
    out.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    return out


def main() -> None:
    parser = argparse.ArgumentParser(description="Phase 11 drift validation data")
    parser.add_argument("--all", action="store_true", help="Ensure all epochs")
    parser.add_argument("--fetch", action="store_true", help="Network fetch if missing")
    parser.add_argument("--epoch", action="append", help="Single epoch id")
    parser.add_argument("--manifest-only", action="store_true")
    args = parser.parse_args()

    if args.manifest_only:
        print(f"Wrote {write_manifest()}")
        return

    ids = args.epoch or list(DRIFT_VALIDATION_EPOCHS.keys())
    if args.all:
        ids = list(DRIFT_VALIDATION_EPOCHS.keys())

    for eid in ids:
        ensure_epoch(eid, fetch_missing=args.fetch or args.all)

    print(f"Wrote {write_manifest()}")


if __name__ == "__main__":
    main()
