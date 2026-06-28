"""JPL DE ephemeris adapter stub — SPICE kernel hook (future)."""

from __future__ import annotations

from pathlib import Path
from typing import Optional

from COSMOLOGY.ephemeris.base import BodyPosition, EphemerisBackend
from COSMOLOGY.ephemeris.planet_pipeline import PlanetState
from COSMOLOGY.ephemeris.vsop87 import VSOP87Backend


class JPLDEBackend(EphemerisBackend):
    """
    Placeholder for JPL Development Ephemeris via SPICE kernels.

    Until kernels are loaded, delegates to VSOP87Backend.
    """

    def __init__(self) -> None:
        self._kernel_path: Optional[Path] = None
        self._loaded: bool = False
        self._fallback = VSOP87Backend()

    def load_kernel(self, path: str | Path) -> None:
        """Load SPICE .bsp kernel (not implemented — architecture hook)."""
        self._kernel_path = Path(path)
        if not self._kernel_path.exists():
            raise FileNotFoundError(f"Kernel not found: {path}")
        # Future: spiceypy.furnsh(str(path)); self._loaded = True
        self._loaded = False
        raise NotImplementedError(
            "SPICE kernel loading not yet implemented. "
            "Install spiceypy and DE440.bsp to enable JPL DE backend."
        )

    def sun_position(self, t: float) -> BodyPosition:
        if self._loaded:
            raise NotImplementedError("JPL DE sun_position")
        return self._fallback.sun_position(t)

    def moon_position(self, t: float) -> BodyPosition:
        if self._loaded:
            raise NotImplementedError("JPL DE moon_position")
        return self._fallback.moon_position(t)

    def compute_planet_state(self, body: str, t: float) -> PlanetState:
        if self._loaded:
            raise NotImplementedError("JPL DE compute_planet_state")
        return self._fallback.compute_planet_state(body, t)

    def planet_position(self, planet: str, t: float) -> BodyPosition:
        if self._loaded:
            raise NotImplementedError("JPL DE planet_position")
        return self._fallback.planet_position(planet, t)

    def earth_heliocentric(self, t: float) -> BodyPosition:
        if self._loaded:
            raise NotImplementedError("JPL DE earth_heliocentric")
        return self._fallback.earth_heliocentric(t)
