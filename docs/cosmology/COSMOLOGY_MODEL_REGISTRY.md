# COSMOLOGY Model Registry

**Phase 13 — Complete scientific model catalog**  
Implementation code lives under `COSMOLOGY/`; this registry documents production status, validation, and limitations.

Machine-readable companion: `COSMOLOGY/models/registry.json`, `DATA/audits/cosmology_capabilities.json`

---

## Production models

### VSOP87B

| Field | Value |
|-------|-------|
| **Name** | VSOP87B (expanded IMCCE coefficients) |
| **Source** | IMCCE VSOP87D/87B; parsed via `scripts/parse_vsop87d_imcce.py` |
| **Production status** | **PRODUCTION** — default planetary backend |
| **Validation status** | **VALIDATED** 1600–3000 CE vs Horizons DE441 |
| **Implementation** | `COSMOLOGY.ephemeris.planet_pipeline`, `COSMOLOGY.ephemeris.vsop87`, `COSMOLOGY.ephemeris.vsop87_data` |
| **Frame** | ECLIPTIC_J2000 heliocentric |
| **Known limitations** | Truncation drift at distant epochs; outer planets largest position errors (`drift_audit.json`, `accuracy_envelope.json`) |

---

### Meeus Chapter 47 (lunar)

| Field | Value |
|-------|-------|
| **Name** | Meeus Chapter 47 lunar theory |
| **Source** | *Astronomical Algorithms* (Meeus), Ch. 47 |
| **Production status** | **PRODUCTION** — `recommended_lunar_model()` → `MEEUS_CH47` |
| **Validation status** | **VALIDATED** — RMS Δλ 0.005473°, max 0.014° (`drift_audit.json`) |
| **Implementation** | `COSMOLOGY.astronomy.meeus_ch47`, `COSMOLOGY.astronomy.lunar` |
| **Frame** | ECLIPTIC_J2000 geocentric |
| **Known limitations** | Not ELP2000-class; truncated theory (`lunar_model_recommendation.json`) |

---

### IAU 2000B (nutation)

| Field | Value |
|-------|-------|
| **Name** | IAU 2000B nutation (77-term) |
| **Source** | IAU 2000B truncated nutation series |
| **Production status** | **PRODUCTION** — Earth orientation |
| **Validation status** | Used in Observatory frame harmonization; solar decomposition attributes ~3.4% Sun error (`solar_phase12_5_summary.json`) |
| **Implementation** | `COSMOLOGY.orientation.iau2000b` |
| **Known limitations** | Truncated vs full IAU 2000A (`theory_registry.json`) |

---

### IAU 2006 (precession)

| Field | Value |
|-------|-------|
| **Name** | IAU 2006 precession (P03) |
| **Source** | Capitaine et al. P03 precession theory |
| **Production status** | **PRODUCTION** — Earth orientation |
| **Validation status** | Applied in Observatory apparent-of-date conversion |
| **Implementation** | `COSMOLOGY.orientation.precession` |
| **Known limitations** | Long-term precession accuracy bounded by theory (`theory_registry.json`) |

---

### Mass-weighted SSB

| Field | Value |
|-------|-------|
| **Name** | Mass-weighted Solar System Barycenter |
| **Source** | Phase 10 design — planetary masses × heliocentric states |
| **Production status** | **PRODUCTION** — `CosmicEngine.compute_ssb()` |
| **Validation status** | **VALIDATED** — Sun@SSB ~116 km @ J2000; stability 1000–10000 CE |
| **Implementation** | `COSMOLOGY.core.engine`, barycentric utilities |
| **Known limitations** | Earth@SSB ~1,001 km @ J2000; inherits VSOP87 planetary errors (`barycentric_validation_report.json`) |

---

### Finite-difference velocity

