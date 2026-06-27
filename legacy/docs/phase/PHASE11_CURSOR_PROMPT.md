# ORACLE COSMOLOGY — PHASE 11 CURSOR PROMPT
## Long-Term Drift Validation & Scientific Characterization

> **Copy everything below the line into a new Cursor Agent session.**
> This is a **measurement campaign**, not a physics upgrade. Do not rewrite COSMOLOGY.

---

## Mission

Phase 10 completed the barycentric foundation. The engine now supports heliocentric, geocentric, and barycentric states while preserving all public APIs.

**Phase 11 asks a different question:**

> Exactly how accurate is COSMOLOGY, where does it begin to drift, and why?

Produce **quantitative, reproducible, measured** answers. No intuition. No marketing. No coefficient fitting.

---

## What This Phase Is NOT

**This is NOT a rewrite. This is NOT a new physics phase.**

Do **not**:

- Implement DE441, SPICE, or any new ephemeris backend
- Implement ELP2000 or replace Meeus Ch. 47 lunar theory
- Expand or refit VSOP87 coefficients
- Use Horizons to calibrate or modify engine calculations
- Change `compute_state`, `compute_planet_state`, `CosmicEngine`, or `VSOP87Backend` behavior
- Modify `CALENDAR/`, `DIVINATION/`, or `AstroApp/`
- Break existing validation snapshots or test suite

**Observatory measures. COSMOLOGY computes. That boundary is absolute.**

---

## Architectural Rules

1. **COSMOLOGY remains authoritative.** Frozen Horizons data in `DATA/` is validation-only.
2. **No new ephemeris models.** Measure existing VSOP87B + Meeus lunar + Phase 10 SSB layer.
3. **All findings must be reproducible.** Every audit generated from frozen reference data with provenance and checksums documented in `DATA/reference/validation_manifest.json` (update manifest after new artifacts).
4. **Append-only history.** Extend `planetary_accuracy_history.json` and `barycentric_accuracy_history.json` with a `phase11` entry. Never delete prior phase records.
5. **Reuse existing patterns.** Follow Phase 9/10 audit modules (`COSMOLOGY/accuracy/`, `COSMOLOGY/observatory/`, `scripts/generate_phase*_audit.py`).

---

## Current Baseline (do not regress)

| Metric | Phase 9/10 baseline |
|--------|---------------------|
| Planetary position accuracy | ~99% (expanded VSOP87B) |
| Sun Δλ | ≤ ~0.07° maintained |
| Moon Δλ | ≤ ~0.01° maintained |
| SSB Sun position (J2000) | ~116 km vs Horizons |
| Tests | 78 passing — must remain green |

**Stable APIs (unchanged):** `CosmicEngine`, `compute_state`, `compute_planet_state`, `VSOP87Backend`.

**Additive APIs (Phase 10, use for audits only):** `compute_ssb(t)`, `compute_body_reference_states`, `sun_barycentric_state(t)`.

---

## Priority 1 — Expanded Validation Epoch Campaign

### Epochs (12 total)

| epoch_id | utc_iso |
|----------|---------|
| `epoch_1600` | `1600-01-01T12:00:00+00:00` |
| `epoch_1700` | `1700-01-01T12:00:00+00:00` |
| `epoch_1800` | `1800-01-01T12:00:00+00:00` |
| `epoch_1900` | `1900-01-01T12:00:00+00:00` |
| `j2000` | `2000-01-01T12:00:00+00:00` |
| `oracle_epoch` | `2012-12-21T11:11:37+00:00` |
| `blue_moon_2026` | `2026-05-31T08:45:12.463000+00:00` |
| `epoch_2030` | `2030-01-01T12:00:00+00:00` |
| `epoch_2100` | `2100-01-01T12:00:00+00:00` |
| `epoch_2200` | `2200-01-01T12:00:00+00:00` |
| `epoch_2500` | `2500-01-01T12:00:00+00:00` |
| `epoch_3000` | `3000-01-01T12:00:00+00:00` |

### Storage

```
DATA/horizons/drift_validation/
├── horizons_{epoch_id}.json    # geocentric angle snapshots (OBSERVER, existing pattern)
├── vectors/{epoch_id}.json     # heliocentric J2000 vectors (CENTER 500@10)
└── manifest.json               # provenance, sha256 per file, extraction dates
```

