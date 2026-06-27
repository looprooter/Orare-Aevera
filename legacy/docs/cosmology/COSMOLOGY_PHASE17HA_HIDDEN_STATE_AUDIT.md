# Phase 17H.A — Hidden Astronomical State Audit

**Date:** 2026-06-01  
**Type:** Read-only forensic audit — no code modifications

## Purpose

Determine whether astronomy quantities already exist in the codebase but are not surfaced in the new Observatory Astronomy platform.

**Pipeline audited:**

```
CosmicEngine → DirectMetrics → DerivedMetrics → ViewModel → Observatory
                                                      ├── Developer
                                                      ├── Astronomy
                                                      └── Astrology
```

**Legacy UI:** `AstroApp/src/app/index.tsx` (Cosmology tab) — separate from Observatory.

---

## Executive summary

| Finding | Classification | Notes |
|---------|----------------|-------|
| Obliquity (mean/true) + nutation | **A** in Developer + Astronomy | Curated subset in Astronomy `earth_orientation` |
| Precession scalar + IAU angles (ζ, z, θ) | **C/E** | In Direct + VM; Developer only; stripped from Astronomy |
| Ayanamsha / sidereal longitudes | **E/F** | Computed server-side; Legacy + Developer; hidden from Astronomy |
| GMST / GAST / LST | **G** | Not implemented anywhere in COSMOLOGY |
| Polar motion | **G/B** | Keys reserved in Astronomy curation; never computed |
| IAU precession/nutation matrices | **B** | `frame_transform.py`; Observatory audit tooling only |
| Full time scales (TAI/TT/TDB JD) | **A/C** | Developer + VM; Astronomy shows Mayan Atomic subset |
| Barycentric reference states | **A** Developer only | `direct.additive` → Developer `barycentric_systems` |
| Zodiac sign labels | **F** (presentation) | Client `zodiacLabel()` from API longitudes |
| Lunar nodes | **D/E** | Derived + VM; Developer; not in Astronomy lunar module |
| Galactic / topocentric / FK5 live | **G** | FK5 mentioned in ELP audit docs only |

**User suspicion confirmed:** Precession, obliquity, and sidereal-related quantities exist in the engine and are partially hidden from Astronomy. Ayanamsha is the strongest Astrology candidate. GMST is genuinely absent, not merely omitted.

---

## Pipeline status legend

| Code | Meaning |
|------|---------|
| **A** | Exists and surfaced in target platform |
| **B** | Exists in engine but not exposed in live output |
| **C** | Exists in Direct Metrics but omitted downstream |
| **D** | Exists in Derived Metrics but omitted downstream |
| **E** | Exists in View Model but omitted by Observatory UI |
| **F** | Exists only in legacy UI (or client-only presentation) |
| **G** | Not present in codebase (live pipeline) |

Columns: **Eng** = CosmicEngine · **Dir** = DirectMetrics · **Drv** = DerivedMetrics · **VM** = ViewModel · **Dev** = Observatory Developer · **Astro** = Observatory Astronomy · **Leg** = Legacy `index.tsx`

---

## 1. Hidden state matrix — Earth orientation

| Quantity | Units | Eng | Dir | Drv | VM | Dev | Astro | Leg | Status |
|----------|-------|-----|-----|-----|----|----|-------|-----|--------|
| `obliquity_mean_deg` | deg | ✓ | ✓ | — | ✓ | ✓ | ✓ | — | **A** |
| `obliquity_true_deg` | deg | ✓ | ✓ | — | ✓ | ✓ | ✓ | — | **A** |
| `nutation_longitude_deg` (Δψ) | deg | ✓ | ✓ | — | ✓ | ✓ | ✓ | — | **A** |
| `nutation_obliquity_deg` (Δε) | deg | ✓ | ✓ | — | ✓ | ✓ | ✓ | — | **A** |
| `precession_rad` | rad | ✓ | ✓ | — | ✓ | ✓ | — | — | **E** |
| `precession_since_j2000_deg` | deg | ✓ | ✓ | — | ✓ | ✓ | — | — | **E** |
| `precession_since_mayan_epoch_rad` | rad | ✓ | ✓ | — | ✓ | ✓ | — | — | **E** |
| `precession_angles_arcsec` (ζ, z, θ) | arcsec | ✓ | ✓ | — | ✓ | ✓ | — | — | **E** |
| `polar_motion_x/y_arcsec` | arcsec | — | — | — | — | — | keys only | — | **G** |
| `models.precession` / `models.nutation` | string | — | ✓ | — | ✓ | ✓ | — | — | **E** |
| IAU precession matrix | — | — | — | — | — | — | — | — | **B** |
| IAU nutation matrix | — | — | — | — | — | — | — | — | **B** |

