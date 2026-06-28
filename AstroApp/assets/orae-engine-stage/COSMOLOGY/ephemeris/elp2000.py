"""
ELP2000 lunar ephemeris backend.

Full ELP2000-82B coefficient series is not bundled offline yet.
Production path uses Meeus Ch. 47 (ELP2000-based, Meeus AA Ch. 47) which implements
the same analytical theory with Tables 47.A/47.B.

When full ELP coefficients are added, this module becomes the primary lunar provider.
"""

from __future__ import annotations

from COSMOLOGY.astronomy.lunar import lunar_position_enhanced
from COSMOLOGY.ephemeris.base import BodyPosition, EphemerisBackend


class ELP2000Backend(EphemerisBackend):
    """
    Lunar positions via Meeus Ch. 47 (interim ELP2000-class implementation).

    Does not modify VSOP87 planetary logic.
    """

    def __init__(self, planetary: EphemerisBackend) -> None:
        self._planetary = planetary

    def sun_position(self, t: float) -> BodyPosition:
        return self._planetary.sun_position(t)

    def moon_position(self, t: float) -> BodyPosition:
        return lunar_position_enhanced(t, sun_backend=self._planetary)

    def planet_position(self, planet: str, t: float) -> BodyPosition:
        return self._planetary.planet_position(planet, t)

    def earth_heliocentric(self, t: float) -> BodyPosition:
        return self._planetary.earth_heliocentric(t)
