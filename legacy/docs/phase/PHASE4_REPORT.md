# Oracle Astronomy Engine — Phase 4 Report

Generated after Phase 4 implementation. Core Engine remains authoritative; Observatory compares only.

## 1. Lunar error at Blue Moon validation

| Metric | Phase 3 | Phase 4 |
|--------|---------|---------|
| Moon Δλ vs JPL Horizons | **~−78.1°** | **~−0.0026°** (~9 arcsec) |
| Root cause | Periodic terms added to **mean anomaly M′** instead of **mean longitude L′** | Fixed: full Meeus Ch. 47 Tables 47.A/47.B |
| Model | 10 truncated terms | 60 + 60 periodic terms + additive corrections |

**Phase angle note:** Internal Moon−Sun at snapshot is ~180.26° because Sun remains ~0.27° off JPL (frame: VSOP87 J2000 + aberration vs JPL apparent ecliptic-of-date). Moon longitude matches JPL.

## 2. Sun / Moon / planet errors vs external references

At **blue_moon_2026** (JPL DE441 frozen JSON, geocentric apparent ecliptic-of-date):

| Body | Δλ (engine vs external) |
|------|-------------------------|
| Sun | ~−0.27° |
| Moon | ~−0.003° |

Planets: external Horizons exports pending (Observatory reports `pending`).

## 3. J2000 state vector provenance

| Item | Status |
|------|--------|
| File | `COSMOLOGY/reference/j2000_state_vectors.json` |
| Source | NASA/JPL Horizons DE441 `EPHEM_TYPE=VECTORS`, `REF_SYSTEM=J2000` |
| Epoch | 2000-01-01 12:00 TDB |
| Bodies | Sun, Moon, Mercury–Pluto (when fetch script succeeds) |
| Generator | `scripts/fetch_reference_data.py --j2000` |

Run the generator on a network-connected machine to populate/refresh the archive.

## 4. Frame consistency

| Component | Frame |
|-----------|--------|
| VSOP87 Sun/planets | `ECLIPTIC_J2000` |
| Meeus Moon | `MEAN_ECLIPTIC_OF_DATE` (Meeus Ch. 47) |
| JPL Observatory JSON | `ECLIPTIC_OF_DATE` (apparent) |
| Conversion utilities | `COSMOLOGY/astronomy/frame_transform.py` |
| Observatory crosscheck | Reports `engine_frame`, `external_frame`, `frame_comparison` |

Remaining harmonization: apply consistent apparent ecliptic-of-date to Sun for phase audits.

## 5. Blue Moon timestamp provenance

| Source | Time | Seconds? | Type |
|--------|------|----------|------|
| EarthSky / timeanddate | 08:45 UTC | **No** | Minute-rounded almanac |
| AstroPixels (Espenak) | 08:46 UTC | **No** | Minute-rounded (1 min later) |
| Prior `08:45:00` JSON | 08:45:00 | **Assumed :00** | Not authoritative |
| **08:45:12.463 UTC** | sub-minute | **Yes (derived)** | **Linear interpolation** between Horizons 1-minute samples at 08:45 and 08:46 |
| Horizons at 08:45:00 | 08:45:00 | Yes | Direct query; elongation 179.9984226° (not exactly 180°) |

**Conclusion:** `08:45:12.463` is **not** a published almanac time; it is **derived** from JPL Horizons DE441 1-minute data. Horizons supports `TIME_DIGITS=SECONDS` and `STEP_SIZE='1 s'` for direct sub-minute queries (see `scripts/fetch_reference_data.py --verify-blue-moon-time`).

Oracle now uses **2026-05-31T08:45:12.463000+00:00** with provenance in `observatory/external_data/blue_moon_timestamp_provenance.json`.

## Architecture additions (Phase 4)

- `astronomy/meeus_ch47.py` + `meeus_ch47_tables.py` — full lunar theory
- `ephemeris/elp2000.py` — backend delegating to Meeus Ch. 47
- `astronomy/frame_transform.py` — frame metadata and comparison
- `core/state_vector.py` — first-class vectors
- `astronomy/barycenter.py` — SSB infrastructure (not integrated into ephemeris)
- `observatory/health.py` — live Horizons check (`ORACLE_OBSERVATORY_LIVE=1`)
- `scripts/fetch_reference_data.py` — reference data refresh

## Tests

Run: `poetry run python -m pytest tests -q`

Expected: all pass; Blue Moon Moon Δλ < 0.5°.