### Engine locations

| Quantity | File | Function / type | ~Line |
|----------|------|-----------------|-------|
| `EarthOrientation` bundle | `COSMOLOGY/core/state.py` | `EarthOrientation` dataclass | 14–20 |
| Assembly at epoch | `COSMOLOGY/core/engine.py` | `CosmicEngine.compute_state()` | 44–54 |
| Mean obliquity | `COSMOLOGY/orientation/obliquity.py` | `mean_obliquity_deg(t)` | 11 |
| True obliquity | same | `true_obliquity_deg(t)` | 28 |
| Nutation | `COSMOLOGY/orientation/iau2000b.py` | `iau2000b_nutation(t)` | 71 |
| Precession scalar | `COSMOLOGY/orientation/precession.py` | `precession_angle(t)` | 60 |
| Precession angles | same | `iau2006_precession_angles(t)` | 31 |
| Matrix transforms | `COSMOLOGY/astronomy/frame_transform.py` | `precession_matrix_*`, `nutation_matrix_*` | 99–130 |

### Astronomy curation filter

`COSMOLOGY/output/view_model/astronomy_sections.py` — `_EARTH_ORIENTATION_KEYS` (L75–82) includes obliquity + nutation + polar motion placeholders only. **Precession fields deliberately excluded.**

---

## 2. Hidden state matrix — Time

| Quantity | Units | Eng | Dir | Drv | VM | Dev | Astro | Leg | Status |
|----------|-------|-----|-----|-----|----|----|-------|-----|--------|
| Mayan atomic `t` | s | ✓ | ✓ | — | ✓ | ✓ | ✓ | ✓ | **A** |
| `utc_iso`, `tai_iso`, `tt_iso`, `tdb_iso` | ISO | ✓ | ✓ | — | ✓ | ✓ | partial | ✓ | **A/C** |
| `t_atomic`, `t_utc`, `t_tai`, `t_tt`, `t_tdb` | s | ✓ | ✓ | — | ✓ | ✓ | — | partial | **E** |
| `julian_date` (pipeline JD) | JD | ✓ | ✓ | — | ✓ | ✓ | ✓ | — | **A** |
| `jd_utc`, `jd_tt`, `jd_tdb`, `jd_epoch` | JD | ✓ | ✓ | — | ✓ | ✓ | — | ✓ | **E** |
| `tt_seconds_since_j2000` | s | — | ✓ | — | ✓ | ✓ | ✓ | — | **A** |
| `tai_minus_utc`, `tt_minus_tai`, `tdb_minus_tt` | s | ✓ | ✓ | — | ✓ | ✓ | — | ✓ | **E** |
| `jd_audit` | mixed | ✓ | ✓ | — | ✓ | ✓ | — | — | **E** |
| `julian_century` / `vsop87_tau` | centuries | internal | — | — | — | — | — | — | **B** |
| **GMST** | h or deg | — | — | — | — | — | — | — | **G** |
| **GAST** | — | — | — | — | — | — | — | — | **G** |
| **LST** | — | — | — | — | — | — | — | — | **G** |
| Equation of equinoxes | — | — | — | — | — | — | — | — | **G** |

### Engine locations

| Quantity | File | Function | ~Line |
|----------|------|----------|-------|
| Time scale bundle | `COSMOLOGY/time/scales.py` | `compute_time_scales(t)` | 69 |
| Julian date | `COSMOLOGY/time/julian_date.py` | `julian_date(t)` | 6 |
| TT since J2000 | `COSMOLOGY/time/j2000.py` | `tt_seconds_since_j2000(t)` | 24 |
| Leap seconds | `COSMOLOGY/time/leap_seconds.py` | TAI−UTC table | — |

---

## 3. Hidden state matrix — Longitude frames, sidereal, zodiac

