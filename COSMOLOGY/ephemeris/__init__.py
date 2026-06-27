from COSMOLOGY.ephemeris.base import BodyPosition, EphemerisBackend

__all__ = [
    "BodyPosition",
    "EphemerisBackend",
    "VSOP87Backend",
    "KeplerFallbackBackend",
    "JPLDEBackend",
]


def __getattr__(name: str):
    if name == "VSOP87Backend":
        from COSMOLOGY.ephemeris.vsop87 import VSOP87Backend

        return VSOP87Backend
    if name == "KeplerFallbackBackend":
        from COSMOLOGY.ephemeris.kepler import KeplerFallbackBackend

        return KeplerFallbackBackend
    if name == "JPLDEBackend":
        from COSMOLOGY.ephemeris.jpl_de import JPLDEBackend

        return JPLDEBackend
    raise AttributeError(name)
