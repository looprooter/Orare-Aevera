# Phase 17H.B — Deep Hidden-State Forensic Audit

**Date:** 2026-06-01  
**Type:** Read-only forensic audit — no code modifications  
**Follows:** Phase 17H.A audit + Phase 17H.B curation (Earth Orientation expansion, Lunar Nodes)

## Purpose

Identify quantities already computed inside COSMOLOGY but not yet surfaced in Observatory platforms. Determine whether additional Astronomy or Astrology quantities require **curation only** (no engine changes).

**Pipeline audited:**

```
CosmicEngine → DirectMetrics → DerivedMetrics → ViewModel → Observatory
                                                      ├── Developer (exhaustive)
                                                      ├── Astronomy (curated)
                                                      └── Astrology (placeholder)
```

**Legacy UI:** `AstroApp/src/app/index.tsx` (Cosmology tab) — separate from Observatory.

---

## Executive summary

| Finding | Classification | Notes |
|---------|----------------|-------|
| Earth orientation (obliquity, nutation, precession, IAU ζ/z/θ) | **A** | Promoted in 17H.B to Astronomy `earth_orientation` |
| Lunar nodes (ascending/descending) | **A** | Promoted in 17H.B to Astronomy `lunar.geocentric_frame.orbital_nodes` |
| `precession_since_mayan_epoch_deg` | **A** (presentation) | Derived in Astronomy curation via `math.degrees(rad)` — not a new model |
| Ayanamsha / sidereal longitudes | **E/F** | Direct + Developer + Legacy; strongest Astrology candidate |
| Lunar pipeline fundamentals (D, M, M′, F, ω, L′) | **E** | Direct `lunar_pipeline`; Developer diagnostics only |
| Eclipse / syzygy screening detail | **E** | Derived `screening`; Developer + Legacy; not Astronomy |
| Waxing/waning / phase_fraction | **D/E** | Derived `lunar`; Developer only |
| Classical orbital elements (a, e, i, Ω, ω, M, ν) | **G/B** | Not in live pipeline; Kepler helpers internal only |
| GMST / GAST / LST / ERA | **G** | Not implemented in COSMOLOGY |
| IAU frame rotation matrices | **B** | `frame_transform.py`; audit tooling only |
| JPL validation metrics | **B** | Observatory `accuracy/` + frozen JSON; not live output |
| Barycentric reference states | **E** | Direct additive → Developer `barycentric_systems` |

**Conclusion:** The largest remaining curation opportunities are **sidereal frames** (Astrology), **lunar pipeline diagnostics** (Developer → Astronomy subset), and **eclipse/syzygy screening** (Developer → Astronomy or Astrology). No new physics is required for these.

---

## Pipeline status legend

| Code | Meaning |
|------|---------|
| **A** | Exists and surfaced in target platform |
| **B** | Exists in engine but not exposed in live output |
| **C** | Exists in Direct Metrics but omitted downstream |
| **D** | Exists in Derived Metrics but omitted downstream |
| **E** | Exists in View Model but omitted by Observatory UI |
| **F** | Exists only in legacy UI or client-only presentation |
| **G** | Not present in codebase (live pipeline) |

Columns: **Eng** = CosmicEngine · **Dir** = DirectMetrics · **Drv** = DerivedMetrics · **VM** = ViewModel · **Dev** = Observatory Developer · **Astro** = Observatory Astronomy · **Leg** = Legacy `index.tsx`

---

## Phase 17H.B curation delta (from 17H.A)

| Quantity | 17H.A status | 17H.B status | Exposure path |
|----------|--------------|--------------|---------------|
| `precession_since_j2000_deg` | E | **A** | `astronomy.earth_orientation.precession.since_j2000_deg` |
| `precession_since_mayan_epoch_rad` | E | **A** | `astronomy.earth_orientation.precession.since_mayan_epoch_rad` |
| `precession_since_mayan_epoch_deg` | G | **A** | Astronomy curation: `math.degrees(rad)` |
| `zeta_arcsec` / `z_arcsec` / `theta_arcsec` | E | **A** | `astronomy.earth_orientation.iau_precession_angles` |
| `ascending_node_deg` / `descending_node_deg` | D/E | **A** | `astronomy.lunar.geocentric_frame.orbital_nodes` |

