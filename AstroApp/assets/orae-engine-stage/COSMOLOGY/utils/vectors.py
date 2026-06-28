"""3D vector math for ephemeris (float64, ecliptic J2000)."""

from __future__ import annotations

import math
from dataclasses import dataclass

from COSMOLOGY.utils.math import DEG_TO_RAD, normalize_degrees, rad_to_deg


@dataclass(frozen=True)
class Vector3:
    x: float
    y: float
    z: float

    def __add__(self, other: Vector3) -> Vector3:
        return Vector3(self.x + other.x, self.y + other.y, self.z + other.z)

    def __sub__(self, other: Vector3) -> Vector3:
        return Vector3(self.x - other.x, self.y - other.y, self.z - other.z)

    def __neg__(self) -> Vector3:
        return Vector3(-self.x, -self.y, -self.z)

    def scale(self, s: float) -> Vector3:
        return Vector3(self.x * s, self.y * s, self.z * s)

    def magnitude(self) -> float:
        return math.hypot(self.x, math.hypot(self.y, self.z))

    def dot(self, other: Vector3) -> float:
        return self.x * other.x + self.y * other.y + self.z * other.z

    def as_dict(self) -> dict[str, float]:
        return {"x": self.x, "y": self.y, "z": self.z}


def spherical_to_cartesian(lon_rad: float, lat_rad: float, radius: float) -> Vector3:
    clat = math.cos(lat_rad)
    return Vector3(
        radius * clat * math.cos(lon_rad),
        radius * clat * math.sin(lon_rad),
        radius * math.sin(lat_rad),
    )


def cartesian_to_spherical(v: Vector3) -> tuple[float, float, float]:
    r = v.magnitude()
    if r < 1e-20:
        return 0.0, 0.0, 0.0
    lon = math.atan2(v.y, v.x)
    lat = math.asin(max(-1.0, min(1.0, v.z / r)))
    return lon, lat, r


def ecliptic_to_equatorial(v: Vector3, obliquity_rad: float) -> Vector3:
    ce = math.cos(obliquity_rad)
    se = math.sin(obliquity_rad)
    return Vector3(v.x, v.y * ce - v.z * se, v.y * se + v.z * ce)


def cartesian_to_ra_dec(v: Vector3) -> tuple[float, float]:
    lon, lat, _ = cartesian_to_spherical(v)
    return normalize_degrees(rad_to_deg(lon)), rad_to_deg(lat)


def ecliptic_lon_lat_to_vector(lon_deg: float, lat_deg: float, dist_au: float) -> Vector3:
    return spherical_to_cartesian(lon_deg * DEG_TO_RAD, lat_deg * DEG_TO_RAD, dist_au)
