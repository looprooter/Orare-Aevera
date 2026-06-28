"""
Astrology platform curation — interpretive subset of Astronomy (Phase 17I.B).

No new calculations; prunes the astronomy view model for human-readable presentation.
Screening remains in DerivedMetrics / Developer only until future astrological curation.
"""

from __future__ import annotations

from typing import Any

from COSMOLOGY.output.view_model.astronomy_sections import (
    EARTH_ORIENTATION_ORDER,
    GEO_BODY_ORDER,
    HELIO_BODY_ORDER,
    LUNAR_GEO_ORDER,
    LUNAR_HELIO_ORDER,
    _order_dict,
)

_MAYAN_ATOMIC_KEEP: frozenset[str] = frozenset(
    {
        "ast_mayan_atomic_s",
        "ast_oracle_calendar",
        "utc_iso",
    }
)

_VELOCITY_SCALAR_KEYS: frozenset[str] = frozenset(
    {
        "velocity_km_per_s",
        "velocity_km_per_day",
        "speed_au_per_day",
    }
)

_EARTH_ORIENTATION_KEEP: frozenset[str] = frozenset(
    {
        "obliquity",
        "nutation",
        "precession",
        "sidereal_reference_frames",
    }
)

_PRECESSION_KEEP: frozenset[str] = frozenset({"since_mayan_epoch_deg"})


def _is_arcsec_key(key: str) -> bool:
    return "arcsec" in key


def _prune_dict(value: dict[str, Any]) -> dict[str, Any]:
    out: dict[str, Any] = {}
    for key, item in value.items():
        if _is_arcsec_key(key):
            continue
        if key.endswith("_rad"):
            continue
        pruned = _prune_value(key, item)
        if pruned is not None and pruned != {}:
            out[key] = pruned
    return out


def _prune_value(key: str, value: Any) -> Any | None:
    if _is_arcsec_key(key):
        return None
    if key == "position":
        return None
    if key == "iau_precession_angles":
        return None
    if key == "since_j2000_deg":
        return None
    if key.endswith("_rad"):
        return None

    if key == "velocity" and isinstance(value, dict):
        scalars = {k: v for k, v in value.items() if k in _VELOCITY_SCALAR_KEYS}
        return scalars or None

    if key in ("coordinates", "apparent_coordinates") and isinstance(value, dict):
        ecliptic = value.get("ecliptic")
        return {"ecliptic": ecliptic} if isinstance(ecliptic, dict) else None

    if key in ("apparent_motion", "ecliptic_rates", "lunar_orbital_motion") and isinstance(
        value, dict
    ):
        rates = {k: v for k, v in value.items() if not _is_arcsec_key(k)}
        return rates or None

    if key == "precession" and isinstance(value, dict):
        kept = {k: v for k, v in value.items() if k in _PRECESSION_KEEP}
        return kept or None

    if isinstance(value, dict):
        return _prune_dict(value) or None

    return value


def _prune_body(body: dict[str, Any], order: tuple[str, ...]) -> dict[str, Any]:
    pruned: dict[str, Any] = {}
    for key, value in body.items():
        if key == "position":
            continue
        item = _prune_value(key, value)
        if item is not None and item != {}:
            pruned[key] = item
    return _order_dict(pruned, order)


def _prune_mayan_atomic(mayan: dict[str, Any] | None) -> dict[str, Any]:
    if not mayan:
        return {}
    return {k: mayan[k] for k in _MAYAN_ATOMIC_KEEP if k in mayan}


def _prune_earth_orientation(orientation: dict[str, Any] | None) -> dict[str, Any]:
    if not orientation:
        return {}
    raw: dict[str, Any] = {}
    for key in _EARTH_ORIENTATION_KEEP:
        if key not in orientation:
            continue
        item = _prune_value(key, orientation[key])
        if item is not None and item != {}:
            raw[key] = item
    return _order_dict(raw, EARTH_ORIENTATION_ORDER)


def _prune_bodies(
    section: dict[str, Any] | None,
    order: tuple[str, ...],
) -> dict[str, Any]:
    bodies = section.get("bodies") if isinstance(section, dict) else None
    if not isinstance(bodies, dict):
        return {"bodies": {}}
    return {
        "bodies": {
            name: _prune_body(body, order)
            for name, body in bodies.items()
            if isinstance(body, dict)
        }
    }


def _prune_lunar(lunar: dict[str, Any] | None) -> dict[str, Any]:
    if not lunar:
        return {}
    out: dict[str, Any] = {}
    geo = lunar.get("geocentric_frame")
    if isinstance(geo, dict):
        pruned_geo = _prune_body(geo, LUNAR_GEO_ORDER)
        if pruned_geo:
            out["geocentric_frame"] = pruned_geo
    helio = lunar.get("heliocentric_frame")
    if isinstance(helio, dict):
        pruned_helio = _prune_body(helio, LUNAR_HELIO_ORDER)
        if pruned_helio:
            out["heliocentric_frame"] = pruned_helio
    return out


def build_astrology_platform(astronomy: dict[str, Any]) -> dict[str, Any]:
    """Interpretive curation — pruned astronomy platform (no screening UI)."""
    return {
        "platform": "astrology",
        "phase": "17I.B",
        "mayan_atomic": _prune_mayan_atomic(astronomy.get("mayan_atomic")),
        "heliocentric": _prune_bodies(astronomy.get("heliocentric"), HELIO_BODY_ORDER),
        "geocentric": _prune_bodies(astronomy.get("geocentric"), GEO_BODY_ORDER),
        "lunar": _prune_lunar(astronomy.get("lunar")),
        "aspects": astronomy.get("aspects") or {"relationships": [], "exact_now": []},
        "earth_orientation": _prune_earth_orientation(astronomy.get("earth_orientation")),
        "section_defaults": dict(astronomy.get("section_defaults") or {}),
    }
