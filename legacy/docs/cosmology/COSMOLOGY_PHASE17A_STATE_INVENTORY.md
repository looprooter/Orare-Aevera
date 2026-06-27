# COSMOLOGY Phase 17A — Complete State Inventory

**Status:** READ-ONLY forensic audit (2026-06-01)  
**Scope:** Every field in `CosmicState`, `StateVector`, `compute_state()`, serialization, and diagnostics.  
**Engine frozen:** No code changes in this phase.

---

## Executive summary

The production snapshot type is **`CosmicState`** (`COSMOLOGY/core/state.py`). It is produced exclusively by **`CosmicEngine.compute_state(t)`** (`COSMOLOGY/core/engine.py:38–67`) and the module-level **`compute_state(t)`** wrapper (`COSMOLOGY/__init__.py`).

`CosmicState` has **no native serialization**. JSON export flows through **`cosmic_state_to_dict`** (`COSMOLOGY/diagnostics/serialize.py`) and is exposed at **`GET /state`** (`api/server.py:54–64`).

**`StateVector`** is a parallel archive type for barycenter/EMB APIs — **not** embedded in `compute_state()` output.

---

## CosmicState — top-level fields

| Field | Type | Units | Frame / reference | Producer | In `compute_state` | Serialized | API exposed |
|-------|------|-------|-------------------|----------|-------------------|------------|-------------|
| `t` | `float` | s since Mayan Epoch (2012-12-21 UTC) | Calendrical anchor | Caller input | Yes (passthrough) | `t` | `/state` |
| `time` | `TimeScales` | mixed (see below) | TT primary for ephemeris | `compute_time_scales(t)` | Yes | `time{...}` | `/state` |
| `sun` | `BodyPosition` | AU, deg | Geocentric, ecliptic J2000 apparent | `backend.sun_position(t)` | Yes | `sun{...}` | `/state` |
| `moon` | `BodyPosition` | AU, deg | Geocentric, mean ecliptic of date | `backend.moon_position(t)` | Yes | `moon{...}` | `/state` |
| `planets` | `Dict[str, BodyPosition]` | AU, deg | Heliocentric, ecliptic J2000 | `all_planets(self, t)` | Yes | `planets{...}` | `/state` |
| `earth` | `BodyPosition` | AU, deg | Heliocentric, ecliptic J2000 | `compute_planet_state("earth")` | Yes | `earth{...}` | `/state` |
| `lunar_phase_deg` | `float` | degrees | Ecliptic elongation Sun→Moon | `lunar_phase_angle(t, backend)` | Yes | `lunar_phase_deg` (recomputed in serialize) | `/state` |
| `lunar_nodes` | `tuple[float, float]` | degrees | Mean ascending + descending node | `lunar_nodes(t)` | Yes | `lunar_nodes{ascending,descending}` | `/state` |
| `orientation` | `EarthOrientation` | rad / deg | IAU 2006 precession + IAU 2000B nutation | `iau2000b_nutation`, precession/obliquity | Yes | `orientation{...}` | `/state` |
| `julian_date` | `float` | JD (TT-based) | Ephemeris time | `times.jd` | Yes | `julian_date` | `/state` |

### Convenience properties (`core/state.py:36–42`)

| Property | Returns | Source field |
|----------|---------|--------------|
| `sun_longitude` | `float` deg | `sun.ecliptic_longitude_deg` |
| `moon_longitude` | `float` deg | `moon.ecliptic_longitude_deg` |

---

## Nested: EarthOrientation

**File:** `COSMOLOGY/core/state.py:13–20`

| Field | Units | Producer module |
|-------|-------|-----------------|
| `precession_rad` | radians | `orientation/precession.py:precession_angle` |
| `nutation_longitude_deg` | degrees (Δψ) | `orientation/iau2000b.py:iau2000b_nutation` |
| `nutation_obliquity_deg` | degrees (Δε) | same |
| `obliquity_mean_deg` | degrees | `orientation/obliquity.py:mean_obliquity_deg` |
| `obliquity_true_deg` | degrees | `orientation/obliquity.py:true_obliquity_deg` |
| `precession_angles` | arcseconds | `orientation/precession.py:iau2006_precession_angles` |

