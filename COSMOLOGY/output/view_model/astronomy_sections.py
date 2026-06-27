"""
Astronomy platform curation — concept-based projection from derived metrics.

No new calculations; reorganizes existing derived fields for observational UX.
"""

from __future__ import annotations

import math
from typing import Any

from COSMOLOGY.output.derived.types import DerivedMetrics
from COSMOLOGY.output.view_model.ast_oracle_time import resolve_ast_oracle_calendar
from COSMOLOGY.output.view_model.sidereal_frames import build_sidereal_reference_frames

HELIO_BODIES: tuple[str, ...] = (
    "mercury",
    "venus",
    "earth",
    "mars",
    "jupiter",
    "saturn",
    "uranus",
    "neptune",
)

GEO_BODIES: tuple[str, ...] = (
    "sun",
    "mercury",
    "venus",
    "mars",
    "jupiter",
    "saturn",
    "uranus",
    "neptune",
)

HELIO_BODY_ORDER: tuple[str, ...] = (
    "coordinates",
    "ecliptic_rates",
    "orbital_state",
    "distance",
    "distance_rates",
    "position",
    "velocity",
)

GEO_BODY_ORDER: tuple[str, ...] = (
    "apparent_coordinates",
    "apparent_motion",
    "motion_state",
    "distance",
    "distance_rates",
    "position",
    "velocity",
)

LUNAR_GEO_ORDER: tuple[str, ...] = (
    "phase_illumination",
    "coordinates",
    "orbital_nodes",
    "lunar_orbital_motion",
    "orbital_state",
    "distance",
    "distance_rates",
    "position",
    "velocity",
)

LUNAR_HELIO_ORDER: tuple[str, ...] = (
    "coordinates",
    "distance",
    "distance_rates",
    "position",
    "velocity",
    "ecliptic_rates",
)

EARTH_ORIENTATION_ORDER: tuple[str, ...] = (
    "obliquity",
    "nutation",
    "precession",
    "iau_precession_angles",
    "sidereal_reference_frames",
)

_ORBITAL_SUN_FLAGS: tuple[str, ...] = (
    "approaching_sun",
    "receding_from_sun",
    "perihelion_candidate",
    "aphelion_candidate",
)

_ORBITAL_EARTH_FLAGS: tuple[str, ...] = (
    "approaching_earth",
    "receding_from_earth",
    "perigee_candidate",
    "apogee_candidate",
)

_RATE_KEY_MAP: tuple[tuple[str, str], ...] = (
    ("longitude_rate_deg_per_day", "longitude_deg_per_day"),
    ("longitude_rate_arcsec_per_hour", "longitude_arcsec_per_hour"),
    ("latitude_rate_deg_per_day", "latitude_deg_per_day"),
    ("latitude_rate_arcsec_per_hour", "latitude_arcsec_per_hour"),
)


def _pick(d: dict[str, Any], keys: tuple[str, ...]) -> dict[str, Any]:
    return {k: d[k] for k in keys if k in d and d[k] is not None}


def _order_dict(d: dict[str, Any], order: tuple[str, ...]) -> dict[str, Any]:
    ordered: dict[str, Any] = {}
    for key in order:
        if key in d and d[key] is not None and d[key] != {}:
            ordered[key] = d[key]
    for key, val in d.items():
        if key not in ordered and val is not None and val != {}:
            ordered[key] = val
    return ordered


def _position_block(pos: dict[str, Any] | None) -> dict[str, Any] | None:
    if not pos:
        return None
    au = _pick(pos, ("x", "y", "z"))
    km = _pick(pos, ("x_km", "y_km", "z_km"))
    block: dict[str, Any] = {}
    if au:
        block["au"] = au
    if km:
        block["km"] = km
    return block or None


def _coordinates_block(body: dict[str, Any]) -> dict[str, Any] | None:
    block: dict[str, Any] = {}
    ecliptic = _pick(body, ("ecliptic_longitude_deg", "ecliptic_latitude_deg"))
    if ecliptic:
        block["ecliptic"] = ecliptic
    equatorial = _pick(body, ("ra_deg", "dec_deg"))
    if equatorial:
        block["equatorial"] = equatorial
    return block or None