| Quantity | Units | Eng | Dir | Drv | VM | Dev | Astro | Leg | Status |
|----------|-------|-----|-----|-----|----|----|-------|-----|--------|
| `ayanamsha_deg` | deg | ✓* | ✓ | — | ✓ | ✓ | — | ✓ | **E/F** |
| Sun `tropical_deg` | deg | ✓ | ✓ | — | ✓ | ✓ | — | ✓ | **E/F** |
| Sun `sidereal_deg` | deg | — | ✓ | — | ✓ | ✓ | — | ✓ | **E/F** |
| Moon tropical/sidereal | deg | — | ✓ | — | ✓ | ✓ | — | — | **E** |
| Zodiac sign name | — | — | — | — | — | — | — | ✓ | **F** |
| Zodiac sign (tropical λ) | deg | ✓ | ✓ | ✓ | ✓ | ✓ | ✓† | ✓ | **A/F** |
| CALENDAR zodiac windows | — | CALENDAR | — | — | — | — | — | Calendar UI | separate subsystem |

\* Ayanamsha = `rad_to_deg(precession_rad)` — alias of precession since J2000.

† Astronomy shows `ecliptic_longitude_deg` with client `zodiacLabel()`; no sidereal variant.

### Computation

```python
# COSMOLOGY/diagnostics/serialize.py ~L50, L100–110
ayanamsha_deg = normalize_degrees(rad_to_deg(state.orientation.precession_rad))
sidereal_deg = normalize_degrees(tropical_deg - ayanamsha_deg)
```

Exposed as `direct.longitude_frames` → `view_model.time.longitude_frames` → Developer `diagnostics.longitude_frames`.

**CALENDAR** uses tropical ingress events (`CALENDAR/events/cycles/solar_zodiac.py`) — independent of COSMOLOGY ayanamsha. No `ayanamsha` or `sidereal` strings in CALENDAR Python sources.

---

## 4. Hidden state matrix — Coordinates & transforms

| Quantity / transform | Eng | Dir | Drv | VM | Dev | Astro | Leg | Status |
|---------------------|-----|-----|-----|----|----|-------|-----|--------|
| `ecliptic_longitude_deg` / `latitude_deg` | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | **A** |
| `ra_deg` / `dec_deg` (engine) | ✓ | ✓ | — | ✓ | ✓ | — | ✓ | **A/E** |
| `ra_deg` / `dec_deg` (derived geo) | — | — | ✓ | — | ✓ | ✓ | — | **A** |
| `ecliptic_to_equatorial(v, ε)` | internal | — | ✓ | — | via geo | ✓ | — | **A** |
| `equatorial_to_ecliptic` | — | — | — | — | — | — | — | **B** |
| `precession_matrix_mean_equator` | — | — | — | — | — | — | — | **B** |
| `nutation_matrix_true_equator` | — | — | — | — | — | — | — | **B** |
| `ecliptic_j2000_vector_to_true_ecliptic_of_date` | — | — | — | — | — | — | — | **B** |
| `harmonize_longitude_for_comparison` | — | — | — | — | — | — | — | **B** |
| Galactic coordinates | — | — | — | — | — | — | — | **G** |
| Topocentric coordinates | — | — | — | — | — | — | — | **G** |
| Barycentric body states | ✓ | ✓‡ | — | ✓ | ✓ | — | — | **E** |

‡ Via `direct.additive` (SSB, EMB, reference states) — not in `DerivedMetrics` dataclass.

### Obliquity inconsistency (audit flag)

| Layer | Obliquity used for RA/Dec |
|-------|---------------------------|
| VSOP87 / planet pipeline | `mean_obliquity_deg(t)` |
| Derived geocentric + heliocentric Moon | `obliquity_true_deg` from Direct |

Semantic split — not a missing quantity, but affects coordinate interpretation.

---

## 5. Hidden state matrix — Lunar & screening

| Quantity | Eng | Dir | Drv | VM | Dev | Astro | Leg | Status |
|----------|-------|-----|-----|-----|----|----|-------|-----|--------|
| `phase_angle_deg` | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | **A** |
| Phase name (Waxing Gibbous…) | — | — | — | — | — | ✓† | ✓† | **F** |
| `illumination_fraction/percent` | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | **A** |
| `elongation_deg` | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | — | **A** |
| `waxing` / `waning` flags | — | — | ✓ | ✓ | ✓ | — | ✓ | **D/E** |
| `phase_fraction` | — | — | ✓ | ✓ | ✓ | — | ✓ | **D/E** |
| `ascending_node_deg` / `descending_node_deg` | ✓ | ✓ | ✓ | ✓ | ✓ | — | — | **D/E** |
| `lunar_pipeline` diagnostics | ✓ | ✓ | — | ✓ | ✓ | — | validation | **E** |
| Eclipse screening booleans | — | — | ✓ | ✓ | ✓ | — | ✓ | **D/E** |
| Syzygy / node orbs detail | — | — | ✓ | ✓ | ✓ | — | — | **E** |

