# COSMOLOGY Phase 17A — Retrograde Capabilities

**Status:** READ-ONLY forensic audit  
**Question:** Can retrograde motion be derived from current engine outputs?

---

## Verdict: **B — Trivially derivable** (heliocentric ecliptic longitude rate)

Retrograde is **not computed or exposed inside COSMOLOGY**. All required inputs exist in `CosmicState.planets[*]` and are already consumed by **CALENDAR EVENT_RESOLVER** without cosmology changes.

---

## Required inputs (all present)

| Input | Available | Location |
|-------|-----------|----------|
| Heliocentric ecliptic longitude λ | ✅ | `BodyPosition.ecliptic_longitude_deg` |
| Heliocentric position (x, y) | ✅ | `BodyPosition.position_au` |
| Heliocentric velocity (vx, vy) | ✅ | `BodyPosition.velocity_au_per_day` |
| Sequential sampling at arbitrary t | ✅ | `compute_state(t)` is deterministic for any `t` |
| Longitude rate formula | ✅ | `CALENDAR/events/cycles/position.py:36–47` |

### Longitude rate formula (already implemented downstream)

**File:** `CALENDAR/events/cycles/position.py:36–47`

```
dλ/dt = (x·vy − y·vx) / (x² + y²)   [converted to deg/day]
```

**Evidence in resolver:** `boundary_conditions.planet_longitude_rate` (`boundary_conditions.py:62–76`).

---

## Classification

| Category | Retrograde capability |
|----------|----------------------|
| **A. Directly available** | ❌ No retrograde flag or station timestamps in `CosmicState` |
| **B. Trivially derivable** | ✅ Yes — sign of dλ/dt from position+velocity; root-find rate=0 crossings |
| **C. Requires new mathematics** | ❌ No new physics needed; VSOP87B + FD velocity sufficient |

---

## Event semantics (CALENDAR — not implemented in COSMOLOGY)

**File:** `CALENDAR/events/cycles/retrograde.py`

| Event | Detection logic (conceptual) | Boundary ID |
|-------|------------------------------|-------------|
| **Station (direct)** | dλ/dt crosses 0 (general) | `station_direct` |
| **Station (retrograde)** | Same zero crossing | `station` / rate residual |
| **Retrograde start** | dλ/dt: positive → negative | `retrograde_start` |
| **Retrograde end** | dλ/dt: negative → positive | `retrograde_end` |

**Validation helpers:** `is_rate_boundary_match` (`position.py:71–85`).

**Cycles registered:** `retrograde_{mercury|venus|mars|jupiter|saturn|uranus|neptune}` (`retrograde.py:25–38`).

**Production graphs:** Retrograde cycles are **defined but not in primary EVENT_GRAPHS** (primary: solar_zodiac, seasonal, lunar_phase). Capability exists; population is deferred.

---

## Derivation approach (document only — not implemented)

### Method 1 — Analytic rate from single snapshot

At instant `t`:
1. `state = compute_state(t)`
2. `body = state.planets[planet]`
3. `rate = heliocentric_longitude_rate_deg_per_day(x, y, vx, vy)`
4. `rate < 0` → retrograde; `rate > 0` → direct

**Limitation:** Does not give event timestamps without root-finding.

### Method 2 — Event timestamps (CALENDAR pattern)

1. Define `f(t) = dλ/dt(planet, t)` using repeated `compute_state(t)` calls.
2. Bracket intervals where `f` changes sign.
3. Bisection to `f(t*) = 0` → station time.
4. Classify crossing direction for retrograde_start vs retrograde_end.

**Existing infrastructure:** `EventResolver` + `scalar_derivative` / rate residuals (`boundary_conditions.py:87–91`).

### Method 3 — Geocentric retrograde (NOT current design)

Geocentric apparent retrograde would require geocentric λ and its derivative. Geometric geocentric λ is derivable (vector difference); rate would need `v_geo = v_planet − v_earth`. **Not used by CALENDAR** — heliocentric retrograde is the canonical cycle definition.

---

## Sequential sampling support

| Capability | Status | Evidence |
|------------|--------|----------|
| Arbitrary `t` queries | ✅ | `compute_state(t)` |
| Deterministic replay | ✅ | VSOP87B is deterministic |
| FD step for extrema | ✅ | 60 s (`planet_velocity.py:9`, `boundary_conditions._SCALAR_EPS_S = 60`) |
| Bracket+bisection solver | ✅ | `events/resolver/solver.py` |

---

## Precision considerations

| Factor | Impact |
|--------|--------|
| VSOP87B truncation | Longitude rate noise at arcsec/day level over decades |
| FD velocity (60 s step) | Adequate for station timing to ~hours; documented in `VELOCITY_PROVENANCE` |
| Outer planets (Uranus, Neptune) | Slow motion → wider brackets, same math |
| Mercury | Fast motion → tighter brackets; higher sampling density may help |

**Observatory validation:** Planetary velocity accuracy tracked in `accuracy/report.py` (Horizons comparison).

---

## Usefulness

| Consumer | Useful? | Notes |
|----------|---------|-------|
| COSMOLOGY UI | ✅ | Show retrograde badge via rate sign |
| EVENT_RESOLVER | ✅ | Already wired; graphs not populated |
| CALENDAR v2 | ✅ | Retrograde week labels, station markers — enabled by existing outputs |

---

## Key files

| File | Role |
|------|------|
| `core/engine.py` | Produces planet position+velocity |
| `ephemeris/planet_velocity.py` | Velocity via central FD |
| `CALENDAR/events/cycles/position.py` | Longitude rate + boundary matchers |
| `CALENDAR/events/cycles/retrograde.py` | Cycle definitions |
| `CALENDAR/events/resolver/boundary_conditions.py` | Rate residual wiring |