def _distance_rates_from_orb(orb: dict[str, Any]) -> dict[str, Any] | None:
    rates: dict[str, Any] = {}
    if orb.get("distance_rate_km_per_day") is not None:
        rates["km_per_day"] = orb["distance_rate_km_per_day"]
    if orb.get("distance_rate_km_per_s") is not None:
        rates["km_per_s"] = orb["distance_rate_km_per_s"]
    return rates or None


def _ecliptic_rates_from_orb(orb: dict[str, Any]) -> dict[str, Any] | None:
    rates: dict[str, Any] = {}
    if orb.get("longitude_rate_deg_per_day") is not None:
        rates["longitude_deg_per_day"] = orb["longitude_rate_deg_per_day"]
    if orb.get("longitude_rate_arcsec_per_hour") is not None:
        rates["longitude_arcsec_per_hour"] = orb["longitude_rate_arcsec_per_hour"]
    if orb.get("latitude_rate_deg_per_day") is not None:
        rates["latitude_deg_per_day"] = orb["latitude_rate_deg_per_day"]
    if orb.get("latitude_rate_arcsec_per_hour") is not None:
        rates["latitude_arcsec_per_hour"] = orb["latitude_rate_arcsec_per_hour"]
    return rates or None


def _rates_from_geo_dict(rates: dict[str, Any]) -> tuple[dict[str, Any] | None, dict[str, Any] | None]:
    distance_rates: dict[str, Any] = {}
    if rates.get("distance_rate_km_per_day") is not None:
        distance_rates["km_per_day"] = rates["distance_rate_km_per_day"]
    if rates.get("distance_rate_km_per_s") is not None:
        distance_rates["km_per_s"] = rates["distance_rate_km_per_s"]

    angular_rates: dict[str, Any] = {}
    for src, dst in _RATE_KEY_MAP:
        if rates.get(src) is not None:
            angular_rates[dst] = rates[src]

    return (
        distance_rates or None,
        angular_rates or None,
    )


def _velocity_block(body: dict[str, Any]) -> dict[str, Any] | None:
    velocity: dict[str, Any] = _pick(
        body, ("velocity_km_per_s", "velocity_km_per_day", "speed_au_per_day")
    )
    vel_au = body.get("velocity_au_per_day")
    if isinstance(vel_au, dict):
        comps_au = _pick(vel_au, ("x", "y", "z"))
        comps_km_s = _pick(vel_au, ("vx_km_per_s", "vy_km_per_s", "vz_km_per_s"))
        comps_km_d = _pick(vel_au, ("vx_km_per_day", "vy_km_per_day", "vz_km_per_day"))
        if comps_au:
            velocity["components_au_per_day"] = comps_au
        if comps_km_s:
            velocity["components_km_per_s"] = comps_km_s
        if comps_km_d:
            velocity["components_km_per_day"] = comps_km_d
    return velocity or None


def _orbital_for_body(name: str, orbital: dict[str, Any]) -> dict[str, Any] | None:
    if name in ("earth", "moon") and name in orbital:
        return orbital[name]
    planets = orbital.get("planets")
    if isinstance(planets, dict) and name in planets:
        return planets[name]
    return None