Curation source: `COSMOLOGY/output/view_model/astronomy_sections.py` — `_build_earth_orientation()`, `_build_lunar_module()`.

---

## 1. Orbital elements

Searched: `mean_anomaly`, `true_anomaly`, `eccentric_anomaly`, `inclination`, `longitude_of_ascending_node`, `argument_of_perihelion`, `argument_of_perigee`, `eccentricity`, `semi_major_axis`, `mean_motion`, `orbital_period`.

| Quantity | Units | Eng | Dir | Drv | VM | Dev | Astro | Leg | Status |
|----------|-------|-----|-----|-----|----|----|-------|-----|--------|
| `mean_anomaly` (generic Kepler) | rad | internal | — | — | — | — | — | — | **B** |
| `true_anomaly` (Kepler helper) | rad | internal | — | — | — | — | — | — | **B** |
| `eccentric_anomaly` | rad | internal | — | — | — | — | — | — | **B** |
| `sun_mean_anomaly_deg` (M) | deg | ✓ | ✓ | — | ✓ | ✓ | — | validation | **E** |
| `moon_mean_anomaly_deg` (M′) | deg | ✓ | ✓ | — | ✓ | ✓ | — | validation | **E** |
| `argument_of_perigee_deg` (ω) | deg | ✓ | ✓ | — | ✓ | ✓ | — | — | **E** |
| `earth_eccentricity` (E) | — | ✓ | ✓ | — | ✓ | ✓ | — | — | **E** |
| `inclination` | deg | — | — | — | — | — | — | — | **G** |
| `longitude_of_ascending_node` (Ω) | deg | — | — | — | — | — | — | — | **G** |
| `argument_of_perihelion` | deg | — | — | — | — | — | — | — | **G** |
| `semi_major_axis` | AU/km | — | — | — | — | — | — | — | **G** |
| `mean_motion` | deg/day | — | — | — | — | — | — | — | **G** |
| `orbital_period` | days | — | — | — | — | — | — | — | **G** |
| `perihelion_candidate` / `aphelion_candidate` | bool | — | — | ✓ | ✓ | ✓ | ✓ | — | **A** |
| `perigee_candidate` / `apogee_candidate` | bool | — | — | ✓ | ✓ | ✓ | ✓ | — | **A** |

### Source locations

| Quantity | File | Function | ~Line |
|----------|------|----------|-------|
| Kepler anomaly helpers | `COSMOLOGY/utils/math.py` | `eccentric_anomaly_rad`, `true_anomaly_from_eccentric` | 37–70 |
| Earth anomaly (internal) | `COSMOLOGY/ephemeris/kepler.py` | Earth position via eccentric anomaly | 26–49 |
| Lunar fundamentals M, M′, ω, E | `COSMOLOGY/astronomy/meeus_ch47.py` | `lunar_fundamentals(T)` | 28–93 |
| Pipeline export | `COSMOLOGY/diagnostics/lunar.py` | `lunar_pipeline_to_dict()` | 66–84 |
| Direct attachment | `COSMOLOGY/output/direct/collector.py` | `collect_direct_metrics()` | 176–206 |
| Developer surface | `COSMOLOGY/output/view_model/observatory_sections.py` | `diagnostics.lunar_pipeline` | 60 |
| Orbital distance flags | `COSMOLOGY/output/derived/builder.py` | `_derive_orbital()` | 451–488 |

### Promotion recommendations

| Quantity | Recommended platform | Rationale |
|----------|---------------------|-----------|
| `sun_mean_anomaly_deg`, `moon_mean_anomaly_deg`, `argument_of_perigee_deg` | Astronomy (Lunar internals subgroup) | Already computed; useful for lunar theory transparency |
| `earth_eccentricity` | Developer only | Internal to Meeus Ch. 47; low observational value |
| Classical elements (a, e, i, Ω, ω, M, ν) for planets | **Do not promote** | **G** — would require new orbital element extraction (forbidden) |

