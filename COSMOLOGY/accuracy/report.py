"""Build full solar-system accuracy report vs frozen Horizons references."""

from __future__ import annotations

import json
import math
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from COSMOLOGY.core.engine import CosmicEngine
from COSMOLOGY.ephemeris.base import BodyPosition
from COSMOLOGY.ephemeris.vsop87 import VSOP87Backend
from COSMOLOGY.observatory.crosscheck import compare_body
from COSMOLOGY.observatory.external_reference import (
    ExternalBodyReference,
    _body_from_json,
    _load_json,
)
from COSMOLOGY.observatory.snapshots import BLUE_MOON_2026
from COSMOLOGY.time.atomic_time import mayan_seconds_since_epoch
from COSMOLOGY.observatory.geocentric_planet import geocentric_planet_apparent
from COSMOLOGY.utils.constants import MAYAN_EPOCH, PLANETS, WINTER_SOLSTICE_2012_UTC

from DATA.paths import paths as data_paths

_AUDITS_DIR = data_paths.audits
_HORIZONS_DIR = data_paths.horizons

BODIES = (
    "sun",
    "moon",
    "mercury",
    "venus",
    "earth",
    "mars",
    "jupiter",
    "saturn",
    "uranus",
    "neptune",
    "pluto",
)

VALIDATION_EPOCHS: dict[str, dict[str, str]] = {
    "j2000": {
        "label": "J2000.0",
        "utc_iso": "2000-01-01T12:00:00+00:00",
        "horizons_file": "horizons_j2000.json",
    },
    "oracle_epoch": {
        "label": "Mayan Epoch",
        "utc_iso": MAYAN_EPOCH.isoformat(),
        "horizons_file": "horizons_oracle_epoch.json",
    },
    "winter_solstice_2012": {
        "label": "Winter Solstice 2012",
        "utc_iso": WINTER_SOLSTICE_2012_UTC.isoformat(),
        "horizons_file": "horizons_winter_solstice_2012.json",
    },
    "blue_moon_2026": {
        "label": "Blue Moon 2026",
        "utc_iso": BLUE_MOON_2026.utc.isoformat(),
        "horizons_file": "horizons_blue_moon_2026.json",
    },
    "epoch_1900": {
        "label": "Historical 1900",
        "utc_iso": "1900-01-01T12:00:00+00:00",
        "horizons_file": "horizons_epoch_1900.json",
    },
    "epoch_2030": {
        "label": "Near future 2030",
        "utc_iso": "2030-01-01T12:00:00+00:00",
        "horizons_file": "horizons_epoch_2030.json",
    },
}

METRICS = ("delta_lambda", "delta_beta", "delta_distance", "delta_ra", "delta_dec")


@dataclass(frozen=True)
class MetricStats:
    mean: float
    rms: float
    max_abs: float
    n: int

    def to_dict(self) -> dict[str, float | int]:
        return {
            "mean": self.mean,
            "rms": self.rms,
            "max_abs": self.max_abs,
            "n": self.n,
        }


def _metric_stats(values: list[float]) -> MetricStats | None:
    if not values:
        return None
    n = len(values)
    mean = sum(values) / n
    rms = math.sqrt(sum(v * v for v in values) / n)
    max_abs = max(abs(v) for v in values)
    return MetricStats(mean=mean, rms=rms, max_abs=max_abs, n=n)


def _body_to_computed_dict(body: BodyPosition) -> dict[str, float | str]:
    return {
        "ecliptic_longitude_deg": body.ecliptic_longitude_deg,
        "ecliptic_latitude_deg": body.ecliptic_latitude_deg,
        "distance_au": body.distance_au,
        "ra_deg": body.ra_deg,
        "dec_deg": body.dec_deg,
        "frame": body.frame.value,
    }


def _engine_body(
    engine: CosmicEngine, t: float, name: str, state: Any | None = None
) -> BodyPosition | None:
    if name in PLANETS:
        return geocentric_planet_apparent(engine, name, t)
    st = state if state is not None else engine.compute_state(t)
    if name == "sun":
        return st.sun
    if name == "moon":
        return st.moon
    if name == "earth":
        return geocentric_planet_apparent(engine, "earth", t)
    if name == "pluto":
        return None
    return None


def _load_horizons_epoch(epoch_id: str) -> dict[str, ExternalBodyReference]:
    meta = VALIDATION_EPOCHS[epoch_id]
    path = _HORIZONS_DIR / meta["horizons_file"]
    if not path.exists():
        return {}
    data = _load_json(meta["horizons_file"])
    return {n: _body_from_json(b) for n, b in data.get("bodies", {}).items()}