def _build_helio_body(
    name: str,
    helio: dict[str, Any],
    orbital: dict[str, Any],
    motion: dict[str, dict[str, Any]],
) -> dict[str, Any]:
    raw: dict[str, Any] = {}

    coordinates = _coordinates_block(helio)
    if coordinates:
        raw["coordinates"] = coordinates

    orb = _orbital_for_body(name, orbital)
    if orb:
        ecliptic_rates = _ecliptic_rates_from_orb(orb)
        if ecliptic_rates:
            raw["ecliptic_rates"] = ecliptic_rates

        flags = _pick(orb, _ORBITAL_SUN_FLAGS)
        if flags:
            raw["orbital_state"] = flags

        distance_rates = _distance_rates_from_orb(orb)
        if distance_rates:
            raw["distance_rates"] = distance_rates

    planet_motion = motion.get(name)
    if planet_motion:
        if "ecliptic_rates" not in raw:
            raw["ecliptic_rates"] = {}
        if planet_motion.get("heliocentric_longitude_rate_deg_per_day") is not None:
            raw["ecliptic_rates"]["longitude_deg_per_day"] = planet_motion[
                "heliocentric_longitude_rate_deg_per_day"
            ]
        if planet_motion.get("heliocentric_longitude_rate_arcsec_per_hour") is not None:
            raw["ecliptic_rates"]["longitude_arcsec_per_hour"] = planet_motion[
                "heliocentric_longitude_rate_arcsec_per_hour"
            ]
        if "distance_rates" not in raw:
            dr: dict[str, Any] = {}
            if planet_motion.get("distance_rate_km_per_day") is not None:
                dr["km_per_day"] = planet_motion["distance_rate_km_per_day"]
            if planet_motion.get("distance_rate_km_per_s") is not None:
                dr["km_per_s"] = planet_motion["distance_rate_km_per_s"]
            if dr:
                raw["distance_rates"] = dr

    distance = _pick(helio, ("distance_au", "distance_km", "distance_million_km"))
    if distance:
        raw["distance"] = distance

    position = _position_block(helio.get("position_au"))
    if position:
        raw["position"] = position

    velocity = _velocity_block(helio)
    if velocity:
        raw["velocity"] = velocity

    return _order_dict(raw, HELIO_BODY_ORDER)


def _build_geo_body(geo: dict[str, Any]) -> dict[str, Any]:
    raw: dict[str, Any] = {}

    apparent_coordinates = _coordinates_block(geo)
    if apparent_coordinates:
        raw["apparent_coordinates"] = apparent_coordinates

    rates = geo.get("rates", {})
    if isinstance(rates, dict):
        distance_rates, angular_rates = _rates_from_geo_dict(rates)
        if angular_rates:
            raw["apparent_motion"] = angular_rates
        if distance_rates:
            raw["distance_rates"] = distance_rates

    motion_state = _pick(geo, ("retrograde", "direct_motion", "station_candidate"))
    if motion_state:
        raw["motion_state"] = motion_state

    distance = _pick(geo, ("distance_au", "distance_km"))
    if distance:
        raw["distance"] = distance

    position = _position_block(geo.get("position_au"))
    if position:
        raw["position"] = position

    velocity = _velocity_block(geo)
    if velocity:
        raw["velocity"] = velocity

    return _order_dict(raw, GEO_BODY_ORDER)