---

## 2. Lunar internals

Searched: `mean_elongation`, `argument_of_latitude`, evection terms, anomaly terms, node separations, lunar cycle diagnostics, eclipse magnitude candidates, syzygy diagnostics.

| Quantity | Units | Eng | Dir | Drv | VM | Dev | Astro | Leg | Status |
|----------|-------|-----|-----|-----|----|----|-------|-----|--------|
| `mean_elongation_deg` (D) | deg | ✓ | ✓ | — | ✓ | ✓ | — | validation | **E** |
| `argument_of_latitude_deg` (F) | deg | ✓ | ✓ | — | ✓ | ✓ | — | — | **E** |
| `mean_longitude_deg` (L′) | deg | ✓ | ✓ | — | ✓ | ✓ | — | — | **E** |
| `true_longitude_deg` (pipeline) | deg | ✓ | ✓ | — | ✓ | ✓ | — | — | **E** |
| `latitude_deg` (pipeline) | deg | ✓ | ✓ | — | ✓ | ✓ | — | — | **E** |
| `distance_au` (pipeline) | AU | ✓ | ✓ | — | ✓ | ✓ | — | — | **E** |
| `julian_century` (T) | cy | ✓ | ✓ | — | ✓ | ✓ | — | — | **E** |
| Evection / anomaly periodic terms | arcsec | internal | — | — | — | — | — | — | **B** |
| `moon_age_days_approx` | days | — | — | ✓ | ✓ | ✓ | ✓ | — | **A** |
| `synodic_month_days` | days | — | — | ✓ | ✓ | ✓ | — | — | **D/E** |
| `waxing` / `waning` | bool | — | — | ✓ | ✓ | ✓ | — | ✓ | **D/E/F** |
| `phase_fraction` | 0–1 | — | — | ✓ | ✓ | ✓ | — | ✓ | **D/E/F** |
| `derived.lunar.pipeline` (full copy) | mixed | — | — | ✓ | ✓ | ✓ | — | — | **E** |
| `orb_to_ascending_node_deg` | deg | — | — | ✓ | ✓ | ✓ | — | — | **E** |
| `orb_to_descending_node_deg` | deg | — | — | ✓ | ✓ | ✓ | — | — | **E** |
| `orb_to_nearest_node_deg` | deg | — | — | ✓ | ✓ | ✓ | — | — | **E** |
| `solar_eclipse_candidate` | bool | — | — | ✓ | ✓ | ✓ | — | ✓ | **D/E/F** |
| `lunar_eclipse_candidate` | bool | — | — | ✓ | ✓ | ✓ | — | ✓ | **D/E/F** |
| `sun_moon_separation_deg` (syzygy) | deg | — | — | ✓ | ✓ | ✓ | — | — | **E** |
| `new_moon_approx` / `full_moon_approx` | bool | — | — | ✓ | ✓ | ✓ | — | — | **E** |
| Eclipse magnitude (umbral/penumbral) | — | — | — | — | — | — | — | — | **G** |

### Source locations

| Quantity | File | Function | ~Line |
|----------|------|----------|-------|
| Meeus fundamentals + periodic sums | `COSMOLOGY/astronomy/meeus_ch47.py` | `lunar_fundamentals`, `meeus_geocentric_moon` | 28–134 |
| Diagnostics bundle | `COSMOLOGY/diagnostics/lunar.py` | `lunar_pipeline_diagnostics` | 34–63 |
| Moon age from D | `COSMOLOGY/output/derived/builder.py` | `_derive_lunar()` | 299–331 |
| Screening / syzygy / node orbs | `COSMOLOGY/output/derived/builder.py` | `_derive_screening()` | 491–532 |
| Developer eclipse panel | `COSMOLOGY/output/view_model/observatory_sections.py` | `eclipse_screening` | 71 |
| Legacy eclipse UI | `AstroApp/src/app/index.tsx` | Eclipse screening section | ~358 |