| Field | Value |
|-------|-------|
| **Name** | Central finite-difference heliocentric velocity |
| **Source** | Numerical differentiation of VSOP87 positions |
| **Production status** | **PRODUCTION** |
| **Validation status** | Scorecard velocity 97.84% (`scorecard.json`) |
| **Implementation** | `COSMOLOGY.ephemeris.planet_velocity` (dt = 60 s) |
| **Known limitations** | FD step sensitivity; inherits position model errors |

---

### Earth-derived geocentric Sun

| Field | Value |
|-------|-------|
| **Name** | Sun from negated Earth + light-time + aberration |
| **Source** | Standard geocentric construction from VSOP87 Earth |
| **Production status** | **PRODUCTION** — `recommended_solar_model`: `EARTH_DERIVED_GEOCENTRIC` |
| **Validation status** | J2000 Δλ −0.0046°; drift grid RMS 0.554° |
| **Implementation** | `VSOP87Backend.sun_position` |
| **Known limitations** | ~88% error from Earth model (`solar_phase12_5_summary.json`); stored J2000, not apparent-of-date |

---

### Earth-Moon barycenter utilities

| Field | Value |
|-------|-------|
| **Name** | EMB reference states (additive) |
| **Source** | Phase 12 — Earth + Moon mass-weighted barycenter |
| **Production status** | **ADDITIVE** — not default in `compute_state()` |
| **Validation status** | Diagnostic / research utilities |
| **Implementation** | `compute_emb_state()`, `compute_earth_reference_states()` |
| **Known limitations** | Not promoted; geocenter remains default (`cosmology_closure_report.json`) |

---

## Research-only models

### ELP2000_FULL

| Field | Value |
|-------|-------|
| **Name** | ELP2000-82B full lunar theory |
| **Source** | IMCCE ELP2000-82B coefficients |
| **Production status** | **RESEARCH_ONLY** |
| **Validation status** | IMCCE parity validated (`elp_golden_validation.json`); Horizons RMS Δλ 83.79° (`elp_closure_report.json`) |
| **Implementation** | `COSMOLOGY.ephemeris.elp2000_full` |
| **Known limitations** | Frame lineage gap vs Horizons without full p,q + IAU chain (`elp_reference_frame_audit.json`, `elp_coordinate_lineage.json`); latitude sign inversion vs IMCCE at conversion |

**ELP investigation closed:** Phase 12.3 — scientifically valid implementation, not production competitive vs Meeus for Horizons (`elp_closure_report.json`).

---

## Validation infrastructure (not models)

| Component | Role | Production? |
|-----------|------|-------------|
| Horizons DE441 frozen exports | Reference ephemeris for comparison | **No** — validation only |
| `COSMOLOGY.observatory.crosscheck` | Delta computation with frame harmonization | Measurement |
| Drift validation grid | 1600–3000 CE campaign | Measurement |

---

## Status legend

| Status | Meaning |
|--------|---------|
| **PRODUCTION** | Used by `compute_state()` or default backend path |
| **ADDITIVE** | Available API, not default production path |
| **RESEARCH_ONLY** | Parallel backend or audit tooling; not in production snapshot |
| **VALIDATED** | Measured against Horizons DE441 with documented envelope |
| **COMPLETE** | Development phase closed; no required further work |

---

## Recommended configuration (frozen)

```
recommended_planetary_model:  VSOP87B
recommended_lunar_model:      MEEUS_CH47
recommended_barycentric_model: MASS_WEIGHTED_SSB
recommended_solar_model:      EARTH_DERIVED_GEOCENTRIC
```

Source: `DATA/audits/cosmology_closure_report.json`

---

## Phase reports (historical)

- `docs/PHASE9_REPORT.md` — Planetary fidelity
- `docs/PHASE10_REPORT.md` — Barycentric foundation (if exists)
- `docs/PHASE11_REPORT.md` — Long-term validation
- `docs/PHASE12_3_REPORT.md` — ELP closure
- `docs/PHASE12_5_REPORT.md` — Solar decomposition
- `docs/PHASE8_ARCHITECTURE_REPORT.md` — Layer separation