### Implementation notes

- Extend `scripts/fetch_reference_data.py` OR create `scripts/fetch_drift_validation.py` following existing Horizons fetch patterns (`parse_ecliptic_row`, `parse_horizons_vectors`, `horizons_provenance`).
- Reuse epochs already frozen where they exist (`j2000`, `oracle_epoch`, `blue_moon_2026`, `epoch_1900`, `epoch_2030`) — copy or symlink into `drift_validation/` with manifest entry, do not re-fetch unless missing.
- Network fetch only when building missing epochs; committed JSON is the canonical frozen reference.
- Add `DATA/paths.py` property: `horizons_drift_validation`.
- Bodies per snapshot: sun, moon, mercury–neptune (match `COSMOLOGY/accuracy/report.py` `BODIES` minus pluto unless Horizons available).

---

## Priority 2 — Planetary Drift Audit

**Create:** `COSMOLOGY/accuracy/drift_audit.py`  
**Output:** `DATA/audits/drift_audit.json`

### Bodies

`sun`, `moon`, `mercury`, `venus`, `earth`, `mars`, `jupiter`, `saturn`, `uranus`, `neptune`

### Per-epoch metrics (every drift_validation epoch)

- `delta_lambda_deg` (Δλ)
- `delta_beta_deg` (Δβ)
- `delta_distance_au` (ΔR)
- `position_error_km` (heliocentric vector, from `vector_validation` logic)
- `velocity_error_km_per_s`

### Summary statistics per body

- RMS, mean, max for each metric
- `epoch_of_max_error` for position and Δλ

### Structure

```json
{
  "phase": "phase11",
  "epochs": [...],
  "per_epoch_records": [...],
  "summary_by_body": {
    "mars": {
      "delta_lambda_deg": {"rms": ..., "mean": ..., "max": ..., "epoch_of_max": "epoch_3000"},
      "position_error_km": {"rms": ..., "mean": ..., "max": ..., "epoch_of_max": "..."}
    }
  }
}
```

Reuse: `compare_body`, `_engine_body`, `build_vector_validation_report` patterns from `COSMOLOGY/accuracy/report.py` and `COSMOLOGY/observatory/vector_validation.py`.

---

## Priority 3 — Accuracy Envelope Characterization

**Output:** `DATA/audits/accuracy_envelope.json`

For each body, determine the **latest epoch** (chronological) where position error remains below:

- 100 km
- 1,000 km
- 10,000 km
- 100,000 km

If a threshold is **never exceeded** across all tested epochs, report explicitly:

```json
"threshold_100_km": {"never_exceeded": true, "max_epoch_tested": "epoch_3000", "max_error_km": 45.2}
```

If exceeded, report first crossing:

```json
"threshold_1000_km": {"first_exceeded_at": "epoch_2500", "error_km_at_crossing": 1240.5}
```

This file is the **first formal validity statement** for COSMOLOGY — measured only.

---

## Priority 4 — Barycentric Stability Audit

**Create:** `COSMOLOGY/accuracy/barycentric_stability.py`  
**Output:** `DATA/audits/barycentric_stability_report.json`

### Years to evaluate

`1000`, `1500`, `1600`, `1700`, `1800`, `1900`, `2000`, `2500`, `5000`, `10000`

Use `_t_atomic_for_year` from `COSMOLOGY/stability/report.py` (year ≥ 10000 uses backend-only path).

### Per-year record

- `sun_ssb_distance_km`
- `ssb_velocity_au_per_day` (magnitude)
- `dominant_mass_contributor`
- `planetary_mass_contributions_pct` (Jupiter/Saturn dominance)
- `finite`: bool
- `issues`: [] (discontinuities, sign inversions, explosions)

Verify: all values finite, `sun_ssb_distance_km < 0.02 * KM_PER_AU`, no NaN/Inf, `total_mass_ratio > 1.0`.

Reuse: `compute_ssb_at_time`, `barycenter_finite`, `ssb_diagnostics_dict` from `COSMOLOGY/astronomy/solar_system_barycenter.py`.

---

## Priority 5 — Earth–Moon Barycenter (EMB) Error Audit

**This phase does NOT implement EMB. It measures the cost of not having it.**