### Promotion recommendations

| Quantity | Recommended platform | Rationale |
|----------|---------------------|-----------|
| `mean_elongation_deg`, `argument_of_latitude_deg` | Astronomy (optional Lunar subgroup) | Supports lunar theory literacy without new math |
| `waxing` / `waning` | Astrology | Natural pairing with phase; already derived |
| Syzygy + node orbs + eclipse candidates | Astrology `eclipses` section | Placeholder already exists; screening is approximate only |
| `synodic_month_days` | Astronomy or metadata tooltip | Constant reference; low priority |
| Eclipse magnitude | **Do not promote** | **G** — would require new algorithms |

---

## 3. Time systems

Searched: `earth_rotation_angle`, GMST remnants, GAST remnants, `equation_of_equinoxes`, sidereal time remnants, epoch diagnostics, time provenance strings.

| Quantity | Units | Eng | Dir | Drv | VM | Dev | Astro | Leg | Status |
|----------|-------|-----|-----|-----|----|----|-------|-----|--------|
| Mayan atomic `t` | s | ✓ | ✓ | — | ✓ | ✓ | ✓ | ✓ | **A** |
| `utc_iso`, `tai_iso`, `tt_iso`, `tdb_iso` | ISO | ✓ | ✓ | — | ✓ | ✓ | partial | ✓ | **A/C** |
| `t_atomic`, `t_utc`, `t_tai`, `t_tt`, `t_tdb` | s | ✓ | ✓ | — | ✓ | ✓ | — | partial | **E** |
| `julian_date` | JD | ✓ | ✓ | — | ✓ | ✓ | ✓ | — | **A** |
| `jd_utc`, `jd_tt`, `jd_tdb`, `jd_epoch` | JD | ✓ | ✓ | — | ✓ | ✓ | — | ✓ | **E** |
| `tt_seconds_since_j2000` | s | — | ✓ | — | ✓ | ✓ | ✓ | — | **A** |
| `tai_minus_utc`, `tt_minus_tai`, `tdb_minus_tt` | s | ✓ | ✓ | — | ✓ | ✓ | — | ✓ | **E** |
| `jd_audit` (elapsed days/seconds) | mixed | ✓ | ✓ | — | ✓ | ✓ | — | — | **E** |
| `julian_century` / `vsop87_tau` | cy | internal | — | — | — | — | — | — | **B** |
| `velocity_provenance` strings | — | — | ✓ | — | ✓ | ✓ | — | — | **E** |
| `update_timestamp_utc` | ISO | — | — | — | — | ✓ | — | — | **E** |
| **GMST** | h/deg | — | — | — | — | — | — | — | **G** |
| **GAST** | — | — | — | — | — | — | — | — | **G** |
| **LST** | — | — | — | — | — | — | — | — | **G** |
| **Earth Rotation Angle (ERA)** | — | — | — | — | — | — | — | — | **G** |
| **Equation of equinoxes** | — | — | — | — | — | — | — | — | **G** |

### Source locations

| Quantity | File | Function | ~Line |
|----------|------|----------|-------|
| Time scale bundle | `COSMOLOGY/time/scales.py` | `compute_time_scales(t)` | 69 |
| Serialization | `COSMOLOGY/diagnostics/serialize.py` | `cosmic_state_to_dict()` time block | 62–83 |
| JD audit | `COSMOLOGY/diagnostics/serialize.py` | `jd_audit` | 127–136 |
| Developer live_time | `COSMOLOGY/output/view_model/observatory_sections.py` | `_build_developer_platform()` | 26–45 |
| Astronomy mayan_atomic | `COSMOLOGY/output/view_model/astronomy_sections.py` | `build_astronomy_platform()` | 530–565 |

### Promotion recommendations