Serialized under `orientation` with model tags (`IAU2006_PRECESSION`, `IAU2000B_NUTATION`).

---

## Nested: TimeScales

**File:** `COSMOLOGY/time/scales.py:19–37`

| Field | Units | Meaning |
|-------|-------|---------|
| `t_atomic` | s | Input atomic layer (= caller `t`) |
| `t_utc`, `t_tai`, `t_tt`, `t_tdb` | s | Offsets from Mayan Epoch |
| `jd`, `jd_utc`, `jd_epoch`, `jd_tt`, `jd_tdb` | JD | Julian dates |
| `utc_iso`, `tai_iso`, `tt_iso`, `tdb_iso` | ISO 8601 | Human timestamps |
| `tai_minus_utc_seconds` | s | Leap-second table lookup |
| `tt_minus_tai_seconds` | s | Constant 32.184 |
| `tdb_minus_tt_seconds` | s | Morrison & Stephenson approx. |

**Producer:** `compute_time_scales(t)` — `time/scales.py:69–106`.

---

## Nested: BodyPosition

**File:** `COSMOLOGY/ephemeris/base.py:13–43`

| Field | Units | Frame | Notes |
|-------|-------|-------|-------|
| `name` | — | — | Body identifier |
| `ecliptic_longitude_deg` | deg | Primary ecliptic frame of body | Derived from Cartesian |
| `ecliptic_latitude_deg` | deg | same | Derived from Cartesian |
| `distance_au` | AU | — | Spherical radius |
| `position_au` | AU | Cartesian (x,y,z) | **Primary representation** |
| `velocity_au_per_day` | AU/day | Optional | Planets + Sun: yes; Moon: **None** in production |
| `ra_deg`, `dec_deg` | deg | Equatorial (mean obliquity) | Derived |
| `frame` | enum | `CoordinateFrame` | J2000 or mean ecliptic of date |
| `center` | enum | `ReferenceCenter` | geocentric / heliocentric / barycentric |
| `ephemeris_source` | enum | `EphemerisSource` | VSOP87, VSOP87B_FULL, MEEUS_LUNAR, etc. |

**Serialization helper:** `state_vector_dict()` → `{x_au, y_au, z_au, vx_au_per_day?, ...}`.

---

## StateVector (parallel archive type)

**File:** `COSMOLOGY/core/state_vector.py:12–58`

Not part of `CosmicState`. Used by additive engine APIs:

| Engine method | Returns | File |
|---------------|---------|------|
| `compute_ssb(t)` | `SolarSystemBarycenterState` | `astronomy/solar_system_barycenter.py` |
| `compute_body_reference_states(body, t)` | `BodyReferenceStates` | same |
| `sun_barycentric_state(t)` | `StateVector` | same |
| `compute_emb_state(t)` | `StateVector` | `astronomy/earth_moon_barycenter.py` |
| `compute_earth_reference_states(t)` | `EarthReferenceStates` | same |

| StateVector field | Units |
|-------------------|-------|
| `position_au` | AU |
| `velocity_au_per_day` | AU/day (optional) |
| `origin`, `frame`, `source`, `epoch_label` | metadata |
| `distance_from_ssb_au`, `distance_from_ssb_km` | optional SSB distance |

**Serialization:** `StateVector.as_dict()` — not wired into `/state`.

---

## compute_state() computation order

**File:** `COSMOLOGY/core/engine.py:38–67`

```
t
 → compute_time_scales(t)
 → sun_position(t)          [VSOP87Backend: geocentric apparent + velocity]
 → moon_position(t)          [Meeus Ch. 47 geocentric, no velocity]
 → compute_planet_state("earth")
 → all_planets(engine, t)    [7 planets heliocentric]
 → iau2000b_nutation(t)
 → lunar_nodes(t)
 → EarthOrientation assembly
 → lunar_phase_angle(t, backend)
 → CosmicState(...)
```

**Backend default:** `VSOP87Backend()` (`COSMOLOGY/ephemeris/vsop87.py`).

---

## Serialization layers

### Layer 1 — `cosmic_state_to_dict`