**Output:** `DATA/audits/emb_error_audit.json`

Compare at drift_validation epochs:

- Engine Earth heliocentric state (VSOP87B)
- Horizons Earth–Moon barycenter (EMB) reference where available, OR Earth heliocentric vs EMB derived from Horizons Moon offset

Quantify:

- Position delta (km) attributable to EMB vs geocenter Earth
- Velocity delta (km/s)
- Estimated effect on Sun apparent position (order-of-magnitude propagation)
- Estimated effect on SSB offset (km)

Purpose: evidence for Phase 12 prioritization. Label all EMB estimates as `reference: Horizons DE441` — not engine truth.

---

## Priority 6 — Moon Error Decomposition

**Do NOT implement ELP2000.**

**Output:** `DATA/audits/lunar_error_budget.json`

At each drift_validation epoch, record Moon Δλ, Δβ, ΔR vs Horizons.

Decompose **estimated** remaining error budget into categories (document methodology, not fitted weights):

| Category | Source module | Notes |
|----------|---------------|-------|
| `meeus_truncation` | `COSMOLOGY/astronomy/meeus_ch47` | Tables 47.A/47.B coverage |
| `missing_elp2000` | scaffold only | Expected gain if full ELP2000 (literature order-of-magnitude, not implemented) |
| `frame_transform` | precession/nutation/aberration | J2000 vs ecliptic-of-date harmonization |
| `emb_earth_proxy` | VSOP87 Earth as EMB proxy | Coupling from Priority 5 |

Goal: determine whether Phase 12 (ELP2000 + EMB) will produce **meaningful** improvements. Use measured Moon errors as anchor; estimates must be labeled `estimated` vs `measured`.

---

## Priority 7 — Observatory Drift Curves (machine-readable)

**Directory:** `DATA/audits/drift_curves/`

| File | Content |
|------|---------|
| `planetary_position_drift.json` | `{body: [{epoch_id, utc_iso, position_error_km}]}` |
| `planetary_velocity_drift.json` | `{body: [{epoch_id, velocity_error_km_per_s}]}` |
| `lunar_drift.json` | `[{epoch_id, delta_lambda_deg, delta_beta_deg, delta_distance_au}]` |
| `barycentric_drift.json` | `[{epoch_id, sun_position_error_km, earth_barycentric_error_km}]` |

Structured for future AstroApp plotting. **No charts required in this phase.**

---

## Priority 8 — Scientific Validity Statement

**Outputs:**

- `DATA/audits/scientific_validity_statement.json`
- `docs/PHASE11_VALIDITY.md`

Derived **only** from measured audit artifacts (drift_audit, accuracy_envelope, barycentric_stability, lunar_error_budget, emb_error_audit).

Must include:

- Planetary accuracy range (min/max/RMS across epochs)
- Lunar accuracy range
- Barycentric accuracy range
- Tested time span: 1600–3000 (and stability years 1000–10000)
- Known limitations (VSOP87 truncation envelope, Meeus lunar, EMB proxy, no DE441 backend)
- Explicit statement: *"These are measured validation results against frozen Horizons DE441 exports. No calibration was applied."*

Tone: scientific specification, not marketing.

---

## Priority 9 — Accuracy History Expansion

Extend (append-only):

- `DATA/audits/planetary_accuracy_history.json` — add `phase11` entry with drift epoch records
- `DATA/audits/barycentric_accuracy_history.json` — add `phase11` entry

Pattern: see `COSMOLOGY/accuracy/barycentric_accuracy_history.py` — replace same phase id on regenerate, never remove prior phases.

---

## Priority 10 — Documentation & Orchestration

**Create:**

- `docs/PHASE11_REPORT.md` — methodology, drift by body, findings, Phase 12 recommendations
- `scripts/generate_phase11_audit.py` — orchestrate all artifact writers

**Update:**

- `DATA/reference/validation_manifest.json` — register new artifacts
- `DATA/reference/reproducibility_manifest.json` — regenerate via existing helper

---

## Suggested Implementation Order