def _build_lunar_module(derived: DerivedMetrics) -> dict[str, Any]:
    lunar = derived.lunar
    moon_geo = derived.geocentric_bodies.get("moon", {})
    moon_helio = derived.heliocentric_human.get("moon", {})
    moon_orbital = derived.orbital.get("moon", {})
    orbital = derived.orbital
    motion = derived.motion

    geo_frame: dict[str, Any] = {}

    phase = _pick(
        lunar,
        (
            "phase_angle_deg",
            "illumination_fraction",
            "illumination_percent",
            "elongation_deg",
            "moon_age_days_approx",
        ),
    )
    if phase:
        geo_frame["phase_illumination"] = phase

    coordinates = _coordinates_block(moon_geo)
    if coordinates:
        geo_frame["coordinates"] = coordinates

    orbital_nodes = _pick(lunar, ("ascending_node_deg", "descending_node_deg"))
    if orbital_nodes:
        geo_frame["orbital_nodes"] = orbital_nodes

    if isinstance(moon_geo.get("rates"), dict):
        _, angular = _rates_from_geo_dict(moon_geo["rates"])
        if angular:
            geo_frame["lunar_orbital_motion"] = angular

    orbital_state = _pick(moon_orbital, _ORBITAL_EARTH_FLAGS)
    lunar_flags = _pick(lunar, ("perigee_candidate", "apogee_candidate"))
    if lunar_flags:
        orbital_state = {**orbital_state, **lunar_flags}
    if orbital_state:
        geo_frame["orbital_state"] = orbital_state

    distance = _pick(
        lunar,
        ("distance_au", "distance_km", "distance_million_km"),
    )
    if not distance:
        distance = _pick(moon_geo, ("distance_au", "distance_km", "distance_million_km"))
    if distance:
        geo_frame["distance"] = distance

    distance_rates: dict[str, Any] = {}
    if lunar.get("distance_rate_km_per_day") is not None:
        distance_rates["km_per_day"] = lunar["distance_rate_km_per_day"]
    if lunar.get("distance_rate_km_per_s") is not None:
        distance_rates["km_per_s"] = lunar["distance_rate_km_per_s"]
    if not distance_rates and isinstance(moon_geo.get("rates"), dict):
        dr, _ = _rates_from_geo_dict(moon_geo["rates"])
        if dr:
            distance_rates = dr
    if distance_rates:
        geo_frame["distance_rates"] = distance_rates

    position = _position_block(moon_geo.get("position_au"))
    if position:
        geo_frame["position"] = position

    velocity = _velocity_block(moon_geo)
    if velocity:
        geo_frame["velocity"] = velocity

    helio_frame: dict[str, Any] = {}
    if moon_helio:
        helio_coords = _coordinates_block(moon_helio)
        if helio_coords:
            helio_frame["coordinates"] = helio_coords

        helio_distance = _pick(
            moon_helio, ("distance_au", "distance_km", "distance_million_km")
        )
        if helio_distance:
            helio_frame["distance"] = helio_distance

        orb = moon_orbital or _orbital_for_body("moon", orbital)
        if orb:
            helio_dr = _distance_rates_from_orb(orb)
            if helio_dr:
                helio_frame["distance_rates"] = helio_dr

        helio_position = _position_block(moon_helio.get("position_au"))
        if helio_position:
            helio_frame["position"] = helio_position

        helio_velocity = _velocity_block(moon_helio)
        if helio_velocity:
            helio_frame["velocity"] = helio_velocity

        helio_rates = _ecliptic_rates_from_orb(orb) if orb else None
        moon_motion = motion.get("moon")
        if moon_motion:
            if not helio_rates:
                helio_rates = {}
            if moon_motion.get("heliocentric_longitude_rate_deg_per_day") is not None:
                helio_rates["longitude_deg_per_day"] = moon_motion[
                    "heliocentric_longitude_rate_deg_per_day"
                ]
            if moon_motion.get("heliocentric_longitude_rate_arcsec_per_hour") is not None:
                helio_rates["longitude_arcsec_per_hour"] = moon_motion[
                    "heliocentric_longitude_rate_arcsec_per_hour"
                ]
        if helio_rates:
            helio_frame["ecliptic_rates"] = helio_rates

    return {
        "geocentric_frame": _order_dict(geo_frame, LUNAR_GEO_ORDER),
        "heliocentric_frame": _order_dict(helio_frame, LUNAR_HELIO_ORDER),
    }


def _build_earth_orientation(orientation: dict[str, Any]) -> dict[str, Any]:
    raw: dict[str, Any] = {}

    obliquity = _pick(orientation, ("obliquity_mean_deg", "obliquity_true_deg"))
    if obliquity:
        raw["obliquity"] = obliquity

    nutation = _pick(orientation, ("nutation_longitude_deg", "nutation_obliquity_deg"))
    if nutation:
        raw["nutation"] = nutation

    precession: dict[str, Any] = {}
    if orientation.get("precession_since_j2000_deg") is not None:
        precession["since_j2000_deg"] = orientation["precession_since_j2000_deg"]
    mayan_rad = orientation.get("precession_since_mayan_epoch_rad")
    if mayan_rad is not None:
        precession["since_mayan_epoch_rad"] = mayan_rad
        precession["since_mayan_epoch_deg"] = math.degrees(float(mayan_rad))
    if precession:
        raw["precession"] = precession

    angles = orientation.get("precession_angles_arcsec")
    if isinstance(angles, dict):
        iau: dict[str, Any] = {}
        for src, dst in (
            ("zeta", "zeta_arcsec"),
            ("z", "z_arcsec"),
            ("theta", "theta_arcsec"),
        ):
            if angles.get(src) is not None:
                iau[dst] = angles[src]
        if iau:
            raw["iau_precession_angles"] = iau

    precession_deg = orientation.get("precession_since_j2000_deg")
    sidereal = build_sidereal_reference_frames(
        float(precession_deg) if precession_deg is not None else None
    )
    if sidereal:
        raw["sidereal_reference_frames"] = sidereal

    return _order_dict(raw, EARTH_ORIENTATION_ORDER)