† Client `moonPhaseName()` in `AstroApp/src/lib/labels.ts`.

---

## 6. Complete quantity inventory (by subsystem)

### 6.1 COSMOLOGY/orientation/

| File | Exports | Surfaced live? |
|------|---------|----------------|
| `obliquity.py` | mean/true obliquity | ✓ Direct |
| `precession.py` | scalar + IAU 2006 angles | ✓ Direct (not Astronomy) |
| `nutation.py` | Δψ, Δε API | ✓ Direct |
| `iau2000b.py` | 77-term nutation series | ✓ via engine |

### 6.2 COSMOLOGY/time/

| File | Exports | Surfaced live? |
|------|---------|----------------|
| `scales.py` | UTC/TAI/TT/TDB + JD variants | ✓ Direct, partial Astronomy |
| `julian_date.py` | JD, centuries, VSOP τ | JD ✓; τ internal |
| `j2000.py` | TT since J2000 | ✓ |
| `leap_seconds.py` | TAI−UTC | ✓ offsets |

### 6.3 COSMOLOGY/astronomy/

| File | Role | Live pipeline? |
|------|------|----------------|
| `frame_transform.py` | IAU matrices, Horizons harmonization | **No** — audit/compare only |
| `geometry.py` | `ecliptic_to_ra_dec` | ✓ ephemeris + derived |
| `solar.py`, `lunar.py` | Body longitude with nutation | ✓ engine |

### 6.4 COSMOLOGY/output/

| Layer | File | Hidden-from-Astronomy highlights |
|-------|------|----------------------------------|
| Direct | `collector.py` | `longitude_frames`, full `orientation`, `jd_audit`, `lunar_pipeline`, `additive` |
| Derived | `builder.py` | All buckets consumed; orientation used internally only |
| ViewModel | `builder.py` | Top-level `orientation`, `time.longitude_frames` |
| Observatory | `observatory_sections.py` | Full developer projection |
| Observatory | `astronomy_sections.py` | Curated subset |

---

## 7. Legacy UI dependency table

**Source:** `AstroApp/src/app/index.tsx`  
**API:** `GET /cosmology/live` → `view_model` (top-level, not `observatory`)

| UI section | API path | Local computation? |
|------------|----------|-------------------|
| Meta (engine, pipeline, t) | `view_model.meta` | No |
| Time scales | `view_model.time.scales` | No |
| Derived lunar | `view_model.lunar` | No |
| Phase name | `moonPhaseName(phase_deg)` | **Yes** — `labels.ts` |
| Body λ, β, RA, Dec, distance | `view_model.{sun,moon,earth,planets}` | No |
| Zodiac on λ | `zodiacLabel(longitude)` | **Yes** — `labels.ts` |
| Retrograde list | `view_model.motion.retrograde_planets` | No |
| Exact aspects | `view_model.aspects.exact_now` | No |
| Eclipse candidates | `view_model.screening.eclipse_screening` | No |
| **Ayanamsha** | `view_model.time.longitude_frames.ayanamsha_deg` | No |
| **Sun tropical** | `longitude_frames.sun.tropical_deg` | Zodiac label local |
| **Sun sidereal** | `longitude_frames.sun.sidereal_deg` | Zodiac label local |
| Validation / JPL | `GET /validation/snapshot/blue_moon_2026` | Separate endpoint |
| Obliquity / nutation / precession | — | **Not shown** |
| GMST | — | **Not shown** |

**Observatory** (`observatory.tsx`) reads `view_model.observatory` only — different slice of the same live payload.

---

## 8. Developer vs Astronomy vs Astrology

| Category | Developer | Astronomy | Astrology |
|----------|-----------|-----------|-----------|
| Full time scales + JD audit | ✓ | subset | — |
| `longitude_frames` / ayanamsha | ✓ diagnostics | — | placeholder text |
| Full `orientation` + precession angles | ✓ | obliquity/nutation only | — |
| Barycentric systems | ✓ | — | — |
| Raw derived buckets | ✓ | curated | — |
| Eclipse screening detail | ✓ | — | placeholder |
| Lunar nodes | ✓ | — | placeholder |
| Heliocentric sun | ✓ | — (by design) | — |
| Moon | geo + helio states | dedicated Lunar module | placeholder |
| Aspect exhaust | full grid | relationships + exact | placeholder |
| Zodiac | raw λ only | λ + client sign | placeholder |

