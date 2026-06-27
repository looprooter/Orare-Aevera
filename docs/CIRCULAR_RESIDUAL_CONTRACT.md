# Circular Residual Contract

**Phase:** CALENDAR architecture stabilization (design specification)  
**Status:** Design only — **not implemented**  
**Applies to:** All angular boundary systems in `CALENDAR/CYCLES/`

---

## Problem statement

Angular boundaries live on the circle **S¹**, not on a linear axis. A naive “shortest arc in degrees” residual can:

1. **Jump discontinuously** at ±180°, producing spurious bracket sign changes.
2. **Confuse antipode points** when bracketing logic treats a discontinuity as a zero crossing.
3. Force **per-cycle hacks** (current lunar antipode retry in `EVENT_RESOLVER`).

Observed failure (2026 rebuild): solving `new_moon` (target 0° elongation) with signed-degree residual occasionally converged on **full moon** (~180° elongation) because the residual jumped across the discontinuity during bracket expansion.

---

## Topological model

All angular cycle boundaries are defined as:

```
θ(t) ∈ [0, 360)   (or equivalent mod 360)
θ_target ∈ [0, 360)   from CYCLES static definition
```

The physical event occurs when:

```
θ(t) ≡ θ_target   (mod 360°)
```

The search domain for `EVENT_RESOLVER` is **time** `t ∈ ℝ`, not angle. The residual must be a **continuous function of t** (except at measure-zero ephemeris singularities) whose **zeros correspond exactly** to the intended congruence classes on S¹.

---

## Standard residual (normative)

### Primary form (recommended)

```python
import math

def circular_residual_rad(theta_rad: float, target_rad: float) -> float:
    """Signed shortest-arc residual on S¹. Zero iff theta ≡ target (mod 2π)."""
    delta = theta_rad - target_rad
    return math.atan2(math.sin(delta), math.cos(delta))
```

### Degree wrapper

```python
def circular_residual_deg(theta_deg: float, target_deg: float) -> float:
    theta_rad = math.radians(theta_deg % 360.0)
    target_rad = math.radians(target_deg % 360.0)
    return math.degrees(
        math.atan2(
            math.sin(theta_rad - target_rad),
            math.cos(theta_rad - target_rad),
        )
    )
```

### Mathematical properties

| Property | Value |
|----------|-------|
| Range | (−π, π] radians or (−180°, 180°] |
| Zero set | `{ θ : θ ≡ θ_target (mod 360°) }` |
| Antipode (θ = θ_target + 180°) | **±π**, not 0 |
| Continuity in θ | Continuous in open intervals between wrap points |
| Bracket-friendly | Monotonic near simple crossings for smooth θ(t) |

**Key guarantee:** For lunar phase target 0°, elongation 180° yields residual **+180°**, never 0°. This eliminates the antipode false-root class without retry logic.

---

## Equivalence note

The contract text references:

```
atan2(sin(θ − θ_target), cos(θ − θ_target))
```

This is **equivalent** to the signed shortest-arc angle from `θ` to `θ_target` on S¹. It is **not** equivalent to the current `unwrap_angle_residual` (normalized linear difference in degrees), which has a jump at ±180°.

---

## Residual families by cycle category

### 1. Solar zodiac (`CycleKind.SOLAR_ZODIAC`)

| Quantity | `θ(t)` = geocentric solar ecliptic longitude |
| Boundaries | 0°, 30°, …, 330° ingress |
| Residual | `circular_residual_deg(λ_sun(t), λ_target)` |
| Antipode risk | None for 30° spacing (targets never opposite) |
| Notes | 360°/0° wrap handled naturally |

### 2. Seasonal cycle (`CycleKind.SEASONAL`)

| Quantity | `θ(t)` = geocentric solar ecliptic longitude |
| Boundaries | 0° equinox, 90° solstice, 180°, 270° |
| Residual | Same as zodiac |
| Antipode risk | None (90° spacing) |

### 3. Lunar phase cycle (`CycleKind.LUNAR_PHASE`)

| Quantity | `θ(t)` = Sun–Moon elongation (geocentric) |
| Boundaries | 0° NM, 90° FQ, 180° FM, 270° LQ |
| Residual | `circular_residual_deg(elongation(t), θ_target)` |
| Antipode risk | **Was critical** with old residual (0° vs 180°) |
| Notes | S¹ contract removes need for solver retry |

### 4. Planetary aspect cycles (future)

| Quantity | `θ(t)` = signed separation angle between two bodies |
| Boundaries | Configurable aspect angles (0°, 60°, 90°, …) |
| Residual | Same S¹ contract on separation angle |
| Dual symmetry | 90° target vs 270° — antipode is **not** a zero |

### 5. Retrograde (`CycleKind.RETROGRADE`) — **exempt**

| Quantity | Heliocentric ecliptic longitude **rate** dλ/dt |
| Boundaries | Rate = 0 (station) |
| Residual | **Linear:** `rate(t)` directly (not S¹) |
| Notes | Document as `RateCrossingResidual` family |

---

## Solver integration rules

1. **All angular cycles** MUST use `circular_residual_deg` (or rad equivalent) in `boundary_conditions.py`.
2. **NO** per-cycle antipode validation or retry in `EVENT_RESOLVER`.
3. **NO** `is_angle_boundary_match` post-check in solver path (may remain in tests/audit tooling only).
4. **Bracket + bisection** unchanged — only `f(t)` definition changes.
5. **Retrograde** remains linear rate residual.

---

## Forbidden patterns (after adoption)

| Pattern | Reason |
|---------|--------|
| `unwrap_angle_residual` for root finding | Discontinuity at ±180° |
| Lunar +1 day retry loop | Hack for bad residual |
| `cos(Δ) − 1` as bracket function | Never positive — cannot bracket |
| `sin(θ − θ_target)` alone | Zeros at θ_target and θ_target+180° |
| Cycle-specific residual branches | Violates universal contract |

---

## Validation requirements (future tests)

After implementation:

1. **Lunar new moon sequence:** consecutive NM intervals > 25 days, elongation at root < 0.01°.
2. **Antipode rejection:** at FM, `circular_residual_deg(180, 0) ≠ 0`.
3. **Zodiac ingress:** solved λ within 0.01° of target.
4. **Continuity probe:** sample θ from 0°→360° at fixed target 0°; residual has exactly one zero crossing per rotation (excluding endpoint identification).
5. **No retry code path** in `EVENT_RESOLVER` for any cycle kind.

---

## Migration map

| Current | Target |
|---------|--------|
| `CYCLES/position.py` `unwrap_angle_residual` | `circular_residual_deg` |
| `is_angle_boundary_match` in resolver | Remove from solver |
| Lunar retry loop in `resolver.py` | Delete |
| `cosine_angle_residual` | Remove or test-only |

---

## One-sentence rule

**All angular event boundaries use the signed shortest-arc atan2 residual on S¹; only rate-based boundaries use linear residuals.**
