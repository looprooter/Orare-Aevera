# COSMOLOGY Phase 17A — Stationary Point Capabilities

**Status:** READ-ONLY forensic audit  
**Question:** Can stationary direct and stationary retrograde be derived from current engine outputs?

---

## Verdict: **B — Trivially derivable** (same infrastructure as retrograde)

Station events are **zero crossings of heliocentric ecliptic longitude rate** dλ/dt. COSMOLOGY supplies position and velocity; CALENDAR defines station semantics.

---

## Station definitions

| Event | Astronomical meaning | Detection |
|-------|---------------------|-----------|
| **Station retrograde** | Planet pauses before reversing to retrograde motion | dλ/dt → 0⁻ (approaching from direct) |
| **Station direct** | Planet pauses before resuming direct motion | dλ/dt → 0⁺ (approaching from retrograde) |

In practice both are **the same mathematical root** (rate = 0) with **direction classification** at the crossing.

---

## Required variables (all available)

| Variable | Source | Units |
|----------|--------|-------|
| Heliocentric x, y | `state.planets[p].position_au` | AU |
| Heliocentric vx, vy | `state.planets[p].velocity_au_per_day` | AU/day |
| Time parameter t | Caller / resolver | s (Mayan atomic) |
| dλ/dt | `heliocentric_longitude_rate_deg_per_day` | deg/day |

**File:** `CALENDAR/events/cycles/position.py:36–47`  
**Wiring:** `boundary_conditions.planet_longitude_rate` (`boundary_conditions.py:62–76`).

---

## Existing helpers

| Helper | File | Purpose |
|--------|------|---------|
| `heliocentric_longitude_rate_deg_per_day` | `position.py:36–47` | Instantaneous λ rate |
| `scalar_derivative(f, t, eps_s=60)` | `position.py:61–68` | FD for scalar extrema |
| `is_rate_boundary_match` | `position.py:71–85` | Validates station/retrograde crossings |
| `EventResolver` bracket+bisection | `resolver/solver.py` | Root-finding engine |
| `retrograde_cycle(planet)` | `retrograde.py:28–35` | Station boundary definitions |

### Boundary IDs

**File:** `CALENDAR/events/cycles/retrograde.py:7–22`

- `station_direct` — label: "Station (longitude rate = 0)"
- `retrograde_start` — rate + → −
- `retrograde_end` — rate − → +

---

## Sampling requirements

| Requirement | Status | Detail |
|-------------|--------|--------|
| Repeated `compute_state(t)` | ✅ | O(1) per sample; no caching required |
| Bracket width | Planet-dependent | Mercury: days; Neptune: weeks–months |
| FD step for rate residual | 60 s default | `_SCALAR_EPS_S` in `boundary_conditions.py:24` |
| Velocity FD step (underlying) | 60 s | `planet_velocity.py:9` |

### Recommended external procedure (document only)

1. Scan coarse grid (e.g. 1 day steps) for sign change in dλ/dt.
2. Refine with bisection to |dλ/dt| < tolerance.
3. Evaluate rate before/after root to classify `retrograde_start` vs `retrograde_end` vs `station_direct`.
4. Use `is_rate_boundary_match` for validation.

---

## Numerical precision considerations

| Factor | Effect on station timing |
|--------|-------------------------|
| **Double precision** | Adequate for deg/day rate near zero |
| **VSOP87B truncation** | Dominant error source vs JPL; stations typically within hours–days of Horizons for inner planets |
| **Central FD velocity** | 60 s step documented as balancing cancellation vs truncation (`planet_velocity.py:11–18`) |
| **Rate tolerance** | `is_rate_boundary_match` uses `tol=1e-8` deg/day (`position.py:76`) |
| **Near-Earth conjunction** | Geocentric station ≠ heliocentric station; CALENDAR uses heliocentric by design |

**Moon/Sun:** Not applicable — station concept applies to planets orbiting the Sun, not lunar/solar apparent motion in this framework.

---

## Classification

| Category | Station capability |
|----------|-------------------|
| **A. Directly available** | ❌ No station timestamps in CosmicState |
| **B. Trivially derivable** | ✅ Rate zero-crossing from existing outputs |
| **C. Requires new mathematics** | ❌ |

---

## Geocentric stations (out of scope for current CALENDAR)

If geocentric apparent stations were desired:
1. Derive geocentric λ from vector difference (see geocentric capabilities doc).
2. Derive geocentric rate from `v_planet − v_earth`.
3. Root-find as above.

**Not implemented.** Would be wiring/derivation, not new ephemeris series.

---

## Usefulness

| Consumer | Enabled? |
|----------|----------|
| COSMOLOGY UI | ✅ — station markers on planet tracks |
| EVENT_RESOLVER | ✅ — cycles defined, resolver wired |
| CALENDAR v2 | ✅ — station days in ephemeris panels |

---

## Key files

| File | Role |
|------|------|
| `ephemeris/planet_velocity.py` | Underlying velocity for rate |
| `CALENDAR/events/cycles/retrograde.py` | Station boundary taxonomy |
| `CALENDAR/events/cycles/position.py` | Rate computation + validation |
| `CALENDAR/events/resolver/boundary_conditions.py` | Residual functions |
| `CALENDAR/events/resolver/solver.py` | Temporal root-finding |