| Quantity | Recommended platform | Rationale |
|----------|---------------------|-----------|
| Full time-scale offsets (`t_tai`, `jd_tt`, etc.) | Astronomy (optional Time subgroup) | Already computed; useful for ephemeris literacy |
| GMST/GAST/LST | **Do not promote without engine work** | **G** — explicitly out of scope |

---

## 4. Coordinate frames

Searched: J2000 coordinates, mean-of-date, true-of-date, frame provenance strings, coordinate epochs, reference frame identifiers, transform diagnostics.

| Quantity | Units | Eng | Dir | Drv | VM | Dev | Astro | Leg | Status |
|----------|-------|-----|-----|-----|----|----|-------|-----|--------|
| `ecliptic_longitude_deg` / `latitude_deg` | deg | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | **A** |
| `ra_deg` / `dec_deg` (engine bodies) | deg | ✓ | ✓ | — | ✓ | ✓ | — | ✓ | **A/E** |
| `ra_deg` / `dec_deg` (derived geocentric) | deg | — | — | ✓ | — | ✓ | ✓ | — | **A** |
| `frame` / `center` / `ephemeris_source` per body | string | ✓ | ✓ | — | ✓ | ✓ | — | — | **E** |
| `state_vector` (Cartesian AU) | AU | ✓ | ✓ | — | ✓ | ✓ | — | partial | **E** |
| `body_metadata` quantity provenance | — | — | ✓ | — | ✓ | ✓ | — | — | **E** |
| `ayanamsha_deg` | deg | ✓* | ✓ | — | ✓ | ✓ | — | ✓ | **E/F** |
| Sun/Moon `tropical_deg` / `sidereal_deg` | deg | — | ✓ | — | ✓ | ✓ | — | ✓ | **E/F** |
| `lunar_nodes.frame` | string | ✓ | ✓ | — | ✓ | ✓ | — | — | **E** |
| `phase_audit.frame` | string | ✓ | ✓ | — | ✓ | ✓ | — | — | **E** |
| `precession_matrix_mean_equator` | — | internal | — | — | — | — | — | — | **B** |
| `nutation_matrix_true_equator` | — | internal | — | — | — | — | — | — | **B** |
| `ecliptic_j2000_vector_to_true_ecliptic_of_date` | — | internal | — | — | — | — | — | — | **B** |
| `precession_lon_j2000_to_mean_ecliptic_of_date` | — | internal | — | — | — | — | — | — | **B** |
| `harmonize_longitude_for_comparison` | — | internal | — | — | — | — | — | — | **B** |
| Mean-of-date vs true-of-date labels (live) | — | partial | — | — | — | — | — | — | **B** |
| Galactic / topocentric / FK5 live | — | — | — | — | — | — | — | — | **G** |
| Barycentric SSB / EMB states | mixed | ✓ | ✓‡ | — | ✓ | ✓ | — | — | **E** |
| `body_reference_states` | mixed | ✓ | ✓‡ | — | ✓ | ✓ | — | — | **E** |

\* Ayanamsha = `rad_to_deg(precession_rad)` — alias of precession since J2000.

‡ Via `direct.additive` — not in `DerivedMetrics` dataclass.

### Source locations

| Quantity | File | Function | ~Line |
|----------|------|----------|-------|
| Body frame metadata | `COSMOLOGY/diagnostics/serialize.py` | `_body_dict()` | 16–46 |
| Longitude frames | `COSMOLOGY/diagnostics/serialize.py` | `longitude_frames` block | 100–111 |
| Frame transforms | `COSMOLOGY/astronomy/frame_transform.py` | precession/nutation matrices | 99–190 |
| RA/Dec derivation | `COSMOLOGY/output/derived/builder.py` | `_ecliptic_to_equatorial` usage | ~165 |
| Barycentric additive | `COSMOLOGY/output/direct/collector.py` | `_collect_additive()` | 110–164 |
| Developer barycentric | `COSMOLOGY/output/view_model/observatory_sections.py` | `barycentric_systems` | 74–90 |

### Obliquity semantic split (audit flag)