def _aspect_closeness(orb_deg: float) -> str:
    if orb_deg < 3.0:
        return "tight"
    if orb_deg < 8.0:
        return "moderate"
    return "loose"


def _project_pair_aspects(pair_aspects: list[dict[str, Any]]) -> list[dict[str, Any]]:
    projected: list[dict[str, Any]] = []
    for pair in pair_aspects:
        sep = float(pair["separation_deg"])
        orb = float(pair["orb_deg"])
        projected.append(
            {
                "body_a": pair["body_a"],
                "body_b": pair["body_b"],
                "type": pair["nearest_aspect"],
                "separation_deg": sep,
                "separation": f"{sep:.2f}°",
                "orb_deg": orb,
                "closeness": _aspect_closeness(orb),
                "exact": pair["exact"],
                "applying": pair.get("applying"),
                "separating": pair.get("separating"),
            }
        )
    return projected


def _project_exact_aspects(aspects: list[dict[str, Any]]) -> list[dict[str, Any]]:
    exact: list[dict[str, Any]] = []
    for aspect in aspects:
        if not aspect.get("exact"):
            continue
        orb = float(aspect["orb_deg"])
        exact.append(
            {
                "body_a": aspect["body_a"],
                "body_b": aspect["body_b"],
                "type": aspect["aspect"],
                "separation_deg": float(aspect["separation_deg"]),
                "separation": f"{float(aspect['separation_deg']):.2f}°",
                "orb_deg": orb,
                "closeness": _aspect_closeness(orb),
                "exact": True,
                "applying": aspect.get("applying"),
                "separating": aspect.get("separating"),
            }
        )
    return exact


def build_astronomy_platform(
    *,
    time_scales: dict[str, Any],
    julian_date: float,
    tt_seconds_since_j2000: float,
    ast_mayan_atomic_s: float,
    orientation: dict[str, Any],
    derived: DerivedMetrics,
) -> dict[str, Any]:
    """Curated scientific view — concept-grouped, no diagnostics."""
    orbital = derived.orbital
    motion = derived.motion

    heliocentric_bodies = {
        name: _build_helio_body(
            name,
            derived.heliocentric_human[name],
            orbital,
            motion,
        )
        for name in HELIO_BODIES
        if name in derived.heliocentric_human
    }

    geocentric_bodies = {
        name: _build_geo_body(derived.geocentric_bodies[name])
        for name in GEO_BODIES
        if name in derived.geocentric_bodies
    }

    lunar = _build_lunar_module(derived)
    earth_orientation = _build_earth_orientation(orientation)
    ast_calendar = resolve_ast_oracle_calendar(ast_mayan_atomic_s)

    return {
        "platform": "astronomy",
        "phase": "17H.D.4",
        "mayan_atomic": {
            "ast_mayan_atomic_s": ast_mayan_atomic_s,
            "ast_oracle_calendar": ast_calendar.to_dict() if ast_calendar else None,
            "utc_iso": time_scales.get("utc_iso"),
            "julian_date": julian_date,
            "tt_seconds_since_j2000": tt_seconds_since_j2000,
        },
        "heliocentric": {"bodies": heliocentric_bodies},
        "geocentric": {"bodies": geocentric_bodies},
        "lunar": lunar,
        "aspects": {
            "relationships": _project_pair_aspects(derived.pair_aspects),
            "exact_now": _project_exact_aspects(derived.aspects),
        },
        "earth_orientation": earth_orientation,
        "section_defaults": {},
    }
