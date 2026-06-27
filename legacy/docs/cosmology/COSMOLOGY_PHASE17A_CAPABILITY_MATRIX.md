# COSMOLOGY Phase 17A — Capability Matrix

**Status:** READ-ONLY forensic audit (2026-06-01)  
**Engine:** `cosmology_v1` / `VSOP87Backend` / Meeus Ch. 47 lunar

---

## Master matrix

| Capability | Already Computed | Exposed in `compute_state` | Serializable (`/state`) | Latent (derivable without math changes) | UI Useful | Calendar Useful | Requires New Mathematics |
|------------|-----------------|---------------------------|--------------------------|----------------------------------------|-----------|-----------------|-------------------------|
| **Geocentric Sun λ, β, r, vector, velocity** | ✅ | ✅ | ✅ | — | ✅ | ✅ | ❌ |
| **Geocentric Moon λ, β, r, vector** | ✅ | ✅ | ✅ | — | ✅ | ✅ | ❌ |
| **Geocentric Moon velocity** | ❌ | ❌ | ❌ | ✅ FD | ✅ | ⚠️ | ❌ |
| **Heliocentric planets λ, β, r, vector, velocity** | ✅ | ✅ | ✅ | — | ✅ | ✅ | ❌ |
| **Geocentric planets (7)** | ❌ | ❌ | ❌ | ✅ vector diff | ✅ | ⚠️ | ❌ (wiring only) |
| **Apparent geocentric planets (LT+aberration)** | ❌ | ❌ | ❌ | ⚠️ Sun pipeline reusable | ✅ | ⚠️ | ❌ (wiring only) |
| **Heliocentric Earth state** | ✅ | ✅ | ✅ | — | ✅ | ✅ | ❌ |
| **Retrograde intervals** | ❌ | ❌ | ❌ | ✅ λ rate sign | ✅ | ✅ | ❌ |
| **Station direct / retrograde** | ❌ | ❌ | ❌ | ✅ rate zero-crossing | ✅ | ✅ | ❌ |
| **Conjunction / opposition** | ❌ | ❌ | ❌ | ✅ longitude geometry | ✅ | ✅ | ❌ |
| **Square / trine / sextile** | ❌ | ❌ | ❌ | ✅ longitude geometry | ✅ | ✅ | ❌ |
| **Arbitrary angular separations** | ❌ | ❌ | ❌ | ✅ | ✅ | ✅ | ❌ |
| **3D great-circle separation** | ⚠️ lat exists | ⚠️ | ⚠️ | ✅ | ✅ | ⚠️ | ❌ |
| **Solar eclipse (approximate)** | ❌ | ❌ | ❌ | ✅ syzygy+node+lat | ✅ | ✅ | ⚠️ precise maps |
| **Lunar eclipse (approximate)** | ❌ | ❌ | ❌ | ✅ syzygy+node+lat | ✅ | ✅ | ⚠️ shadow geometry |
| **Precise eclipse magnitude/path** | ❌ | ❌ | ❌ | ❌ | ✅ | ✅ | ✅ |
| **Earth perihelion / aphelion** | ❌ | ❌ | ❌ | ✅ distance extremum | ✅ | ✅ | ❌ |
| **Planet perihelion / aphelion** | ❌ | ❌ | ❌ | ✅ distance extremum | ✅ | ⚠️ | ❌ |
| **Lunar perigee / apogee** | ❌ | ❌ | ❌ | ✅ distance extremum | ✅ | ✅ | ❌ |
| **Lunar illumination %** | ❌ | ❌ | ❌ | ✅ from phase | ✅ | ✅ | ❌ |
| **Moon age (days since NM)** | ❌ | ❌ | ❌ | ✅ events or mean D | ✅ | ✅ | ❌ |
| **Elongation angle** | ✅ | ✅ | ✅ | — | ✅ | ✅ | ❌ |
| **Synodic phase fraction** | ❌ | ❌ | ❌ | ✅ phase/360 | ✅ | ✅ | ❌ |
| **Waxing / waning** | ❌ | ❌ | ❌ | ✅ phase derivative | ✅ | ✅ | ❌ |
| **Lunar nodes (mean)** | ✅ | ✅ | ✅ | — | ✅ | ⚠️ | ❌ |
| **True lunar node** | ❌ | ❌ | ❌ | ❌ | ✅ | ⚠️ | ✅ |
| **Precession / nutation / obliquity** | ✅ | ✅ | ✅ | — | ✅ | ⚠️ sidereal | ❌ |
| **Sidereal longitudes** | ⚠️ serialize | ❌ | ✅ derived | ✅ | ✅ | ⚠️ | ❌ |
| **Barycentric SSB offset** | ✅ additive API | ❌ | ⚠️ separate API | — | ⚠️ | ❌ | ❌ |
| **Body heliocentric + barycentric pairs** | ✅ additive API | ❌ | ⚠️ separate API | — | ⚠️ | ❌ | ❌ |
| **Earth–Moon barycenter (EMB)** | ✅ additive API | ❌ | ⚠️ separate API | — | ⚠️ | ❌ | ❌ |
| **Time scales (TT/TAI/TDB/UTC)** | ✅ | ✅ | ✅ | — | ✅ | ✅ | ❌ |
| **RA/Dec (all bodies)** | ✅ | ✅ | ✅ | — | ✅ | ⚠️ | ❌ |
| **Solar activity index** | ❌ | ❌ | ❌ | N/A (CALENDAR analytic) | ⚠️ | ⚠️ | ✅ if physics-based |

