"""
Pure derived-metric transforms.

MUST NOT import CosmicEngine, ephemeris, astronomy, orientation, time, or CALENDAR.
"""

from __future__ import annotations

import itertools
import math
from dataclasses import asdict
from typing import Any

from COSMOLOGY.output.direct.types import BodyDirectMetrics, DirectMetrics
from COSMOLOGY.output.derived.human_units import (
    build_heliocentric_human,
    enrich_geocentric_bodies,
    enrich_lunar_dict,
    enrich_motion,
    enrich_orbital,
)
from COSMOLOGY.output.derived.types import DerivedMetrics
from COSMOLOGY.utils.math import normalize_degrees, normalize_signed_degrees, rad_to_deg
from COSMOLOGY.utils.vectors import (
    Vector3,
    cartesian_to_ra_dec,
    cartesian_to_spherical,
    ecliptic_to_equatorial,
)

SYNODIC_MONTH_DAYS = 29.530588
PROJECTION_DT_DAYS = 1.0
ASPECT_ANGLES: tuple[tuple[str, float], ...] = (
    ("conjunction", 0.0),
    ("sextile", 60.0),
    ("square", 90.0),
    ("trine", 120.0),
    ("opposition", 180.0),
)
OBSERVATORY_BODIES: tuple[str, ...] = (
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
PLANET_NAMES: tuple[str, ...] = (
    "mercury",
    "venus",
    "mars",
    "jupiter",
    "saturn",
    "uranus",
    "neptune",
)


def _vec3(d: dict[str, float]) -> Vector3:
    return Vector3(d["x"], d["y"], d["z"])


def _body_by_name(direct: DirectMetrics, name: str) -> BodyDirectMetrics:
    if name == "sun":
        return direct.sun
    if name == "moon":
        return direct.moon
    if name == "earth":
        return direct.earth
    return direct.planets[name]


def _signed_elongation(lon_a: float, lon_b: float) -> float:
    return normalize_signed_degrees(lon_b - lon_a)


def _minor_arc_separation(lon_a: float, lon_b: float) -> float:
    delta = abs(_signed_elongation(lon_a, lon_b))
    return min(delta, 360.0 - delta)


def _circular_residual(current: float, target: float) -> float:
    return normalize_signed_degrees(target - normalize_degrees(current))


def _heliocentric_longitude_rate_deg_per_day(
    x: float, y: float, vx: float, vy: float
) -> float | None:
    r2 = x * x + y * y
    if r2 <= 0.0:
        return None
    return math.degrees((x * vy - y * vx) / r2)


def _ecliptic_rates_from_cartesian(
    pos: Vector3, vel: Vector3
) -> dict[str, float | None]:
    x, y, z = pos.x, pos.y, pos.z
    vx, vy, vz = vel.x, vel.y, vel.z
    r = pos.magnitude()
    rho2 = x * x + y * y
    lon_rate = (
        math.degrees((x * vy - y * vx) / rho2) if rho2 > 0.0 else None
    )
    dist_rate = pos.dot(vel) / r if r > 0.0 else None
    lat_rate: float | None = None
    if r > 0.0 and rho2 > 0.0:
        rho = math.sqrt(rho2)
        drho_dt = (x * vx + y * vy) / rho
        lat_rate = math.degrees(
            (vz * rho - z * drho_dt) / (r * r)
        )
    return {
        "longitude_rate_deg_per_day": lon_rate,
        "latitude_rate_deg_per_day": lat_rate,
        "distance_rate_au_per_day": dist_rate,
    }


def _distance_rate_au_per_day(body: BodyDirectMetrics) -> float | None:
    if body.velocity_au_per_day is None:
        return None
    return _ecliptic_rates_from_cartesian(
        _vec3(body.position_au), _vec3(body.velocity_au_per_day)
    )["distance_rate_au_per_day"]


def _body_rates(body: BodyDirectMetrics) -> dict[str, float | None]:
    if body.velocity_au_per_day is None:
        return {
            "longitude_rate_deg_per_day": None,
            "latitude_rate_deg_per_day": None,
            "distance_rate_au_per_day": None,
        }
    return _ecliptic_rates_from_cartesian(
        _vec3(body.position_au), _vec3(body.velocity_au_per_day)
    )


def _longitude_for_body(
    direct: DirectMetrics, derived_geo: dict[str, dict[str, Any]], name: str
) -> float:
    if name in derived_geo:
        return float(derived_geo[name]["ecliptic_longitude_deg"])
    return _body_by_name(direct, name).ecliptic_longitude_deg


def _rate_for_body(
    derived_geo: dict[str, dict[str, Any]], name: str
) -> float | None:
    rates = derived_geo.get(name, {}).get("rates", {})
    return rates.get("longitude_rate_deg_per_day")


def _derive_geocentric_bodies(direct: DirectMetrics) -> dict[str, dict[str, Any]]:
    earth_pos = _vec3(direct.earth.position_au)
    earth_vel = (
        _vec3(direct.earth.velocity_au_per_day)
        if direct.earth.velocity_au_per_day
        else None
    )
    obliquity_rad = math.radians(float(direct.orientation["obliquity_true_deg"]))
    out: dict[str, dict[str, Any]] = {}

    def _attach_equatorial(entry: dict[str, Any], position: Vector3) -> None:
        ra_deg, dec_deg = cartesian_to_ra_dec(
            ecliptic_to_equatorial(position, obliquity_rad)
        )
        entry["ra_deg"] = ra_deg
        entry["dec_deg"] = dec_deg

    for name in ("sun", "moon"):
        body = _body_by_name(direct, name)
        rates = _body_rates(body)
        lon = body.ecliptic_longitude_deg
        entry = {
            "ecliptic_longitude_deg": lon,
            "ecliptic_latitude_deg": body.ecliptic_latitude_deg,
            "distance_au": body.distance_au,
            "position_au": body.position_au,
            "velocity_au_per_day": body.velocity_au_per_day,
            "speed_au_per_day": body.speed_au_per_day,
            "frame": body.frame,
            "center": body.center,
            "source": body.ephemeris_source,
            "rates": rates,
            "separation_from_sun_deg": None if name == "sun" else _minor_arc_separation(
                lon, direct.sun.ecliptic_longitude_deg
            ),
            "separation_from_moon_deg": None if name == "moon" else _minor_arc_separation(
                lon, direct.moon.ecliptic_longitude_deg
            ),
            "direct_motion": (
                rates["longitude_rate_deg_per_day"] > 0.0
                if rates["longitude_rate_deg_per_day"] is not None
                else None
            ),
            "retrograde": (
                rates["longitude_rate_deg_per_day"] < 0.0
                if rates["longitude_rate_deg_per_day"] is not None
                else None
            ),
            "station_candidate": (
                abs(rates["longitude_rate_deg_per_day"]) < 0.01
                if rates["longitude_rate_deg_per_day"] is not None
                else None
            ),
            "method": "engine_geocentric",
        }
        _attach_equatorial(entry, _vec3(body.position_au))
        out[name] = entry

    for name, planet in direct.planets.items():
        pos = _vec3(planet.position_au)
        geo = pos - earth_pos
        r = geo.magnitude()
        lon = normalize_degrees(math.degrees(math.atan2(geo.y, geo.x)))
        lat = (
            math.degrees(math.asin(max(-1.0, min(1.0, geo.z / r))))
            if r > 0.0
            else 0.0
        )
        vel_geo = None
        speed = None
        rates = {
            "longitude_rate_deg_per_day": None,
            "latitude_rate_deg_per_day": None,
            "distance_rate_au_per_day": None,
        }
        if planet.velocity_au_per_day and earth_vel is not None:
            v = _vec3(planet.velocity_au_per_day) - earth_vel
            vel_geo = v.as_dict()
            speed = v.magnitude()
            rates = _ecliptic_rates_from_cartesian(geo, v)
        lon_rate = rates["longitude_rate_deg_per_day"]
        entry = {
            "ecliptic_longitude_deg": lon,
            "ecliptic_latitude_deg": lat,
            "distance_au": r,
            "position_au": geo.as_dict(),
            "velocity_au_per_day": vel_geo,
            "speed_au_per_day": speed,
            "frame": "ECLIPTIC_J2000",
            "center": "geocentric",
            "source": planet.ephemeris_source,
            "rates": rates,
            "separation_from_sun_deg": _minor_arc_separation(
                lon, direct.sun.ecliptic_longitude_deg
            ),
            "separation_from_moon_deg": _minor_arc_separation(
                lon, direct.moon.ecliptic_longitude_deg
            ),
            "direct_motion": lon_rate > 0.0 if lon_rate is not None else None,
            "retrograde": lon_rate < 0.0 if lon_rate is not None else None,
            "station_candidate": abs(lon_rate) < 0.01 if lon_rate is not None else None,
            "method": "heliocentric_vector_difference",
        }
        _attach_equatorial(entry, geo)
        out[name] = entry

    return out


def _derive_motion(
    direct: DirectMetrics, geocentric: dict[str, dict[str, Any]]
) -> dict[str, dict[str, Any]]:
    motion: dict[str, dict[str, Any]] = {}
    for name in PLANET_NAMES:
        planet = direct.planets[name]
        vel = planet.velocity_au_per_day
        if vel is None:
            continue
        pos = planet.position_au
        rates = _body_rates(planet)
        lon_rate = rates["longitude_rate_deg_per_day"]
        if lon_rate is None:
            continue
        dist_rate = rates["distance_rate_au_per_day"]
        geo = geocentric.get(name, {})
        motion[name] = {
            "heliocentric_longitude_rate_deg_per_day": lon_rate,
            "heliocentric_latitude_rate_deg_per_day": rates["latitude_rate_deg_per_day"],
            "heliocentric_distance_rate_au_per_day": dist_rate,
            "geocentric_longitude_rate_deg_per_day": geo.get("rates", {}).get(
                "longitude_rate_deg_per_day"
            ),
            "retrograde": lon_rate < 0.0,
            "direct_motion": lon_rate > 0.0,
            "station_candidate": abs(lon_rate) < 0.01,
            "approaching": dist_rate is not None and dist_rate < 0.0,
            "receding": dist_rate is not None and dist_rate > 0.0,
        }
    return motion


def _derive_lunar(direct: DirectMetrics, geocentric: dict[str, dict[str, Any]]) -> dict[str, Any]:
    phase = normalize_degrees(direct.lunar_phase_deg)
    phase_rad = math.radians(phase)
    illumination = (1.0 - math.cos(phase_rad)) / 2.0
    mean_d = direct.lunar_pipeline.get("mean_elongation_deg")
    moon_age_days = None
    if mean_d is not None:
        moon_age_days = (float(mean_d) / 360.0) * SYNODIC_MONTH_DAYS
    waxing = 0.0 < phase < 180.0
    waning = 180.0 < phase < 360.0
    moon_geo = geocentric.get("moon", {})
    moon_rates = moon_geo.get("rates", {})
    dist_rate = moon_rates.get("distance_rate_au_per_day")
    return {
        "phase_angle_deg": phase,
        "illumination_fraction": illumination,
        "illumination_percent": illumination * 100.0,
        "phase_fraction": phase / 360.0,
        "elongation_deg": phase,
        "waxing": waxing,
        "waning": waning,
        "moon_age_days_approx": moon_age_days,
        "synodic_month_days": SYNODIC_MONTH_DAYS,
        "ascending_node_deg": direct.lunar_nodes["ascending_deg"],
        "descending_node_deg": direct.lunar_nodes["descending_deg"],
        "velocity_au_per_day": direct.moon.velocity_au_per_day,
        "speed_au_per_day": direct.moon.speed_au_per_day,
        "distance_au": direct.moon.distance_au,
        "distance_rate_au_per_day": dist_rate,
        "perigee_candidate": dist_rate is not None and abs(dist_rate) < 1e-8,
        "apogee_candidate": dist_rate is not None and abs(dist_rate) < 1e-8,
        "pipeline": direct.lunar_pipeline,
    }


def _is_applying(
    lon_a: float,
    lon_b: float,
    rate_a: float | None,
    rate_b: float | None,
    target: float,
) -> bool | None:
    if rate_a is None or rate_b is None:
        return None
    elong = _signed_elongation(lon_a, lon_b)
    orb_now = abs(_circular_residual(elong, target))
    lon_a_f = normalize_degrees(lon_a + rate_a * PROJECTION_DT_DAYS)
    lon_b_f = normalize_degrees(lon_b + rate_b * PROJECTION_DT_DAYS)
    elong_f = _signed_elongation(lon_a_f, lon_b_f)
    orb_f = abs(_circular_residual(elong_f, target))
    return orb_f < orb_now


def _nearest_major_aspect(elong: float) -> dict[str, Any]:
    best: dict[str, Any] | None = None
    for aspect_name, target in ASPECT_ANGLES:
        residual = _circular_residual(elong, target)
        orb = abs(residual)
        if best is None or orb < best["orb_deg"]:
            best = {
                "aspect": aspect_name,
                "target_angle_deg": target,
                "residual_deg": residual,
                "orb_deg": orb,
            }
    assert best is not None
    return best


def _derive_pair_aspects(
    direct: DirectMetrics, geocentric: dict[str, dict[str, Any]]
) -> list[dict[str, Any]]:
    pairs: list[dict[str, Any]] = []
    for body_a, body_b in itertools.combinations(OBSERVATORY_BODIES, 2):
        lon_a = _longitude_for_body(direct, geocentric, body_a)
        lon_b = _longitude_for_body(direct, geocentric, body_b)
        elong = _signed_elongation(lon_a, lon_b)
        sep = _minor_arc_separation(lon_a, lon_b)
        nearest = _nearest_major_aspect(elong)
        rate_a = _rate_for_body(geocentric, body_a)
        rate_b = _rate_for_body(geocentric, body_b)
        applying = _is_applying(
            lon_a, lon_b, rate_a, rate_b, nearest["target_angle_deg"]
        )
        pairs.append(
            {
                "body_a": body_a,
                "body_b": body_b,
                "separation_deg": sep,
                "signed_elongation_deg": elong,
                "nearest_aspect": nearest["aspect"],
                "nearest_target_deg": nearest["target_angle_deg"],
                "orb_deg": nearest["orb_deg"],
                "residual_deg": nearest["residual_deg"],
                "exact": nearest["orb_deg"] < 1.0,
                "applying": applying,
                "separating": (not applying) if applying is not None else None,
            }
        )
    return pairs


def _derive_aspects_all_targets(
    direct: DirectMetrics, geocentric: dict[str, dict[str, Any]]
) -> list[dict[str, Any]]:
    aspects: list[dict[str, Any]] = []
    for body_a, body_b in itertools.combinations(OBSERVATORY_BODIES, 2):
        lon_a = _longitude_for_body(direct, geocentric, body_a)
        lon_b = _longitude_for_body(direct, geocentric, body_b)
        elong = _signed_elongation(lon_a, lon_b)
        sep = _minor_arc_separation(lon_a, lon_b)
        rate_a = _rate_for_body(geocentric, body_a)
        rate_b = _rate_for_body(geocentric, body_b)
        for aspect_name, target in ASPECT_ANGLES:
            residual = _circular_residual(elong, target)
            applying = _is_applying(lon_a, lon_b, rate_a, rate_b, target)
            aspects.append(
                {
                    "body_a": body_a,
                    "body_b": body_b,
                    "aspect": aspect_name,
                    "target_angle_deg": target,
                    "elongation_deg": elong,
                    "separation_deg": sep,
                    "residual_deg": residual,
                    "orb_deg": abs(residual),
                    "exact": abs(residual) < 1.0,
                    "applying": applying,
                    "separating": (not applying) if applying is not None else None,
                }
            )
    return aspects


def _derive_separations(
    direct: DirectMetrics, geocentric: dict[str, dict[str, Any]]
) -> list[dict[str, Any]]:
    out: list[dict[str, Any]] = []
    for body_a, body_b in itertools.combinations(OBSERVATORY_BODIES, 2):
        lon_a = _longitude_for_body(direct, geocentric, body_a)
        lon_b = _longitude_for_body(direct, geocentric, body_b)
        out.append(
            {
                "body_a": body_a,
                "body_b": body_b,
                "separation_deg": _minor_arc_separation(lon_a, lon_b),
                "signed_elongation_deg": _signed_elongation(lon_a, lon_b),
            }
        )
    return out


def _derive_orbital(direct: DirectMetrics) -> dict[str, Any]:
    earth_rates = _body_rates(direct.earth)
    earth_dist_rate = earth_rates["distance_rate_au_per_day"]
    moon_rates = _body_rates(direct.moon)
    moon_dist_rate = moon_rates["distance_rate_au_per_day"]
    planets: dict[str, Any] = {}
    for name in PLANET_NAMES:
        body = direct.planets[name]
        rates = _body_rates(body)
        dist_rate = rates["distance_rate_au_per_day"]
        planets[name] = {
            "distance_au": body.distance_au,
            "distance_rate_au_per_day": dist_rate,
            "approaching_sun": dist_rate is not None and dist_rate < 0.0,
            "receding_from_sun": dist_rate is not None and dist_rate > 0.0,
            "perihelion_candidate": dist_rate is not None and abs(dist_rate) < 1e-6,
            "aphelion_candidate": dist_rate is not None and abs(dist_rate) < 1e-6,
        }
    return {
        "earth": {
            "distance_au": direct.earth.distance_au,
            "distance_rate_au_per_day": earth_dist_rate,
            "longitude_rate_deg_per_day": earth_rates["longitude_rate_deg_per_day"],
            "approaching_sun": earth_dist_rate is not None and earth_dist_rate < 0.0,
            "receding_from_sun": earth_dist_rate is not None and earth_dist_rate > 0.0,
            "perihelion_candidate": earth_dist_rate is not None and abs(earth_dist_rate) < 1e-6,
            "aphelion_candidate": earth_dist_rate is not None and abs(earth_dist_rate) < 1e-6,
        },
        "moon": {
            "distance_au": direct.moon.distance_au,
            "distance_rate_au_per_day": moon_dist_rate,
            "approaching_earth": moon_dist_rate is not None and moon_dist_rate < 0.0,
            "receding_from_earth": moon_dist_rate is not None and moon_dist_rate > 0.0,
            "perigee_candidate": moon_dist_rate is not None and abs(moon_dist_rate) < 1e-8,
            "apogee_candidate": moon_dist_rate is not None and abs(moon_dist_rate) < 1e-8,
        },
        "planets": planets,
    }


def _derive_screening(direct: DirectMetrics) -> dict[str, Any]:
    phase = normalize_degrees(direct.lunar_phase_deg)
    moon_lat = abs(direct.moon.ecliptic_latitude_deg)
    asc = direct.lunar_nodes["ascending_deg"]
    desc = direct.lunar_nodes["descending_deg"]
    moon_lon = direct.moon.ecliptic_longitude_deg
    node_orb_asc = abs(_circular_residual(moon_lon, asc))
    node_orb_desc = abs(_circular_residual(moon_lon, desc))
    node_orb = min(node_orb_asc, node_orb_desc)
    sep_sm = _minor_arc_separation(
        direct.sun.ecliptic_longitude_deg, direct.moon.ecliptic_longitude_deg
    )
    new_moon = sep_sm < 10.0
    full_moon = abs(sep_sm - 180.0) < 10.0
    eclipse_lat_threshold_deg = 1.5
    return {
        "syzygy": {
            "new_moon_approx": new_moon,
            "full_moon_approx": full_moon,
            "phase_angle_deg": phase,
            "sun_moon_separation_deg": sep_sm,
        },
        "nodes": {
            "ascending_deg": asc,
            "descending_deg": desc,
            "moon_longitude_deg": moon_lon,
            "orb_to_ascending_node_deg": node_orb_asc,
            "orb_to_descending_node_deg": node_orb_desc,
            "orb_to_nearest_node_deg": node_orb,
        },
        "eclipse_screening": {
            "solar_eclipse_candidate": new_moon
            and moon_lat < eclipse_lat_threshold_deg
            and node_orb < 18.0,
            "lunar_eclipse_candidate": full_moon
            and moon_lat < eclipse_lat_threshold_deg
            and node_orb < 18.0,
            "moon_latitude_abs_deg": moon_lat,
            "moon_latitude_deg": direct.moon.ecliptic_latitude_deg,
            "note": "Approximate screening only — not precise eclipse prediction",
        },
    }


def _heliocentric_body_dicts(direct: DirectMetrics) -> dict[str, dict[str, Any]]:
    return {
        "sun": asdict(direct.sun),
        "earth": asdict(direct.earth),
        **{name: asdict(body) for name, body in direct.planets.items()},
    }


def _derive_heliocentric_moon_body(
    direct: DirectMetrics,
    geocentric: dict[str, dict[str, Any]],
) -> dict[str, Any]:
    """
    Heliocentric Moon from vector sum — no engine call.

    r_moon_heliocentric = r_earth_heliocentric + r_moon_geocentric
    v_moon_heliocentric = v_earth_heliocentric + v_moon_geocentric
    """
    earth = direct.earth
    moon_geo = geocentric["moon"]
    earth_pos = _vec3(earth.position_au)
    moon_geo_pos = _vec3(moon_geo["position_au"])
    pos_h = earth_pos + moon_geo_pos
    lon_rad, lat_rad, distance_au = cartesian_to_spherical(pos_h)
    ecliptic_longitude_deg = normalize_degrees(rad_to_deg(lon_rad))
    ecliptic_latitude_deg = rad_to_deg(lat_rad)

    obliquity_rad = math.radians(float(direct.orientation["obliquity_true_deg"]))
    ra_deg, dec_deg = cartesian_to_ra_dec(
        ecliptic_to_equatorial(pos_h, obliquity_rad)
    )

    velocity_au_per_day: dict[str, float] | None = None
    speed_au_per_day: float | None = None
    if earth.velocity_au_per_day and moon_geo.get("velocity_au_per_day"):
        vel_h = _vec3(earth.velocity_au_per_day) + _vec3(moon_geo["velocity_au_per_day"])
        velocity_au_per_day = vel_h.as_dict()
        speed_au_per_day = vel_h.magnitude()

    position_au = pos_h.as_dict()
    state_vector: dict[str, Any] = {
        "x_au": position_au["x"],
        "y_au": position_au["y"],
        "z_au": position_au["z"],
    }
    if velocity_au_per_day is not None:
        state_vector["vx_au_per_day"] = velocity_au_per_day["x"]
        state_vector["vy_au_per_day"] = velocity_au_per_day["y"]
        state_vector["vz_au_per_day"] = velocity_au_per_day["z"]

    source = direct.moon.ephemeris_source
    return {
        "name": "moon",
        "ecliptic_longitude_deg": ecliptic_longitude_deg,
        "ecliptic_latitude_deg": ecliptic_latitude_deg,
        "distance_au": distance_au,
        "position_au": position_au,
        "velocity_au_per_day": velocity_au_per_day,
        "speed_au_per_day": speed_au_per_day,
        "ra_deg": ra_deg,
        "dec_deg": dec_deg,
        "frame": earth.frame,
        "center": "heliocentric",
        "ephemeris_source": source,
        "source": source,
        "method": "earth_heliocentric_plus_moon_geocentric",
        "state_vector": state_vector,
    }


def build_derived_metrics(direct: DirectMetrics) -> DerivedMetrics:
    """Pure transform: DirectMetrics → DerivedMetrics."""
    geocentric = _derive_geocentric_bodies(direct)
    motion = _derive_motion(direct, geocentric)
    lunar = _derive_lunar(direct, geocentric)
    orbital = _derive_orbital(direct)
    heliocentric_bodies = _heliocentric_body_dicts(direct)
    heliocentric_bodies["moon"] = _derive_heliocentric_moon_body(direct, geocentric)
    heliocentric_human = build_heliocentric_human(heliocentric_bodies)
    return DerivedMetrics(
        geocentric_bodies=enrich_geocentric_bodies(geocentric),
        motion=enrich_motion(motion),
        lunar=enrich_lunar_dict(lunar),
        aspects=_derive_aspects_all_targets(direct, geocentric),
        pair_aspects=_derive_pair_aspects(direct, geocentric),
        orbital=enrich_orbital(orbital),
        screening=_derive_screening(direct),
        heliocentric_human=heliocentric_human,
        separations=_derive_separations(direct, geocentric),
    )
