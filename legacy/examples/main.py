#!/usr/bin/env python3
"""Cosmology_v1 demo."""

from COSMOLOGY.core.engine import CosmicEngine
from COSMOLOGY.ephemeris import VSOP87Backend
from COSMOLOGY.ephemeris.kepler import KeplerFallbackBackend
from COSMOLOGY.time.atomic_time import mayan_epoch_to_datetime


def _print_state(engine: CosmicEngine, t: float) -> None:
    state = engine.compute_state(t)
    dt = mayan_epoch_to_datetime(t)
    print(f"\n{'=' * 64}")
    print(f"t = {t:.1f} s   {dt.isoformat()}")
    print(f"JD={state.julian_date:.6f}  TT={state.time.t_tt:.1f}s  TDB={state.time.t_tdb:.3f}s")
    print(
        f"Sun  lon={state.sun.ecliptic_longitude_deg:.4f} deg  "
        f"RA={state.sun.ra_deg:.4f} Dec={state.sun.dec_deg:.4f}"
    )
    print(
        f"Moon lon={state.moon.ecliptic_longitude_deg:.4f} deg  "
        f"dist={state.moon.distance_au:.6f} AU  phase={state.lunar_phase_deg:.2f} deg"
    )
    print(
        f"Earth M-heliocentric lon={state.earth.ecliptic_longitude_deg:.4f} deg  "
        f"dist={state.earth.distance_au:.6f} AU"
    )
    print(
        f"Orient precession={state.orientation.precession_rad:.6f} rad  "
        f"nut_lon={state.orientation.nutation_longitude_deg:.5f} deg  "
        f"obl={state.orientation.obliquity_true_deg:.6f} deg"
    )
    mars = state.planets["mars"]
    print(f"Mars lon={mars.ecliptic_longitude_deg:.2f} deg  dist={mars.distance_au:.4f} AU")


def main() -> None:
    print("Cosmology_v1")
    engine = CosmicEngine(VSOP87Backend())
    for t in (0.0, 1e6, 1e9):
        _print_state(engine, t)

    ms = engine.benchmark(0.0, n=50)
    print(f"\nMean compute_state: {ms:.2f} ms (50 runs, target <10 ms)")

    kepler = CosmicEngine(KeplerFallbackBackend())
    s_v = engine.compute_state(0.0).sun_longitude
    s_k = kepler.compute_state(0.0).sun_longitude
    print(f"\nVSOP87 vs Kepler Sun lon at t=0: {s_v:.4f} vs {s_k:.4f} deg")


if __name__ == "__main__":
    main()
