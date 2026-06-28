"""IAU 2006 precession (P03 / Capitaine et al.)."""

from __future__ import annotations

import math
from dataclasses import dataclass

from COSMOLOGY.time.julian_date import julian_century, julian_date
from COSMOLOGY.utils.math import ARCSEC_TO_DEG, deg_to_rad


@dataclass(frozen=True)
class PrecessionAngles:
    zeta_arcsec: float
    z_arcsec: float
    theta_arcsec: float

    @property
    def zeta_rad(self) -> float:
        return deg_to_rad(self.zeta_arcsec * ARCSEC_TO_DEG)

    @property
    def z_rad(self) -> float:
        return deg_to_rad(self.z_arcsec * ARCSEC_TO_DEG)

    @property
    def theta_rad(self) -> float:
        return deg_to_rad(self.theta_arcsec * ARCSEC_TO_DEG)


def iau2006_precession_angles(t: float) -> PrecessionAngles:
    """IAU 2006 precession angles at Julian century T from J2000."""
    T = julian_century(julian_date(t))
    zeta = (
        2.650545
        + 2306.083227 * T
        + 0.2988499 * T * T
        + 0.01801828 * T * T * T
        - 0.000005971 * T * T * T * T
        - 0.0000003173 * T * T * T * T * T
    )
    z = (
        -2.650545
        + 2306.077181 * T
        + 1.0927348 * T * T
        + 0.01826837 * T * T * T
        - 0.000028596 * T * T * T * T
        - 0.0000002904 * T * T * T * T * T
    )
    theta = (
        2004.191903 * T
        - 0.4294934 * T * T
        - 0.04182264 * T * T * T
        - 0.000007089 * T * T * T * T
        - 0.0000001274 * T * T * T * T * T
    )
    return PrecessionAngles(zeta_arcsec=zeta, z_arcsec=z, theta_arcsec=theta)


def precession_angle(t: float) -> float:
    """Total precession measure (radians): combined zeta + z for epoch use."""
    p = iau2006_precession_angles(t)
    total_arcsec = p.zeta_arcsec + p.z_arcsec
    return deg_to_rad(total_arcsec * ARCSEC_TO_DEG)