| Layer | Obliquity for RA/Dec |
|-------|----------------------|
| VSOP87 planet pipeline | `mean_obliquity_deg(t)` |
| Derived geocentric + heliocentric Moon | `obliquity_true_deg` |

Not a missing quantity — affects coordinate interpretation when comparing planet vs Moon equatorial columns.

### Promotion recommendations

| Quantity | Recommended platform | Rationale |
|----------|---------------------|-----------|
| `ayanamsha_deg`, sidereal longitudes | **Astrology** `zodiac` section | Primary sidereal presentation surface |
| `frame` / `ephemeris_source` per body | Astronomy (collapsed provenance) | Already on every body in Direct; stripped by Astronomy curation |
| Barycentric states | Astronomy (advanced) or Developer-only | High complexity; currently Developer exhaustive |
| Frame rotation matrices | **Do not promote** | Internal audit math; not observational quantities |

---

## 5. Screening systems

Searched: eclipse magnitude, node orbs, conjunction thresholds, ingress candidates, syzygy metrics, screening diagnostics.

| Quantity | Units | Eng | Dir | Drv | VM | Dev | Astro | Leg | Status |
|----------|-------|-----|-----|-----|----|----|-------|-----|--------|
| `solar_eclipse_candidate` | bool | — | — | ✓ | ✓ | ✓ | — | ✓ | **D/E/F** |
| `lunar_eclipse_candidate` | bool | — | — | ✓ | ✓ | ✓ | — | ✓ | **D/E/F** |
| `moon_latitude_abs_deg` | deg | — | — | ✓ | ✓ | ✓ | — | — | **E** |
| `orb_to_nearest_node_deg` | deg | — | — | ✓ | ✓ | ✓ | — | — | **E** |
| `sun_moon_separation_deg` | deg | — | — | ✓ | ✓ | ✓ | — | — | **E** |
| `new_moon_approx` / `full_moon_approx` | bool | — | — | ✓ | ✓ | ✓ | — | — | **E** |
| Aspect `exact` / `applying` / `separating` | bool | — | — | ✓ | ✓ | ✓ | ✓ | — | **A** |
| Aspect orb thresholds (1°, 3°, 8° closeness) | deg | — | — | ✓ | ✓ | ✓ | ✓ | — | **A** |
| Major aspect targets (0/60/90/120/180) | deg | — | — | ✓ | ✓ | ✓ | ✓ | — | **A** |
| Eclipse magnitude (umbral) | — | — | — | — | — | — | — | — | **G** |
| Ingress candidates (zodiac) | — | CALENDAR | — | — | — | — | — | Calendar UI | separate |

### Source locations

| Quantity | File | Function | ~Line |
|----------|------|----------|-------|
| Eclipse screening | `COSMOLOGY/output/derived/builder.py` | `_derive_screening()` | 491–532 |
| Aspect orbs | `COSMOLOGY/output/derived/builder.py` | `_nearest_major_aspect`, `_derive_pair_aspects` | 352–430 |
| Developer screening panel | `COSMOLOGY/output/view_model/observatory_sections.py` | `eclipse_screening` | 71 |
| Astronomy aspects | `COSMOLOGY/output/view_model/astronomy_sections.py` | `_project_pair_aspects` | 473–515 |

Screening note in derived output: *"Approximate screening only — not precise eclipse prediction"* (`builder.py` L530).

### Promotion recommendations

| Quantity | Recommended platform | Rationale |
|----------|---------------------|-----------|
| Full `screening` tree (syzygy + nodes + eclipse) | Astrology `eclipses` | Matches placeholder section; no new math |
| Node orbs only | Astrology (with nodes already in registry) | Complements 17H.B node longitudes |
| Screening in Astronomy | Optional low priority | Scientific users may want approximate flags |

---

## 6. Validation systems

Searched: JPL comparison metrics, error estimates, validation snapshots, reference state diagnostics, frame residuals, ephemeris diagnostics.