**File:** `COSMOLOGY/diagnostics/serialize.py:49–136`  
**Public re-export:** `COSMOLOGY/api/serialize.py`, `COSMOLOGY/diagnostics/__init__.py`

Top-level JSON keys: `subsystem`, `t`, `tt_seconds_since_j2000`, `julian_date`, `time`, `sun`, `moon`, `earth`, `planets`, `lunar_phase_deg`, `phase_audit`, `lunar_nodes`, `longitude_frames`, `orientation`, `jd_audit`.

**Important:** `lunar_phase_deg` in JSON is **recomputed** from sun/moon longitudes (lines 51–53, 87), not copied from `state.lunar_phase_deg`.

Each body includes `metadata` from `body_quantity_metadata()` (`diagnostics/metadata.py`).

### Layer 2 — `explain_cosmic_state`

**File:** `COSMOLOGY/diagnostics/explain.py:12–37`  
**API:** `GET /diagnostics/explain` (`api/server.py:129–130`)

Wraps `cosmic_state_to_dict` + timing systems + coordinate frame documentation + leap-second table.

### Layer 3 — Lunar pipeline diagnostics (separate from CosmicState)

**File:** `COSMOLOGY/diagnostics/lunar.py`  
**Function:** `lunar_pipeline_diagnostics(t)` → mean elements (D, M, M', F, Ω, ω) + true lon/lat/dist.

**Serialization:** `lunar_pipeline_to_dict()` — used by Observatory runner, not `/state`.

### Layer 4 — Barycentric report (additive, not in compute_state)

**File:** `COSMOLOGY/diagnostics/barycentric_report.py`  
**Not exported** from `diagnostics.__all__`.

### Layer 5 — Observatory / accuracy artifacts

Modules write JSON audit files consuming the above dicts (`observatory/runner.py`, `accuracy/report.py`, `stability/report.py`).

---

## Diagnostics package inventory

| Module | Role | Mutates engine? |
|--------|------|-----------------|
| `serialize.py` | JSON-safe CosmicState | No |
| `explain.py` | Human-readable report | No |
| `metadata.py` | Quantity annotations | No |
| `lunar.py` | Meeus pipeline transparency | No |
| `frames.py` | Frame enum re-exports | No |
| `barycentric_report.py` | SSB text/dict | No |

**Design rule** (`diagnostics/__init__.py`): diagnostics never modify Core Engine calculations.

---

## Public API surface

| Entry point | Exports |
|-------------|---------|
| `COSMOLOGY` | `CosmicEngine`, `CosmicState`, `VSOP87Backend`, `compute_state` |
| `COSMOLOGY.engine` | Same + `EarthOrientation`, `REFERENCE_EPOCHS` |
| `COSMOLOGY.diagnostics` | `cosmic_state_to_dict`, `explain_cosmic_state`, lunar diagnostics |
| `COSMOLOGY.api` | `cosmic_state_to_dict` |
| HTTP `api/server.py` | `/state`, `/diagnostics/explain`, `/observatory/*`, `/reference/*` |

---

## Consumers (downstream, read-only reference)

| Consumer | Fields used |
|----------|-------------|
| `CALENDAR/events/resolver` | Full `CosmicState` via `compute_state(t)` |
| `CALENDAR/events/resolver/boundary_conditions.py` | sun/moon/planet longitudes, distances, velocities, `lunar_phase_deg` |
| `api/server.py` | Full serialized state |
| `COSMOLOGY/accuracy/report.py` | Cross-check vs Horizons |
| `COSMOLOGY/observatory/runner.py` | Full state + lunar pipeline |

---

## Gaps in state inventory

| Quantity | In CosmicState? | Notes |
|----------|-----------------|-------|
| Geocentric planets | No | Heliocentric only in `planets` dict |
| Moon velocity | No | `velocity_au_per_day` is None for Moon |
| Barycentric body states | No | Separate `compute_ssb` / `compute_body_reference_states` APIs |
| Illumination fraction | No | Derivable from `lunar_phase_deg` |
| Eclipse flags | No | Not computed |
| Named aspects | No | CALENDAR layer only |
