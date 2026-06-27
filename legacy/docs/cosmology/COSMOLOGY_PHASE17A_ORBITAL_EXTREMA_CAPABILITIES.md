# COSMOLOGY Phase 17A — Orbital Extrema (Perihelion / Aphelion) Capabilities

**Status:** READ-ONLY forensic audit  
**Question:** Can perihelion and aphelion be derived from current engine outputs?

---

## Verdict: **B — Trivially derivable** for Earth (and any body with distance in state)

Perihelion/aphelion are **scalar extrema of heliocentric distance**. COSMOLOGY computes `distance_au` and supports arbitrary temporal sampling. CALENDAR already defines the Earth cycle.

---

## Direct availability

| Quantity | Earth | Other planets | Moon (geocentric) |
|----------|-------|---------------|-------------------|
| Heliocentric distance r | ✅ `state.earth.distance_au` | ✅ `state.planets[p].distance_au` | N/A |
| Distance derivative | ⚠️ Not stored | ⚠️ Not stored | N/A |
| Perihelion timestamp | ❌ | ❌ | N/A |
| Aphelion timestamp | ❌ | ❌ | N/A |
| Perigee/apogee (lunar) | N/A | N/A | ✅ `state.moon.distance_au` |

**Position vectors:** All bodies expose `position_au` — `distance_au = |position_au|`.

---

## Derivation method (document only)

### Scalar extremum detection (CALENDAR pattern)

**File:** `CALENDAR/events/cycles/earth_orbital.py`

| Event | boundary_id | Detection |
|-------|-------------|-----------|
| Perihelion | `perihelion` | Minimum `earth.distance_au` |
| Aphelion | `aphelion` | Maximum `earth.distance_au` |

**Residual:** derivative of distance crosses zero (`boundary_conditions.py:93–98`):

```
f(t) = d/dt [distance_au(t)]  via scalar_derivative, eps=60s
```

**Validation:** `is_extremum_boundary_match` (`position.py:88–101`).

### External sampling procedure

1. `r(t) = compute_state(t).earth.distance_au` (or any planet).
2. Scan for sign change in `dr/dt`.
3. Bisection to |dr/dt| ≈ 0.
4. Compare r at root vs neighbors to classify min (perihelion) vs max (aphelion).

**No new mathematics** — VSOP87B radius series + FD derivative.

---

## Heliocentric radius vectors

| Body | Vector | Source |
|------|--------|--------|
| Earth | `state.earth.position_au` | VSOP87B Earth R series |
| Planets | `state.planets[p].position_au` | VSOP87B R series per planet |
| Sun | Geocentric (not heliocentric r) | N/A for heliocentric extrema |

**Evidence:** `planet_pipeline.py:evaluate_vsop87b_lbr` returns (λ, β, r).

---

## Distance derivatives

| Method | Available | Location |
|--------|-----------|----------|
| Analytical dr/dt | ❌ | Not implemented |
| Central FD on r(t) | ✅ | `scalar_derivative` in CALENDAR |
| Central FD on position → velocity | ✅ | `planet_velocity.py` — could derive dr/dt = (r·v)/|r| |

**Alternative derivative:**
```
dr/dt = (x·vx + y·vy + z·vz) / r
```
using existing position and velocity vectors — **trivially derivable** without new engine code.

---

## Arbitrary temporal sampling

| Capability | Status |
|------------|--------|
| `compute_state(t)` at any t | ✅ |
| Deterministic | ✅ |
| FD step 60 s | ✅ |
| Bracket+bisection | ✅ EVENT_RESOLVER |

---

## Per-planet perihelion/aphelion

All seven planets have heliocentric `distance_au` in `compute_state`. Same extremum logic applies:

```
state.planets["mars"].distance_au → Mars perihelion/aphelion
```

**Not defined as CALENDAR cycles today** — only `earth_orbital_distance` is registered.

---

## Lunar perigee / apogee

**File:** `CALENDAR/events/cycles/lunar_distance.py` (referenced in boundary_conditions)

| Event | Scalar | Source |
|-------|--------|--------|
| Perigee | Min `moon.distance_au` | Meeus geocentric distance |
| Apogee | Max `moon.distance_au` | same |

**Classification:** Same Type C extremum pattern as Earth.

---

## Kepler fallback note

**File:** `COSMOLOGY/ephemeris/kepler.py`

Earth Kepler model uses `EARTH_LONGITUDE_PERIHELION_J2000_DEG` (`utils/constants.py`) — perihelion **direction** is encoded in fallback only. **Production uses VSOP87B**, not Kepler.

---

## Precision considerations

| Factor | Effect |
|--------|--------|
| VSOP87B R truncation | Distance extrema timing to ~hours–days vs JPL |
| FD on scalar r | 60 s step adequate for Earth (slow dr/dt near extrema) |
| Earth eccentricity ~0.017 | Perihelion/aphelion ~1 year apart; easy bracketing |

---

## Classification

| Capability | Status |
|------------|--------|
| Earth perihelion/aphelion | **B — Trivially derivable** (cycle defined) |
| Planet perihelion/aphelion | **B — Trivially derivable** (data present, cycle not defined) |
| Lunar perigee/apogee | **B — Trivially derivable** (cycle defined) |
| Analytical orbital elements | **C — Requires new math** (not in VSOP output path) |

---

## Usefulness

| Consumer | Enabled? |
|----------|----------|
| COSMOLOGY UI | ✅ Earth distance curve, mark extrema |
| EVENT_RESOLVER | ✅ Earth + lunar cycles wired |
| CALENDAR v2 | ✅ Seasonal distance context; planet extrema with new cycles |

---

## Key files

| File | Role |
|------|------|
| `ephemeris/planet_pipeline.py` | Heliocentric r from VSOP87B |
| `core/state.py` | `earth.distance_au`, `planets[*].distance_au` |
| `CALENDAR/events/cycles/earth_orbital.py` | Perihelion/aphelion definitions |
| `CALENDAR/events/cycles/position.py` | Extremum validation |
| `CALENDAR/events/resolver/boundary_conditions.py` | Scalar extremum residuals |