**Legend:** ✅ Yes · ❌ No · ⚠️ Partial / conditional

---

## Classification summary

### A — Already computed and exposed
- Full heliocentric VSOP87B state for 7 planets + Earth
- Geocentric apparent Sun (with LT + aberration)
- Geocentric Moon (Meeus Ch. 47)
- Lunar phase angle, mean lunar nodes
- Earth orientation (precession, nutation, obliquity)
- Multi-scale time bundle

### B — Latent but extractable (no new ephemeris math)
- Geocentric planets (vector subtraction)
- Geocentric planet velocity (velocity subtraction)
- Retrograde, stations (longitude rate)
- All major aspects and arbitrary separations
- Earth/planet perihelion/aphelion, lunar perigee/apogee
- Illumination, moon age, waxing/waning, phase fraction
- Approximate eclipse candidates
- Moon velocity via FD
- Sidereal longitudes (already in serialize)

### C — Requires new mathematics or substantial new models
- Precise eclipse paths, magnitudes, Besselian elements
- True (osculating) lunar node
- Physics-based solar activity (current CALENDAR layer is analytic placeholder)
- JPL DE / SPICE production backend (stub exists)
- Analytical orbital elements (a, e, i, Ω, ω, M) from state
- Pluto / asteroids (not in VSOP87B pipeline)

---

## CALENDAR v2 features enabled today

| Feature | Enabled by existing outputs? | Blocker |
|---------|------------------------------|---------|
| Lunar phase calendar | ✅ | None — in production graphs |
| Solar zodiac / seasons | ✅ | None — in production graphs |
| Retrograde columns | ✅ | EVENT_GRAPHS not populated |
| Planetary aspects | ✅ | EVENT_GRAPHS not populated |
| Perihelion/aphelion markers | ✅ | Earth cycle defined; graphs optional |
| Perigee/apogee | ✅ | Cycle defined |
| Eclipse day alerts (approx) | ✅ | New cycle + node wiring |
| Planet geocentric UI | ✅ | Client-side vector diff |
| Illumination / moon age UI | ✅ | Client-side from phase |
| Sidereal zodiac option | ✅ | `longitude_frames` in serialize |
| Barycentric views | ⚠️ | Separate engine API, not in `/state` |

---

## Part 10 — Legacy assessment inputs (Phase 17B candidates)

**DO NOT MOVE / ARCHIVE / DELETE** — annotation only.

### Superseded or stub backends

| Module | Status | Evidence | Phase 17B note |
|--------|--------|----------|----------------|
| `ephemeris/kepler.py` | Superseded for planets | Raises on planetary calls; Sun/Moon fallback only | Keep for tests; not production |
| `ephemeris/jpl_de.py` | Stub | Delegates to VSOP87; SPICE not implemented | Future high-precision hook |
| `ephemeris/elp2000.py` | Wrapper | Delegates moon to Meeus in production | Research path |
| `validation/` package | Shim | Re-exports `observatory` (`validation/__init__.py`) | Consolidate imports in 17B |

### Unwired but potentially useful

