"""
Human-scale unit derivations — Derived Metrics layer only.

Pure unit conversion; no engine or astronomy imports.
"""

from __future__ import annotations

import copy
from typing import Any

# IAU 2012 AU definition (km) — duplicated here to keep derived layer independent of astronomy/
KM_PER_AU: float = 149597870.7
SECONDS_PER_DAY: float = 86400.0
DEG_PER_DAY_TO_ARCSEC_PER_HOUR: float = 3600.0 / 24.0


def _distance_meta() -> dict[str, Any]:
    return {
        "unit_family": "distance",
        "canonical_unit": "AU",
        "derived_units": ["km", "million_km"],
    }


def _velocity_meta() -> dict[str, Any]:
    return {
        "unit_family": "velocity",
        "canonical_unit": "AU/day",
        "derived_units": ["km/s", "km/day"],
    }


def _rate_meta() -> dict[str, Any]:
    return {
        "unit_family": "orbital_rate",
        "canonical_unit": "AU/day",
        "derived_units": ["km/day", "km/s"],
    }


def _angular_rate_meta() -> dict[str, Any]:
    return {
        "unit_family": "angular_rate",
        "canonical_unit": "deg/day",
        "derived_units": ["arcsec/hour"],
    }


def _illumination_meta() -> dict[str, Any]:
    return {
        "unit_family": "illumination",
        "canonical_unit": "fraction",
        "derived_units": ["percent"],
    }


def append_distance_au_fields(target: dict[str, Any], *, key: str = "distance_au") -> None:
    if key not in target or target[key] is None:
        return
    au = float(target[key])
    km = au * KM_PER_AU
    target["distance_km"] = km
    target["distance_million_km"] = km / 1_000_000.0
    if "unit_family" not in target:
        target.update(_distance_meta())


def append_position_au_components(pos: dict[str, Any]) -> dict[str, Any]:
    """Return position dict with x_km/y_km/z_km appended alongside x/y/z."""
    out = dict(pos)
    if "x" in out:
        out["x_km"] = float(out["x"]) * KM_PER_AU
        out["y_km"] = float(out["y"]) * KM_PER_AU
        out["z_km"] = float(out["z"]) * KM_PER_AU
        out.setdefault("unit_family", "position")
        out.setdefault("canonical_unit", "AU")
        out.setdefault("derived_units", ["km"])
    return out


def append_velocity_au_per_day_fields(target: dict[str, Any]) -> None:
    speed = target.get("speed_au_per_day")
    if speed is not None:
        target["velocity_km_per_day"] = float(speed) * KM_PER_AU
        target["velocity_km_per_s"] = float(speed) * KM_PER_AU / SECONDS_PER_DAY

    vel = target.get("velocity_au_per_day")
    if isinstance(vel, dict) and "x" in vel:
        v = dict(vel)
        for comp, label in (("x", "vx"), ("y", "vy"), ("z", "vz")):
            if comp in v:
                au_day = float(v[comp])
                v[f"{label}_km_per_s"] = au_day * KM_PER_AU / SECONDS_PER_DAY
                v[f"{label}_km_per_day"] = au_day * KM_PER_AU
        v.setdefault("unit_family", "velocity")
        v.setdefault("canonical_unit", "AU/day")
        v.setdefault("derived_units", ["km/s", "km/day"])
        target["velocity_au_per_day"] = v

    if speed is not None or vel:
        target.setdefault("unit_family", "velocity")
        target.setdefault("canonical_unit", "AU/day")
        target.setdefault("derived_units", ["km/s", "km/day"])


def append_distance_rate_fields(target: dict[str, Any], *, key: str = "distance_rate_au_per_day") -> None:
    if key not in target or target[key] is None:
        return
    rate_au = float(target[key])
    target["distance_rate_km_per_day"] = rate_au * KM_PER_AU
    target["distance_rate_km_per_s"] = rate_au * KM_PER_AU / SECONDS_PER_DAY
    if "unit_family" not in target:
        target.update(_rate_meta())


def append_longitude_rate_fields(target: dict[str, Any], *, key: str = "longitude_rate_deg_per_day") -> None:
    if key not in target and "heliocentric_longitude_rate_deg_per_day" in target:
        key = "heliocentric_longitude_rate_deg_per_day"
    if key not in target or target[key] is None:
        return
    rate = float(target[key])
    target["longitude_rate_arcsec_per_hour"] = rate * DEG_PER_DAY_TO_ARCSEC_PER_HOUR
    if key == "heliocentric_longitude_rate_deg_per_day":
        target["heliocentric_longitude_rate_arcsec_per_hour"] = rate * DEG_PER_DAY_TO_ARCSEC_PER_HOUR
    if "geocentric_longitude_rate_deg_per_day" in target and target["geocentric_longitude_rate_deg_per_day"] is not None:
        g = float(target["geocentric_longitude_rate_deg_per_day"])
        target["geocentric_longitude_rate_arcsec_per_hour"] = g * DEG_PER_DAY_TO_ARCSEC_PER_HOUR
    if "unit_family" not in target:
        target.update(_angular_rate_meta())