**Astrology** (`phase: "17D"`) — six placeholder sections, no live astronomical quantities.

---

## 9. Candidate additions

### 9.1 Astronomy platform candidates (high value)

| Quantity | Already computed? | Rationale |
|----------|-------------------|-----------|
| `precession_since_j2000_deg` | ✓ Direct | Earth-orientation completeness |
| `precession_angles_arcsec` (ζ, z, θ) | ✓ Direct | IAU-standard orientation context |
| `jd_utc` / `jd_tt` / `jd_tdb` | ✓ Direct | Time-scale literacy |
| `jd_audit` | ✓ Direct | Pipeline trust indicator |
| Lunar `ascending_node_deg` / `descending_node_deg` | ✓ Direct + Derived | Orbital geometry |
| `waxing` / `waning` | ✓ Derived | Complements phase angle label |
| **GMST** | **No** | Requires new `COSMOLOGY/time/` implementation |

### 9.2 Astrology platform candidates (Phase 17H.2+)

| Quantity | Source | Rationale |
|----------|--------|-----------|
| `ayanamsha_deg` | `longitude_frames` | Sidereal offset — core astrology reference |
| Sidereal longitudes | `tropical − ayanamsha` | Already computed for sun/moon |
| Tropical longitudes | geocentric `ecliptic_longitude_deg` | Already in Astronomy geocentric |
| Zodiac sign | client `zodiacLabel()` or server | Symbolic layer on λ |
| Reference epoch note | `longitude_frames.reference` | Frame provenance string |
| CALENDAR zodiac windows | separate API | Month/sign ontology (not in cosmology live) |

### 9.3 Not recommended without new physics

| Quantity | Status |
|----------|--------|
| GMST / GAST / LST | Not implemented |
| Polar motion | Placeholder keys only |
| Galactic / topocentric | Not implemented |
| FK5 / B1950 live transforms | Audit documentation only |
| IAU full matrix chain in UI | Observatory-internal; not user-facing science |

---

## 10. API surface reference

| Endpoint | Orientation / time / frames exposed |
|----------|-------------------------------------|
| `GET /state` | Full `cosmic_state_to_dict` — orientation, longitude_frames, all scales |
| `GET /cosmology/live` | Default: `view_model` (orientation + longitude_frames at top level; `observatory` platforms) |
| `GET /cosmology/live?include_direct=true` | Adds full DirectMetrics |
| `GET /cosmology/live?include_derived=true` | Adds DerivedMetrics (no orientation block) |
| `GET /diagnostics/state` | Human explanation + full serialized state |
| `GET /cosmology/metadata/fields` | Static registry — not live values |

---

## 11. Dead code / audit flags

| Item | Location | Note |
|------|----------|------|
| Unused `ayanamsha_deg` local | `collector.py` L178 | Computed but `longitude_frames` comes from `serialized` |
| Polar motion keys | `astronomy_sections.py` L80–81 | Never populated by engine |
| `collector.py` L178 `ayanamsha_deg` | redundant with serialize path | Safe cleanup candidate (future) |
| RA/Dec obliquity split | engine mean vs derived true | Document or unify (future) |

---

## 12. Conclusion

The codebase contains substantially more astronomical state than the Astronomy Observatory shows. The omissions are **mostly intentional curation**, not missing engine capability:

1. **Astronomy** correctly surfaces obliquity, nutation, body coordinates, motion, and aspects.
2. **Precession and sidereal frames** are the largest hidden-but-ready quantities — strong candidates for Astronomy `earth_orientation` expansion and Astrology symbolic layer.
3. **GMST** is the largest genuine gap — would require new implementation.
4. **Legacy UI** still exposes ayanamsha/sidereal that Astronomy deliberately hides.
5. **Developer Observatory** remains the exhaustive inspection surface — unchanged by design.

**Recommended next steps (not in scope for 17H.A):**

- **17H.B** — Promote precession + ayanamsha policy decision (Astronomy vs Astrology ownership)
- **17H.2** — Astrology symbolic layer from geocentric λ + ayanamsha
- **Time module** — GMST if observer-local time becomes a requirement

---

*Read-only audit. No engine, CALENDAR, Direct, Derived, View Model, API, or React code was modified.*