| Module | Capability | Why useful |
|--------|-----------|------------|
| `observatory/geocentric_planet.py` | Geometric geocentric planets | Promote to diagnostics API for UI |
| `diagnostics/barycentric_report.py` | SSB dict/text | Not in `diagnostics.__all__` |
| `ephemeris/elp2000_full.py` | Full ELP2000 moon | Higher lunar precision option |
| `astronomy/earth_moon_barycenter.py` | EMB states | Precision Earth orbit / relativity prep |
| `astronomy/solar_system_barycenter.py` | SSB | Barycentric UI |
| `diagnostics/lunar.py` | Mean elements D, F, ω | Moon age, eclipse screening without new math |
| `observatory/solar_apparent_pipeline.py` | Staged Sun pipeline | Template for planet apparent pipeline |

### Research / audit-only (large surface)

| Directory | Role | Production use |
|-----------|------|----------------|
| `observatory/elp_*` (12+ modules) | ELP coordinate lineage audits | None |
| `observatory/solar_*` (6+ modules) | Sun frame audits | None |
| `accuracy/*` | Historical accuracy artifacts | CI/audit only |
| `stability/*` | Long-term finiteness | Audit only |

### Completely unused in production path (zero runtime imports from CALENDAR/API)

| Module | Last known consumer |
|--------|---------------------|
| `ephemeris/jpl_de.py` | Tests only (`test_cosmic_engine.py`) |
| `astronomy/barycenter.py` | `observatory/runner.py` diagnostics wrapper |
| `validation/lunar_diagnostics.py` | Deprecated shim → `diagnostics/lunar.py` |

### Duplicate / parallel implementations

| Pair | Notes |
|------|-------|
| `ELP2000Backend` in `elp2000.py` vs `elp2000_full.py` | Two classes; production uses Meeus via VSOP87 |
| `validation/` vs `observatory/` | Same runner patterns; validation is compat shim |

---

## Related documents

| Part | Document |
|------|----------|
| 1 | `COSMOLOGY_PHASE17A_STATE_INVENTORY.md` |
| 1 | `COSMOLOGY_PHASE17A_FIELD_LINEAGE.md` |
| 2 | `COSMOLOGY_PHASE17A_GEOCENTRIC_CAPABILITIES.md` |
| 3 | `COSMOLOGY_PHASE17A_RETROGRADE_CAPABILITIES.md` |
| 4 | `COSMOLOGY_PHASE17A_STATION_CAPABILITIES.md` |
| 5 | `COSMOLOGY_PHASE17A_ASPECT_CAPABILITIES.md` |
| 6 | `COSMOLOGY_PHASE17A_ECLIPSE_CAPABILITIES.md` |
| 7 | `COSMOLOGY_PHASE17A_ORBITAL_EXTREMA_CAPABILITIES.md` |
| 8 | `COSMOLOGY_PHASE17A_LUNAR_CAPABILITIES.md` |
| 9 | This document |

---

## Final summary

### What COSMOLOGY can already do today
- Deterministic `compute_state(t)` for Sun (geocentric apparent), Moon (geocentric Meeus), Earth + 7 planets (heliocentric VSOP87B full L/B/R with FD velocity), lunar phase, mean nodes, and full Earth orientation.
- JSON serialization via `/state` with tropical/sidereal longitude frames, time scales, and per-body state vectors.
- Additive barycenter/EMB APIs on `CosmicEngine` (not in default state snapshot).

### What is latent but extractable
- Geocentric planets, retrograde/stations, all standard aspects, orbital distance extrema, illumination/moon age/waxing-waning, approximate eclipse screening, moon velocity, 3D separations — all from existing fields + CALENDAR geometry helpers + sequential sampling.

### What genuinely requires new mathematics
- Precise eclipse prediction (shadow cones, Besselian elements).
- True lunar node and high-precision eclipse seasons.
- Physics-based solar activity (vs current analytic placeholder).
- SPICE/JPL DE production backend (infrastructure stub only).
- Analytical osculating orbital elements.
- Bodies outside VSOP87B (Pluto, asteroids).

### CALENDAR v2 readiness
Primary calendar features (lunar phase, solar zodiac, seasons) are **fully enabled**. Extended ephemeris features (retrograde, aspects, distance extrema) are **enabled at the engine level** — CALENDAR cycles and resolver wiring exist; only EVENT_GRAPH population and UI projection remain.