def build_accuracy_report(engine: CosmicEngine | None = None) -> dict[str, Any]:
    eng = engine or CosmicEngine(VSOP87Backend())
    report: dict[str, Any] = {
        "generated_utc": datetime.now(timezone.utc).isoformat(),
        "reference_ephemeris": "NASA/JPL Horizons DE441 (frozen JSON)",
        "comparison_note": (
            "Validation only — no calibration. Sun uses Observatory frame "
            "harmonization (J2000 → apparent ecliptic of date) where applicable."
        ),
        "epochs": {eid: meta for eid, meta in VALIDATION_EPOCHS.items()},
        "bodies": {},
    }

    for body_name in BODIES:
        body_report: dict[str, Any] = {
            "epochs": {},
            "statistics": {},
            "notes": [],
        }
        metric_values: dict[str, list[float]] = {m: [] for m in METRICS}

        for epoch_id, meta in VALIDATION_EPOCHS.items():
            utc = datetime.fromisoformat(meta["utc_iso"])
            t = mayan_seconds_since_epoch(utc)
            ext_map = _load_horizons_epoch(epoch_id)
            ext = ext_map.get(body_name)

            if body_name == "earth":
                body_report["epochs"][epoch_id] = {
                    "status": "skipped",
                    "reason": "Geocentric Earth comparison not defined vs Horizons observer",
                }
                continue

            state = eng.compute_state(t)
            computed_pos = _engine_body(eng, t, body_name, state)
            if computed_pos is None:
                body_report["epochs"][epoch_id] = {
                    "status": "not_implemented",
                    "reason": "No engine ephemeris for this body",
                }
                body_report["notes"].append("Engine ephemeris not available")
                continue

            if ext is None:
                body_report["epochs"][epoch_id] = {
                    "status": "no_reference",
                    "reason": "Missing in Horizons export",
                }
                continue

            xc = compare_body(
                body_name,
                _body_to_computed_dict(computed_pos),
                ext,
                "NASA/JPL Horizons DE441",
                t,
            )
            deltas = {m: xc[m] for m in METRICS}
            deltas["conversion_applied"] = xc["conversion_applied"]
            deltas["engine_frame"] = xc["engine_frame"]
            deltas["external_frame"] = xc["external_frame"]
            body_report["epochs"][epoch_id] = deltas
            for m in METRICS:
                metric_values[m].append(float(xc[m]))

        for m in METRICS:
            st = _metric_stats(metric_values[m])
            if st:
                body_report["statistics"][m] = st.to_dict()

        report["bodies"][body_name] = body_report

    return report


def _summary_markdown(report: dict[str, Any]) -> str:
    lines = [
        "# Cosmology_v1 — Accuracy Summary",
        "",
        f"Generated: {report['generated_utc']}",
        "",
        "Reference: NASA/JPL Horizons DE441 (frozen `DATA/horizons/horizons_*.json`).",
        "",
        "No calibration was applied. Sun longitude comparisons use frame harmonization "
        "in the Observatory layer (precession + nutation).",
        "",
    ]
    for body_name in BODIES:
        br = report["bodies"].get(body_name, {})
        lines.append(f"## {body_name.capitalize()}")
        stats = br.get("statistics", {})
        if not stats:
            notes = br.get("notes") or [br["epochs"].get(e, {}).get("reason", "N/A") for e in VALIDATION_EPOCHS]
            lines.append(f"- Status: limited data ({notes})")
            lines.append("")
            continue
        lam = stats.get("delta_lambda", {})
        if lam:
            lines.append(
                f"- Mean longitude error (Δλ): {lam['mean']:+.6f}° "
                f"(RMS {lam['rms']:.6f}°, max |Δλ| {lam['max_abs']:.6f}°)"
            )
        beta = stats.get("delta_beta", {})
        if beta:
            lines.append(
                f"- Mean latitude error (Δβ): {beta['mean']:+.6f}° "
                f"(max |Δβ| {beta['max_abs']:.6f}°)"
            )
        dist = stats.get("delta_distance", {})
        if dist:
            lines.append(
                f"- Mean distance error: {dist['mean']:+.6f} AU "
                f"(max |Δd| {dist['max_abs']:.6f} AU)"
            )
        lines.append("")
    return "\n".join(lines)


def _planetary_heliocentric_position_score() -> float | None:
    """Heliocentric 3D position vs Horizons vectors (physics/truncation, not center mismatch)."""
    path = data_paths.audits / "vector_validation_report.json"
    if not path.exists():
        return None
    data = json.loads(path.read_text(encoding="utf-8"))
    errs: list[float] = []
    for br in data.get("bodies", {}).values():
        for rec in br.get("epochs", {}).values():
            p = rec.get("position_error_km")
            if isinstance(p, (int, float)):
                errs.append(float(p))
    if not errs:
        return None
    rms_km = math.sqrt(sum(e * e for e in errs) / len(errs))
    return max(0.0, min(100.0, 100.0 - rms_km / 1.0e5))