def append_illumination_fields(target: dict[str, Any]) -> None:
    frac = target.get("illumination_fraction")
    if frac is not None and "illumination_percent" not in target:
        target["illumination_percent"] = float(frac) * 100.0
    if frac is not None:
        target.setdefault("unit_family", "illumination")
        target.setdefault("canonical_unit", "fraction")
        target.setdefault("derived_units", ["percent"])


def enrich_rates_dict(rates: dict[str, Any]) -> dict[str, Any]:
    out = dict(rates)
    append_distance_rate_fields(out)
    append_longitude_rate_fields(out)
    if "latitude_rate_deg_per_day" in out and out["latitude_rate_deg_per_day"] is not None:
        lat = float(out["latitude_rate_deg_per_day"])
        out["latitude_rate_arcsec_per_hour"] = lat * DEG_PER_DAY_TO_ARCSEC_PER_HOUR
    return out


def enrich_body_state_dict(body: dict[str, Any]) -> dict[str, Any]:
    """Enrich a body snapshot (heliocentric or geocentric) with human-scale fields."""
    out = copy.deepcopy(body)
    append_distance_au_fields(out)
    if isinstance(out.get("position_au"), dict):
        out["position_au"] = append_position_au_components(out["position_au"])
    append_velocity_au_per_day_fields(out)
    if isinstance(out.get("rates"), dict):
        out["rates"] = enrich_rates_dict(out["rates"])
    return out


def enrich_motion_entry(entry: dict[str, Any]) -> dict[str, Any]:
    out = dict(entry)
    append_distance_rate_fields(out, key="heliocentric_distance_rate_au_per_day")
    append_longitude_rate_fields(out)
    return out


def enrich_orbital_body(entry: dict[str, Any]) -> dict[str, Any]:
    out = dict(entry)
    append_longitude_rate_fields(out)
    append_distance_au_fields(out)
    append_distance_rate_fields(out)
    return out


def enrich_lunar_dict(lunar: dict[str, Any]) -> dict[str, Any]:
    out = dict(lunar)
    append_distance_au_fields(out)
    append_distance_rate_fields(out)
    append_illumination_fields(out)
    if isinstance(out.get("velocity_au_per_day"), dict):
        append_velocity_au_per_day_fields(out)
    elif out.get("speed_au_per_day") is not None:
        append_velocity_au_per_day_fields(out)
    return out


def enrich_geocentric_bodies(bodies: dict[str, dict[str, Any]]) -> dict[str, dict[str, Any]]:
    return {name: enrich_body_state_dict(body) for name, body in bodies.items()}


def enrich_motion(motion: dict[str, dict[str, Any]]) -> dict[str, dict[str, Any]]:
    return {name: enrich_motion_entry(entry) for name, entry in motion.items()}


def enrich_orbital(orbital: dict[str, Any]) -> dict[str, Any]:
    out = dict(orbital)
    if "earth" in out:
        out["earth"] = enrich_orbital_body(out["earth"])
    if "moon" in out:
        out["moon"] = enrich_orbital_body(out["moon"])
    if "planets" in out and isinstance(out["planets"], dict):
        out["planets"] = {
            name: enrich_orbital_body(entry) for name, entry in out["planets"].items()
        }
    return out


def build_heliocentric_human(direct_bodies: dict[str, dict[str, Any]]) -> dict[str, dict[str, Any]]:
    """Human-scale enrichment for heliocentric inspection (from direct body dicts)."""
    return {name: enrich_body_state_dict(body) for name, body in direct_bodies.items()}


def propagate_barycentric_human(barycentric: dict[str, Any]) -> dict[str, Any]:
    """
  Propagate existing km fields — do not recompute SSB/EMB physics.
  Adds metadata where km values already exist.
    """
    out = copy.deepcopy(barycentric)

    ssb = out.get("solar_system_barycenter")
    if isinstance(ssb, dict):
        if "distance_from_sun_km" in ssb and "distance_from_sun_au" in ssb:
            ssb.setdefault("unit_family", "distance")
            ssb.setdefault("canonical_unit", "AU")
            ssb.setdefault("derived_units", ["km"])

    emb = out.get("earth_moon_barycenter")
    if isinstance(emb, dict) and "emb_offset_km" in emb:
        emb.setdefault("unit_family", "barycentric_offset")
        emb.setdefault("canonical_unit", "km")

    body_refs = out.get("body_reference_states")
    if isinstance(body_refs, dict):
        for name, ref in body_refs.items():
            if not isinstance(ref, dict):
                continue
            for view in ("heliocentric", "barycentric"):
                sv = ref.get(view)
                if isinstance(sv, dict) and sv.get("distance_from_ssb_km") is not None:
                    sv.setdefault("unit_family", "distance")
                    sv.setdefault("canonical_unit", "AU")
                    sv.setdefault("derived_units", ["km"])

    return out