| Quantity | Units | Eng | Dir | Drv | VM | Dev | Astro | Leg | Status |
|----------|-------|-----|-----|-----|----|----|-------|-----|--------|
| `position_error_km` (vs Horizons) | km | — | — | — | — | — | — | audit JSON | **B** |
| `velocity_error_km_per_s` | km/s | — | — | — | — | — | — | audit JSON | **B** |
| `delta_lambda_deg` (solar pipeline) | deg | — | — | — | — | — | — | audit JSON | **B** |
| `run_validation_snapshot` / Observatory runner | — | — | — | — | — | — | — | scripts | **B** |
| `vector_validation_report.json` | — | — | — | — | — | — | — | DATA/audits | **B** |
| `barycentric_validation_report.json` | — | — | — | — | — | — | — | DATA/audits | **B** |
| `cosmology_closure_audit.json` | — | — | — | — | — | — | — | DATA/audits | **B** |
| `elp_reference_frame_audit` | — | — | — | — | — | — | — | audit tooling | **B** |
| `lunar_comparison` vs Horizons | deg/km | — | — | — | — | — | — | observatory | **B** |
| `body_reference_states` (live additive) | mixed | ✓ | ✓ | — | ✓ | ✓ | — | — | **E** |
| `earth_reference_states_error` | string | — | ✓ | — | ✓ | ✓ | — | — | **E** |
| JPL DE backend (`JPLDEBackend`) | — | stub | — | — | — | — | — | — | **G** (not wired) |
| Live ephemeris error estimate per query | — | — | — | — | — | — | — | — | **G** |

### Source locations

| Quantity | File | Function | ~Line |
|----------|------|----------|-------|
| Vector validation | `COSMOLOGY/observatory/vector_validation.py` | `build_vector_validation_report()` | 46–100 |
| Drift audit | `COSMOLOGY/accuracy/drift_audit.py` | epoch comparisons | 121–208 |
| Barycentric validation | `COSMOLOGY/observatory/barycentric_validation.py` | position errors | 131 |
| Closure audit | `COSMOLOGY/observatory/cosmology_closure_audit.py` | summary assembly | 205–290 |
| Validation snapshot alias | `COSMOLOGY/validation/runner.py` | `run_validation_snapshot` | 3–5 |
| Live reference states | `COSMOLOGY/output/direct/collector.py` | `body_reference_states` | 142–149 |

### Promotion recommendations

| Quantity | Recommended platform | Rationale |
|----------|---------------------|-----------|
| Validation metrics | **Developer diagnostics only** (or separate Accuracy UI) | Frozen offline audits — not epoch-dependent live state |
| `body_reference_states` | Developer (current) | Already exhaustive; high volume |
| Per-query error bars | **Do not promote** | **G** — would require new estimation layer |

---

## 7. Earth orientation (post-17H.B complete matrix)

| Quantity | Units | Eng | Dir | Drv | VM | Dev | Astro | Leg | Status |
|----------|-------|-----|-----|-----|----|----|-------|-----|--------|
| `obliquity_mean_deg` | deg | ✓ | ✓ | — | ✓ | ✓ | ✓ | — | **A** |
| `obliquity_true_deg` | deg | ✓ | ✓ | — | ✓ | ✓ | ✓ | — | **A** |
| `nutation_longitude_deg` | deg | ✓ | ✓ | — | ✓ | ✓ | ✓ | — | **A** |
| `nutation_obliquity_deg` | deg | ✓ | ✓ | — | ✓ | ✓ | ✓ | — | **A** |
| `precession_since_j2000_deg` | deg | ✓ | ✓ | — | ✓ | ✓ | ✓ | — | **A** |
| `precession_since_mayan_epoch_rad` | rad | ✓ | ✓ | — | ✓ | ✓ | ✓ | — | **A** |
| `precession_since_mayan_epoch_deg` | deg | — | — | — | curation | — | ✓ | — | **A** |
| `zeta_arcsec` / `z_arcsec` / `theta_arcsec` | arcsec | ✓ | ✓ | — | ✓ | ✓ | ✓ | — | **A** |
| `precession_rad` | rad | ✓ | ✓ | — | ✓ | ✓ | — | — | **E** |
| `models.precession` / `models.nutation` | string | — | ✓ | — | ✓ | ✓ | — | — | **E** |
| `polar_motion_x/y_arcsec` | arcsec | — | — | — | — | — | — | — | **G** |

