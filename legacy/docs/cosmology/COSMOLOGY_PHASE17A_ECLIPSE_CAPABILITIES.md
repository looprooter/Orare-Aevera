# COSMOLOGY Phase 17A — Eclipse Capabilities

**Status:** READ-ONLY forensic audit  
**Question:** Can solar and lunar eclipses be approximated from current engine outputs?

---

## Verdict: **Inputs present; eclipse detection not implemented — B (trivially derivable) for approximate syzygy+node screening**

Full Besselian eclipse prediction requires additional logic. The engine already computes the **primary geometric inputs**.

---

## Available inputs

| Quantity | Available | Source | Notes |
|----------|-----------|--------|-------|
| **Solar ecliptic longitude** | ✅ | `state.sun.ecliptic_longitude_deg` | Geocentric apparent, J2000 |
| **Lunar ecliptic longitude** | ✅ | `state.moon.ecliptic_longitude_deg` | Geocentric, mean ecliptic of date |
| **Lunar ecliptic latitude** | ✅ | `state.moon.ecliptic_latitude_deg` | Meeus Ch. 47 |
| **Solar ecliptic latitude** | ✅ | `state.sun.ecliptic_latitude_deg` | Small (from −Earth vector) |
| **Lunar phase / elongation** | ✅ | `state.lunar_phase_deg` | Sun–Moon λ difference |
| **Ascending node longitude** | ✅ | `state.lunar_nodes[0]` | Mean node Ω (Meeus) |
| **Descending node longitude** | ✅ | `state.lunar_nodes[1]` | Ω + 180° |
| **Argument of latitude (F)** | ⚠️ Diagnostics only | `lunar_pipeline_diagnostics` | Not in CosmicState |
| **Moon distance** | ✅ | `state.moon.distance_au` | For umbra/penumbra sizing (external) |
| **Sun distance** | ✅ | `state.sun.distance_au` | For solar disk size (external) |

---

## Node computation

**File:** `COSMOLOGY/astronomy/lunar.py:53–56`

```
f = lunar_fundamentals(T)
asc = f.ascending_node_deg
desc = normalize_degrees(asc + 180.0)
```

**Type:** Mean lunar node (Meeus 47.4), not true/osculating node.

**Serialized:** `lunar_nodes{ascending_deg, descending_deg}` in `cosmic_state_to_dict`.

---

## Approximate eclipse derivation (document only)

### Solar eclipse candidacy

Conditions (simplified):

1. **Syzygy:** `lunar_phase_deg ≈ 0°` (New Moon) — CALENDAR `lunar_phase` cycle already roots `new_moon` events.
2. **Node proximity:** Moon near ascending or descending node:
   ```
   |circular_residual_deg(moon_lon, node_lon)| < ω_threshold
   ```
   Typical ω_threshold ~ 18° for eclipse season (approximate).
3. **Latitude check:** `|moon.ecliptic_latitude_deg| < r_sun + r_moon` (angular) — requires solar/lunar angular radii from distances.

### Lunar eclipse candidacy

1. **Syzygy:** `lunar_phase_deg ≈ 180°` (Full Moon).
2. **Node proximity:** same as above.
3. **Latitude check:** Moon passes through Earth's shadow cone — requires Earth shadow geometry (not in engine).

### Angular separation at syzygy

```
sep = ecliptic_separation_deg(sun_lon, moon_lon)
```

At New/Full Moon, `sep ≈ 0°` or `180°`. **Helper:** `CALENDAR/events/cycles/position.py:ecliptic_separation_deg`.

---

## What is NOT computed

| Capability | Status |
|------------|--------|
| Eclipse magnitude | ❌ Unavailable |
| Besselian elements | ❌ Unavailable |
| Saros / Metonic cycles | ❌ Unavailable |
| True node | ❌ Mean node only |
| Penumbra/umbra paths | ❌ Unavailable |
| Eclipse event timestamps in engine | ❌ Would use EVENT_RESOLVER pattern |

---

## Classification

| Category | Eclipse capability |
|----------|-------------------|
| **A. Directly available** | ❌ No eclipse flags or magnitudes |
| **B. Trivially derivable** | ✅ Approximate eclipse **candidates** from syzygy + node + latitude |
| **C. Requires new mathematics** | ⚠️ **Precise** eclipse paths, magnitudes, and durations need shadow geometry and optionally true node — not present today |

---

## CALENDAR integration status

| Related cycle | Status |
|---------------|--------|
| `lunar_phase` (New/Full Moon) | ✅ In primary EVENT_GRAPHS |
| `lunar_nodes` consumption | ❌ Not wired to any cycle |
| Eclipse cycle | ❌ Not defined |

**New Moon / Full Moon timestamps** from existing graphs provide syzygy times — first ingredient for eclipse calendars.

---

## Precision considerations

| Factor | Impact |
|--------|--------|
| Mean vs true node | Node event timing error ~1–2° |
| Mixed ecliptic frames (Sun J2000, Moon of-date) | Latitude/longitude consistency for tight eclipse thresholds |
| Meeus lunar latitude accuracy | Adequate for candidate screening; not USNO-level eclipse maps |
| Light-time on Moon | Not applied in Meeus Ch. 47 path |

---

## Usefulness

| Consumer | Approximate eclipses | Precise eclipse maps |
|----------|---------------------|---------------------|
| COSMOLOGY UI | ✅ Candidate alerts | ❌ Needs shadow math |
| EVENT_RESOLVER | ✅ New cycle definable from existing fields | ⚠️ Partial |
| CALENDAR v2 | ✅ Eclipse day markers (approximate) | ❌ Needs new layer |

---

## Key files

| File | Role |
|------|------|
| `astronomy/lunar.py` | Phase angle, nodes |
| `astronomy/meeus_ch47.py` | Lunar fundamentals (Ω, F, ω) |
| `diagnostics/lunar.py` | Full mean-element transparency |
| `core/state.py` | `lunar_phase_deg`, `lunar_nodes` |
| `CALENDAR/events/cycles/lunar_phase.py` | Syzygy event definitions |
| `CALENDAR/events/cycles/position.py` | Angular separation helpers |
