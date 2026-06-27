# COSMOLOGY Phase 17A — Aspect Capabilities

**Status:** READ-ONLY forensic audit  
**Question:** Can conjunction, opposition, square, trine, sextile, and arbitrary angular separations be derived?

---

## Verdict: **B — Trivially derivable entirely outside the physics engine**

COSMOLOGY provides **ecliptic longitudes** for sun, moon, and all planets. Aspect detection is **pure angular geometry** on those longitudes. Named aspect cycles are implemented in **CALENDAR**, not COSMOLOGY.

---

## Available longitude sources

| Body | Field | Frame | Center |
|------|-------|-------|--------|
| Sun | `state.sun.ecliptic_longitude_deg` | ECLIPTIC_J2000 | Geocentric |
| Moon | `state.moon.ecliptic_longitude_deg` | MEAN_ECLIPTIC_OF_DATE | Geocentric |
| Planets | `state.planets[name].ecliptic_longitude_deg` | ECLIPTIC_J2000 | Heliocentric |

**Accessor in CALENDAR:** `_body_longitude(state, body)` (`boundary_conditions.py:36–41`).

---

## Angle helpers (CALENDAR — geometry only)

**File:** `CALENDAR/events/cycles/position.py`

| Function | Purpose | Lines |
|----------|---------|-------|
| `signed_angle_delta(current, target)` | Signed shortest arc | 11–13 |
| `circular_residual_deg(θ, target)` | S¹ residual for root-finding | 16–23 |
| `aspect_elongation_deg(lon_a, lon_b)` | Signed elongation b−a | 50–52 |
| `ecliptic_separation_deg(lon_a, lon_b)` | Minor-arc separation [0,180] | 55–58 |
| `is_boundary_match(current, target, tol_deg=1.0)` | Boundary validation | 26–33 |

**COSMOLOGY angle utilities:** `normalize_degrees`, `normalize_signed_degrees`, `normalize_radians` (`utils/math.py:12–25`).

**No aspect-specific logic exists inside COSMOLOGY.**

---

## Named aspects (CALENDAR cycle definitions)

**File:** `CALENDAR/events/cycles/planetary_aspect.py:7–13`

| Aspect | Target angle | boundary_id |
|--------|-------------|-------------|
| Conjunction | 0° | `conjunction` |
| Sextile | 60° | `sextile` |
| Square | 90° | `square` |
| Trine | 120° | `trine` |
| Opposition | 180° | `opposition` |

**Registered pairs:** moon–sun, mars–jupiter, venus–mars, sun–jupiter (`planetary_aspect.py:16–21`).

**Residual wiring:** `boundary_conditions.residual_for_boundary` for `PLANETARY_ASPECT` (`boundary_conditions.py:102–116`):

```
elong = aspect_elongation_deg(lon_a, lon_b)
residual = circular_residual_deg(elong, target_angle)
```

Root at `residual = 0` → exact aspect time.

---

## Arbitrary angular separations

**Fully derivable without engine changes:**

```python
sep = ecliptic_separation_deg(lon_a, lon_b)  # [0, 180]
# or for directed aspects:
elong = aspect_elongation_deg(lon_a, lon_b)  # (−180, 180]
```

For arbitrary target angle θ:
```python
residual = circular_residual_deg(elong, θ)
```

---

## Coordinate frame considerations

| Issue | Impact |
|-------|--------|
| Moon in mean ecliptic of date; Sun/planets in J2000 | Small systematic offset in moon-involved aspects at arcminute level |
| Heliocentric planet λ vs geocentric | CALENDAR aspects use **heliocentric planet longitudes** + **geocentric sun/moon** |
| Nutation/precession | Not applied to longitudes in production pipeline (J2000 mean ecliptic) |

**For traditional geocentric aspects:** derive geocentric planet λ (vector difference) before applying same helpers — no new VSOP math.

---

## Can aspect detection live entirely outside COSMOLOGY?

| Requirement | Outside engine? |
|-------------|-----------------|
| Longitudes at time t | ✅ Call `compute_state(t)` |
| Angle normalization | ✅ `utils/math.py` or `position.py` |
| Separation / residual | ✅ `position.py` |
| Event timestamps | ✅ External root-finding on `compute_state(t)` |
| Named aspect taxonomy | ✅ Static cycle definitions |

**Answer: Yes.** EVENT_RESOLVER already implements this pattern.

---

## Classification

| Capability | Status |
|------------|--------|
| Conjunction / opposition | **B — Trivially derivable** |
| Square / trine / sextile | **B — Trivially derivable** |
| Arbitrary separation | **B — Trivially derivable** |
| Aspect timestamps in CosmicState | **Unavailable** (not stored) |
| 3D great-circle separation (lat-aware) | **Latent** — latitudes available but CALENDAR uses longitude-only S¹ model |

### 3D separation (optional refinement)

Bodies expose `ecliptic_latitude_deg`. Full great-circle separation:

```
cos(sep) = sin(β_a)sin(β_b) + cos(β_a)cos(β_b)cos(λ_a−λ_b)
```

Not implemented in CALENDAR; longitudes-only is current design.

---

## Usefulness

| Consumer | Enabled? |
|----------|----------|
| COSMOLOGY UI | ✅ — show live separations from `/state` |
| EVENT_RESOLVER | ✅ — cycles defined, not in primary graphs |
| CALENDAR v2 | ✅ — aspect columns, transit alerts |

---

## Key files

| File | Role |
|------|------|
| `core/state.py` | Longitude storage |
| `utils/math.py` | Degree normalization |
| `CALENDAR/events/cycles/planetary_aspect.py` | Aspect taxonomy |
| `CALENDAR/events/cycles/position.py` | Separation + residual math |
| `CALENDAR/events/resolver/boundary_conditions.py` | Aspect residual wiring |