Astronomy display order: Obliquity → Nutation → Precession → IAU Precession Angles (`EARTH_ORIENTATION_ORDER` in `astronomy_sections.py` L77–82).

Metadata: `COSMOLOGY/metadata/field_registry.py` — `_FIELD_OVERRIDES` + `_ORIENTATION_ENTRIES`; `visible_in: ["developer", "astronomy"]`.

---

## 8. Lunar nodes (post-17H.B complete matrix)

| Quantity | Units | Eng | Dir | Drv | VM | Dev | Astro | Leg | Status |
|----------|-------|-----|-----|-----|----|----|-------|-----|--------|
| `ascending_node_deg` | deg | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | — | **A** |
| `descending_node_deg` | deg | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | — | **A** |
| `lunar_nodes.frame` | string | ✓ | ✓ | — | ✓ | ✓ | — | — | **E** |

Engine: `COSMOLOGY/astronomy/lunar.py` — `lunar_nodes(t)` (~L55).  
Derived: `COSMOLOGY/output/derived/builder.py` — `_derive_lunar()` L322–323.  
Astronomy: `lunar.geocentric_frame.orbital_nodes` after `coordinates` (`LUNAR_GEO_ORDER`).

Metadata: `visible_in: ["developer", "astronomy", "astrology"]` — prepared for future Astrology curation.

---

## 9. Prioritized curation backlog (no engine work)

| Priority | Quantity cluster | Current status | Target platform | Effort |
|----------|-----------------|----------------|-----------------|--------|
| **P1** | `ayanamsha_deg`, sidereal longitudes | E/F | Astrology `zodiac` | Low |
| **P1** | Eclipse/syzygy screening tree | D/E | Astrology `eclipses` | Low |
| **P2** | `mean_elongation_deg`, `argument_of_latitude_deg`, M/M′ | E | Astronomy Lunar subgroup | Low |
| **P2** | `waxing` / `waning` | D/E | Astrology `lunar` | Low |
| **P3** | Full time-scale offsets | E | Astronomy `mayan_atomic` expansion | Low |
| **P3** | `synodic_month_days`, `phase_fraction` | D/E | Astronomy or Astrology | Low |
| **P4** | Frame provenance per body | E | Developer (done) / Astronomy optional | Low |
| **—** | GMST/GAST/LST, eclipse magnitude, classical orbital elements | G | — | **Requires new physics** |

---

## 10. Files touched by Phase 17H.B (curation only)

| File | Change |
|------|--------|
| `COSMOLOGY/output/view_model/astronomy_sections.py` | Earth orientation groups; lunar `orbital_nodes`; phase `17H.B` |
| `COSMOLOGY/metadata/field_registry.py` | Orientation + node metadata; `visible_in` updates |
| `AstroApp/src/lib/astronomyDisplayNames.ts` | Friendly labels; nested registry map |
| `AstroApp/src/components/observatory/AstronomyFieldRow.tsx` | Zodiac on node longitudes |
| `AstroApp/src/app/observatory.tsx` | Subtitle Phase 17H.B |
| `tests/test_cosmology_phase17hb_earth_orientation_lunar_nodes.py` | New 17H.B tests |

**Not modified:** CosmicEngine, CALENDAR, Direct/Derived builders (math), ephemeris, orientation modules.

---

## Test verification

Phase 17 suite (64 tests) passes after 17H.B curation, including:

- `test_cosmology_phase17hb_earth_orientation_lunar_nodes.py`
- `test_cosmology_phase17h1_astronomy_refinement.py` (lunar order + phase tag)
- All prior Phase 17B–17H tests

---

*End of Phase 17H.B hidden-state audit.*
