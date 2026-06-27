# Oracle COSMOLOGY — Phase 10 Report

## Mission (not a rewrite)

Phase 10 adds a **barycentric foundation layer** beneath the existing heliocentric VSOP87B pipeline. No public API was removed or changed; heliocentric and geocentric outputs are identical to Phase 9.

| Layer | Status |
|-------|--------|
| `COSMOLOGY` | Additive SSB module + dual-center state vectors |
| `DATA/horizons/barycentric/` | Frozen Horizons SSB validation vectors |
| `CALENDAR/` | Untouched |
| `DIVINATION/` | Untouched |
| `AstroApp/` | Untouched |

**Preserved APIs:** `compute_state`, `compute_planet_state`, `CosmicState`, validation snapshots.

**New additive APIs:** `compute_ssb(t)`, `compute_body_reference_states(body, t)`, `sun_barycentric_state(t)`.

## Mathematical model

Heliocentric VSOP87B states place the Sun at the origin. Planetary masses μᵢ = Mᵢ/M☉ (Earth–Moon system mass for Earth) are combined with solar mass at **r** = 0:

```
r_ssb = Σ(μ_i r_i) / (1 + Σ μ_i)
v_ssb = Σ(μ_i v_i) / (1 + Σ μ_i)
```

Body barycentric (SSB-centered) coordinates:

```
r_i|ssb = r_i|sun − r_ssb
r_sun|ssb = −r_ssb
```

No Horizons fitting. No coefficient changes. Mass-weighted kinematics only.

## New modules

| Module | Role |
|--------|------|
| `COSMOLOGY/astronomy/solar_system_barycenter.py` | SSB engine |
| `COSMOLOGY/reference/planetary_masses.py` | M/M☉ and GM registry |
| `COSMOLOGY/core/state_vector.py` | `BodyReferenceStates` (helio + bary) |
| `COSMOLOGY/diagnostics/barycentric_report.py` | Human-readable SSB report |
| `COSMOLOGY/observatory/barycentric_validation.py` | Horizons SSB comparison |
| `COSMOLOGY/accuracy/barycentric_accuracy_history.py` | Append-only phase baseline |

## Validation (Horizons DE441, CENTER=500@0)

### J2000 Sun w.r.t. SSB

| Quantity | Engine | Horizons | Δ |
|----------|--------|----------|---|
| Position | 0.00767 AU | 0.00766 AU | **~116 km** |
| Velocity | — | — | **~1.2×10⁻⁶ km/s** |

### Earth barycentric (J2000)

Position error **~1,001 km** (VSOP87 Earth heliocentric + mass-weighted transform vs DE441).

## Sun displacement examples

At J2000 (engine):

- SSB offset from Sun: **0.00767 AU** (~1.15×10⁶ km)
- Dominant mass contributors: Jupiter ~71% of planetary mass in sum; Saturn ~21%
- Sun is **outside** the solar photosphere relative to SSB (expected)

## Deliverables

| Artifact | Path |
|----------|------|
| Barycentric validation | `DATA/audits/barycentric_validation_report.json` |
| Accuracy history | `DATA/audits/barycentric_accuracy_history.json` |
| Horizons SSB vectors | `DATA/horizons/barycentric/{j2000,blue_moon_2026}.json` |
| Mass registry | `COSMOLOGY/reference/planetary_masses.py` |
| Constants | `DATA/reference/constants_registry.json` |
| Theory registry | `DATA/reference/theory_registry.json` |

## Regenerate

```bash
python scripts/fetch_barycentric_reference.py --j2000
python scripts/fetch_barycentric_reference.py --blue-moon   # network
python scripts/generate_phase10_audit.py
pytest tests/test_barycentric.py tests/test_long_term_stability.py -q
```

## Remaining limitations

- Earth position uses heliocentric VSOP87 Earth, not Earth–Moon barycenter (EMB offset deferred to Phase 12).
- Pluto and asteroids not included in SSB sum (negligible mass; outer-planet dominance preserved).
- Barycentric states are **derived**; heliocentric ephemeris remains authoritative for Sun/Moon apparent paths.
- Long-term SSB drift vs DE441 not yet audited (Phase 11).

## Deferred

- Phase 11: long-term drift validation
- Phase 12: full ELP2000 lunar / EMB position
- Phase 13: optional DE441/SPICE backend
- Phase 14: calendar generation