1. `DATA/paths.py` + drift epoch constants module (`COSMOLOGY/reference/drift_epochs.py` or extend `epochs.py`)
2. `scripts/fetch_drift_validation.py` — fetch/copy frozen Horizons data
3. `COSMOLOGY/accuracy/drift_audit.py`
4. `accuracy_envelope` (can live in drift_audit or separate module)
5. `COSMOLOGY/accuracy/barycentric_stability.py`
6. EMB + lunar error budget modules
7. Drift curves exporter
8. `scientific_validity_statement` synthesizer
9. History appenders
10. `generate_phase11_audit.py` + tests + docs

---

## Tests to Add

```
tests/test_phase11_drift.py
```

Minimum coverage:

- `drift_audit.json` schema and non-empty records for all 12 epochs
- `accuracy_envelope.json` has all bodies and all four thresholds
- `barycentric_stability_report.json` finite at all 10 years
- `scientific_validity_statement.json` references measured sources only
- Append-only history preserves `phase9`, `phase10` entries
- Full suite: `pytest tests -q` — all existing + new tests pass

---

## Deliverables Checklist

```
docs/PHASE11_REPORT.md
docs/PHASE11_VALIDITY.md
scripts/fetch_drift_validation.py
scripts/generate_phase11_audit.py
COSMOLOGY/accuracy/drift_audit.py
COSMOLOGY/accuracy/barycentric_stability.py
DATA/horizons/drift_validation/          (12 epoch snapshots + manifest)
DATA/audits/drift_audit.json
DATA/audits/accuracy_envelope.json
DATA/audits/barycentric_stability_report.json
DATA/audits/emb_error_audit.json
DATA/audits/lunar_error_budget.json
DATA/audits/scientific_validity_statement.json
DATA/audits/drift_curves/
  ├── planetary_position_drift.json
  ├── planetary_velocity_drift.json
  ├── lunar_drift.json
  └── barycentric_drift.json
DATA/audits/planetary_accuracy_history.json   (phase11 appended)
DATA/audits/barycentric_accuracy_history.json (phase11 appended)
DATA/reference/validation_manifest.json        (updated)
tests/test_phase11_drift.py
```

---

## Regeneration Commands (document in PHASE11_REPORT.md)

```bash
# Fetch missing drift validation epochs (network required for new epochs)
python scripts/fetch_drift_validation.py --all

# Generate all Phase 11 audits from frozen data
python scripts/generate_phase11_audit.py

# Verify
pytest tests/test_phase11_drift.py tests -q
```

---

## Success Criteria

Phase 11 is complete when:

1. All 12 drift validation epochs are frozen under `DATA/horizons/drift_validation/` with provenance
2. Drift audit quantifies Δλ, Δβ, ΔR, position, velocity for all 10 bodies across all epochs
3. Accuracy envelope states explicit km thresholds per body
4. Barycentric stability confirmed finite 1000–10000
5. EMB and lunar error budgets quantify Phase 12 justification evidence
6. Scientific validity statement is derived from measurements only
7. History files append phase11 without removing prior phases
8. 78+ existing tests still pass; new Phase 11 tests pass
9. **Zero changes** to `CALENDAR/`, `DIVINATION/`, `AstroApp/`, VSOP87 coefficients, or engine APIs

---

## Key Files to Read First

| File | Why |
|------|-----|
| `COSMOLOGY/accuracy/report.py` | Existing validation epochs, `compare_body`, scorecard |
| `COSMOLOGY/observatory/vector_validation.py` | Heliocentric vector errors |
| `COSMOLOGY/observatory/barycentric_validation.py` | SSB validation pattern |
| `COSMOLOGY/astronomy/solar_system_barycenter.py` | SSB computation |
| `scripts/fetch_reference_data.py` | Horizons fetch patterns |
| `COSMOLOGY/accuracy/planetary_accuracy_history.py` | Append-only history pattern |
| `DATA/paths.py` | Artifact path conventions |
| `docs/PHASE10_REPORT.md` | Barycentric baseline metrics |

---

## Phase 12+ Roadmap (context only — do not implement)

- **Phase 12:** ELP2000 lunar + EMB position (justified by Phase 11 lunar/EMB audits)
- **Phase 13:** Optional DE441/SPICE backend
- **Phase 14:** Calendar generation

Phase 11 evidence must make the Phase 12 go/no-go decision **data-driven**.

---

*End of Cursor prompt. Paste into Agent mode and execute sequentially.*