def _planetary_velocity_score() -> float | None:
    """From Observatory vector_validation_report.json (heliocentric vs Horizons)."""
    path = data_paths.audits / "vector_validation_report.json"
    if not path.exists():
        return None
    data = json.loads(path.read_text(encoding="utf-8"))
    errs: list[float] = []
    for br in data.get("bodies", {}).values():
        for rec in br.get("epochs", {}).values():
            v = rec.get("velocity_error_km_per_s")
            if isinstance(v, (int, float)):
                errs.append(float(v))
    if not errs:
        return None
    rms = math.sqrt(sum(e * e for e in errs) / len(errs))
    return max(0.0, min(100.0, 100.0 - rms * 100.0))


def build_scorecard(report: dict[str, Any]) -> dict[str, Any]:
    """Scorecard 2.0 — subsystem health (0–100, higher is better)."""

    def lon_score(body: str, *, geocentric_planets: bool = False) -> float | None:
        st = report["bodies"].get(body, {}).get("statistics", {}).get("delta_lambda")
        if not st or st["n"] == 0:
            return None
        rms = st["rms"]
        if geocentric_planets and body in PLANETS:
            # VSOP87 truncation: ~1° RMS → ~90 score, not center-mismatch zeros
            return max(0.0, min(100.0, 100.0 - rms * 10.0))
        return max(0.0, min(100.0, 100.0 - rms * 100.0))

    def dist_score(body: str) -> float | None:
        st = report["bodies"].get(body, {}).get("statistics", {}).get("delta_distance")
        if not st or st["n"] == 0:
            return None
        rms_au = st["rms"]
        return max(0.0, min(100.0, 100.0 - rms_au * 50.0))

    sun_acc = lon_score("sun")
    moon_acc = lon_score("moon")
    planet_names = ("mercury", "venus", "mars", "jupiter", "saturn", "uranus", "neptune")
    planet_lon = [
        lon_score(p, geocentric_planets=True)
        for p in planet_names
        if lon_score(p, geocentric_planets=True) is not None
    ]
    planet_dist = [
        dist_score(p)
        for p in planet_names
        if dist_score(p) is not None
    ]
    helio_pos = _planetary_heliocentric_position_score()
    geo_parts = []
    if planet_lon:
        geo_parts.append(sum(planet_lon) / len(planet_lon))
    if planet_dist:
        geo_parts.append(sum(planet_dist) / len(planet_dist))
    geo_mean = sum(geo_parts) / len(geo_parts) if geo_parts else None
    planetary_position = None
    if helio_pos is not None and geo_mean is not None:
        planetary_position = 0.5 * helio_pos + 0.5 * geo_mean
    elif helio_pos is not None:
        planetary_position = helio_pos
    elif geo_mean is not None:
        planetary_position = geo_mean

    planetary_velocity = _planetary_velocity_score()
    parts = [
        x
        for x in (sun_acc, moon_acc, planetary_position, planetary_velocity)
        if x is not None
    ]
    overall = sum(parts) / len(parts) if parts else 0.0

    return {
        "generated_utc": report["generated_utc"],
        "version": "2.0",
        "sun_accuracy": sun_acc,
        "moon_accuracy": moon_acc,
        "planetary_position_accuracy": planetary_position,
        "planetary_velocity_accuracy": planetary_velocity,
        "overall_accuracy": overall,
        "method": {
            "longitude": "Sun/Moon: 100-100*RMS(deg); planets geocentric: 100-10*RMS(deg)",
            "distance": "Geocentric apparent distance vs Horizons OBSERVER",
            "heliocentric_position": "100 - RMS(position_error_km)/1e5 from vector_validation",
            "velocity": "vector_validation velocity_error_km_per_s",
            "error_classes": {
                "physics_truncation": "VSOP87B term limits vs DE441",
                "implementation": "resolved in Phase 7.1 (single pipeline)",
            },
        },
        "legacy_fields": {
            "sun_accuracy_score": sun_acc,
            "moon_accuracy_score": moon_acc,
            "planetary_accuracy_score": planetary_position,
            "overall_accuracy_score": overall,
        },
        "per_body": {
            b: {
                "longitude_score": lon_score(b),
                "distance_score": dist_score(b),
            }
            for b in BODIES
            if lon_score(b) is not None or dist_score(b) is not None
        },
    }


def write_accuracy_artifacts(engine: CosmicEngine | None = None) -> dict[str, Path]:
    report = build_accuracy_report(engine)
    _AUDITS_DIR.mkdir(parents=True, exist_ok=True)
    report_path = _AUDITS_DIR / "accuracy_report.json"
    report_path.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    summary_path = _AUDITS_DIR / "SUMMARY.md"
    summary_path.write_text(_summary_markdown(report), encoding="utf-8")
    scorecard_path = _AUDITS_DIR / "scorecard.json"
    scorecard_path.write_text(
        json.dumps(build_scorecard(report), indent=2) + "\n", encoding="utf-8"
    )
    return {
        "accuracy_report": report_path,
        "summary": summary_path,
        "scorecard": scorecard_path,
    }
