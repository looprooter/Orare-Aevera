"""Load externally sourced reference data (JPL Horizons, Swiss Ephemeris exports, etc.)."""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from COSMOLOGY.utils.math import normalize_degrees
from DATA.paths import paths


@dataclass(frozen=True)
class ExternalBodyReference:
    ecliptic_longitude_deg: float
    ecliptic_latitude_deg: float
    distance_au: float
    ra_deg: float = 0.0
    dec_deg: float = 0.0
    tropical_longitude_deg: float = 0.0
    sidereal_longitude_deg: float = 0.0
    frame: str = "ECLIPTIC_OF_DATE"


@dataclass(frozen=True)
class ExternalSnapshotReference:
    """Authoritative checkpoint from outside the Core Engine."""

    id: str
    label: str
    utc_iso: str
    description: str
    sources: tuple[dict[str, Any], ...]
    phase_constraint_deg: float
    phase_tolerance_deg: float
    sun: ExternalBodyReference
    moon: ExternalBodyReference | None
    moon_sun_separation_deg: float
    phase_name: str
    bodies: dict[str, ExternalBodyReference]
    solstice_constraint_deg: float | None = None

    @property
    def phase_constraint_met_by_external(self) -> bool:
        if self.moon_sun_separation_deg <= 0:
            return True
        err = abs(
            normalize_degrees(self.moon_sun_separation_deg - self.phase_constraint_deg)
        )
        err = min(err, 360.0 - err)
        return err <= self.phase_tolerance_deg


def _load_json(name: str) -> dict[str, Any]:
    found = paths.find_json(name)
    if found is None:
        raise FileNotFoundError(f"External data file not found: {name}")
    with found.open(encoding="utf-8") as f:
        return json.load(f)


def _body_from_json(b: dict[str, Any]) -> ExternalBodyReference:
    return ExternalBodyReference(
        ecliptic_longitude_deg=float(b["ecliptic_longitude_deg"]),
        ecliptic_latitude_deg=float(b.get("ecliptic_latitude_deg", 0.0)),
        distance_au=float(b["distance_au"]),
        ra_deg=float(b.get("ra_deg", 0.0)),
        dec_deg=float(b.get("dec_deg", 0.0)),
        tropical_longitude_deg=float(
            b.get("tropical_longitude_deg", b["ecliptic_longitude_deg"])
        ),
        sidereal_longitude_deg=float(b.get("sidereal_longitude_deg", 0.0)),
        frame=str(b.get("frame", "ECLIPTIC_OF_DATE")),
    )


def load_horizons_epoch_snapshot(snapshot_id: str) -> ExternalSnapshotReference | None:
    """Optional extended Horizons export (all bodies) keyed by snapshot id."""
    path = paths.horizons / f"horizons_{snapshot_id}.json"
    if not path.exists():
        return None
    data = json.loads(path.read_text(encoding="utf-8"))
    bodies = {name: _body_from_json(b) for name, b in data.get("bodies", {}).items()}
    if "sun" not in bodies:
        return None
    return ExternalSnapshotReference(
        id=data.get("id", f"horizons_{snapshot_id}"),
        label=data.get("label", snapshot_id),
        utc_iso=data.get("utc_iso", ""),
        description=data.get("description", ""),
        sources=tuple(data.get("sources", [])),
        phase_constraint_deg=180.0,
        phase_tolerance_deg=1.0,
        sun=bodies["sun"],
        moon=bodies.get("moon"),
        moon_sun_separation_deg=0.0,
        phase_name="",
        bodies=bodies,
    )


def load_external_snapshot(snapshot_id: str) -> ExternalSnapshotReference:
    mapping = {
        "blue_moon_2026": "blue_moon_2026.json",
        "winter_solstice_2012": "winter_solstice_2012.json",
    }
    if snapshot_id not in mapping:
        raise KeyError(f"No external reference file for snapshot: {snapshot_id}")

    data = _load_json(mapping[snapshot_id])
    pc = data.get("phase_constraint", {})
    bodies_raw = data["bodies"]
    derived = data.get("derived_from_external", {})

    bodies = {name: _body_from_json(b) for name, b in bodies_raw.items()}
    moon_body = bodies.get("moon")

    solstice_constraint = pc.get("sun_ecliptic_longitude_deg")
    if solstice_constraint is not None:
        solstice_constraint = float(solstice_constraint)

    return ExternalSnapshotReference(
        id=data["id"],
        label=data["label"],
        utc_iso=data["utc_iso"],
        description=data["description"],
        sources=tuple(data["sources"]),
        phase_constraint_deg=float(pc.get("moon_sun_separation_deg", 180.0)),
        phase_tolerance_deg=float(pc.get("tolerance_deg", 1.0)),
        sun=bodies["sun"],
        moon=moon_body,
        moon_sun_separation_deg=float(derived.get("moon_sun_separation_deg", 0.0)),
        phase_name=str(derived.get("phase_name", "")),
        bodies=bodies,
        solstice_constraint_deg=solstice_constraint,
    )


def external_snapshot_to_dict(ref: ExternalSnapshotReference) -> dict[str, Any]:
    def _body_dict(b: ExternalBodyReference) -> dict[str, Any]:
        return {
            "ecliptic_longitude_deg": b.ecliptic_longitude_deg,
            "ecliptic_latitude_deg": b.ecliptic_latitude_deg,
            "distance_au": b.distance_au,
            "ra_deg": b.ra_deg,
            "dec_deg": b.dec_deg,
            "tropical_longitude_deg": b.tropical_longitude_deg,
            "sidereal_longitude_deg": b.sidereal_longitude_deg,
            "frame": b.frame,
        }

    return {
        "subsystem": "observatory",
        "id": ref.id,
        "label": ref.label,
        "utc_iso": ref.utc_iso,
        "description": ref.description,
        "sources": list(ref.sources),
        "phase_constraint": {
            "moon_sun_separation_deg": ref.phase_constraint_deg,
            "tolerance_deg": ref.phase_tolerance_deg,
            "external_separation_deg": ref.moon_sun_separation_deg,
            "phase_name": ref.phase_name,
            "external_constraint_met": ref.phase_constraint_met_by_external,
        },
        "sun": _body_dict(ref.sun),
        "moon": _body_dict(ref.moon) if ref.moon else None,
        "bodies": {name: _body_dict(b) for name, b in ref.bodies.items()},
        "solstice_constraint_deg": ref.solstice_constraint_deg,
    }
