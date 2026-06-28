# Cosmology_v1 — Codebase Guide

> **Phase 8:** JSON artifacts moved to [`../DATA/`](../DATA/README.md). This folder is **physics only** — calendar, interpretation, and UI live elsewhere. Repository folder `Oracle_LLM/` on disk is the Aevara product root; UI = [`AstroApp/`](../AstroApp/).

This document describes the **COSMOLOGY** package layout, what each folder and file is for, and how the pieces relate.

---

## What COSMOLOGY Is

COSMOLOGY is **Cosmology_v1** — the deterministic celestial state engine: given an atomic time `t` (seconds since the Mayan epoch), it computes positions, orientations, and validation metadata for the Sun, Moon, Earth, and major planets using **physically derived models** (VSOP87B, lunar theory, IAU precession/nutation), not fitted to external ephemerides.

The package follows a strict separation of concerns:

| Subsystem | Role | May modify engine math? |
|-----------|------|-------------------------|
| **Core Engine** | Compute truth | Yes (this is the source) |
| **Observatory** | Compare to NASA/JPL Horizons exports | **No** — measure only |
| **Diagnostics** | Explain and serialize for humans/APIs | **No** — format only |

Supporting layers (**accuracy**, **stability**, **reference**) produce audits, manifests, and frozen comparison data.

---

## High-Level Data Flow

```mermaid
flowchart TB
    subgraph core [Core Engine]
        T[time/ — scales and Julian date]
        E[ephemeris/ — VSOP87B pipeline]
        A[astronomy/ — lunar, frames, geometry]
        O[orientation/ — precession, nutation]
        CE[core/engine.py — CosmicEngine]
        T --> CE
        E --> CE
        A --> CE
        O --> CE
    end
    subgraph obs [Observatory]
        EXT[external_data/ — frozen Horizons JSON]
        CC[crosscheck.py — deltas]
        EXT --> CC
    end
    subgraph out [Outputs]
        ACC[accuracy/ — reports and scorecard]
        STAB[stability/ — long-range audit]
        DIAG[diagnostics/ — JSON explanations]
    end
    CE --> DIAG
    CE --> CC
    CC --> ACC
    CE --> STAB
```

**Production entry points**

- `CosmicEngine(backend).compute_state(t)` — full solar-system snapshot
- `CosmicEngine(backend).compute_planet_state(body, t)` — canonical planetary pipeline (Phase 7.1)
- `compute_state(t)` — convenience wrapper with default `VSOP87Backend`

---

## Complete File Tree

Paths are relative to `COSMOLOGY/`. Generated or fetched artifacts are marked with **[artifact]**.

```
COSMOLOGY/
├── README.md                          ← this file
├── __init__.py                        Package entry; exports CosmicEngine, CosmicState, compute_state
│
├── core/                              ★ Orchestration (Core Engine)
│   ├── engine.py                      CosmicEngine: compute_state, compute_planet_state, benchmark
│   ├── state.py                       CosmicState, EarthOrientation dataclasses
│   └── state_vector.py                StateVector — Cartesian-first vector type for archives
│
├── engine/                            Public “Core Engine” facade (re-exports core + reference epochs)
│   └── __init__.py
│
├── ephemeris/                         ★ All orbital backends and VSOP87B planetary pipeline
│   ├── __init__.py                    Lazy exports: VSOP87Backend, KeplerFallbackBackend, JPLDEBackend
│   ├── base.py                        BodyPosition, EphemerisBackend ABC
│   ├── planet_pipeline.py             ★ Canonical L/B/R → Cartesian → FD velocity (VSOP87B_FULL)
│   ├── planet_velocity.py             Central finite difference; Δt = 60 s; AU/day
│   ├── vsop87.py                      Production VSOP87Backend (delegates planets to pipeline)
│   ├── vsop87_data.py                 Truncated VSOP87 longitude series (Earth L0–L2, planets L0)
│   ├── vsop87_planet_rb_data.py       Truncated VSOP87B latitude & radius series per planet
│   ├── kepler.py                      Non-production Sun/Moon fallback; planets blocked
│   ├── jpl_de.py                      SPICE/JPL DE stub; delegates to VSOP87 when unloaded
│   └── elp2000.py                     ELP-2000 wrapper delegating planets to inner backend
│
├── astronomy/                         Shared astrometry (used by ephemeris and observatory)
│   ├── geometry.py                    Light-time, aberration, ecliptic ↔ equatorial helpers
│   ├── frame_transform.py             Precession/nutation harmonization for comparisons
│   ├── solar.py                       Solar longitude helpers (Kepler path)
│   ├── lunar.py                       Enhanced lunar position, phase, nodes
│   ├── barycenter.py                  Approximate SSB offset diagnostics
│   ├── meeus_ch47.py                  Meeus Chapter 47 lunar utilities
│   └── meeus_ch47_tables.py           Static tables (e.g. KM_PER_AU)
│
├── bodies/                            Thin accessors grouping bodies (not alternate math paths)
│   ├── planets.py                     all_planets(engine, t) via compute_planet_state
│   ├── sun.py                         Re-exports solar helpers
│   └── moon.py                        Re-exports lunar helpers
│
├── time/                              ★ Time scales and Julian date (Core Engine)
│   ├── atomic_time.py                 Mayan atomic seconds ↔ UTC datetime
│   ├── scales.py                      TT, TAI, UTC, UT1, ΔT, TimeScales dataclass
│   ├── julian_date.py                 JD, Julian century, VSOP87 τ from atomic t
│   ├── j2000.py                       J2000.0 TT helpers
│   ├── leap_seconds.py                Leap-second table and TAI−UTC
│   └── time_audit.json                [artifact] Time-system audit snapshot
│
├── orientation/                       Earth orientation (IAU models)
│   ├── precession.py                  IAU 2006 precession angles
│   ├── obliquity.py                   Mean and true obliquity
│   ├── nutation.py                    Nutation API (delegates to IAU2000B)
│   └── iau2000b.py                    IAU 2000B nutation series
│
├── utils/                             Cross-cutting constants and math
│   ├── constants.py                   J2000 JD, Mayan epoch, PLANETS tuple, orbital constants
│   ├── frames.py                      CoordinateFrame, EphemerisSource, ReferenceCenter enums
│   ├── math.py                        Angles, Kepler solver, normalization
│   └── vectors.py                     Vector3, spherical ↔ Cartesian
│
├── reference/                         ★ Frozen reference data and provenance (Core-adjacent)
│   ├── __init__.py                    Exports ReferenceEpoch, J2000, Blue Moon, etc.
│   ├── epochs.py                      Reference epoch database (roles, UTC, file links)
│   ├── validation_manifest.py         Builds validation_manifest.json with SHA-256 checksums
│   ├── reproducibility.py             reproducibility_manifest.json for core coefficient files
│   ├── theory_registry.json           [artifact] Which models implement which physics
│   ├── constants_registry.json        [artifact] Named physical constants
│   ├── validation_manifest.json       [artifact] Provenance for every external validation file
│   ├── reproducibility_manifest.json  [artifact] Checksums for reproducible inputs
│   ├── j2000_state_vectors.json       [artifact] Horizons J2000.0 heliocentric vectors + metadata
│   ├── validation_history/            [artifact] Per-phase Blue Moon validation snapshots
│   │   ├── phase3_blue_moon.json
│   │   ├── phase4_blue_moon.json
│   │   └── phase5_blue_moon.json
│   ├── horizons_vectors_sample.txt    Raw Horizons API sample (parser development)
│   └── test_eclip_*.txt               Horizons ecliptic query samples
│
├── observatory/                       ★ Validation layer (never changes engine results)
│   ├── __init__.py                    run_observatory_snapshot, snapshot registry
│   ├── runner.py                      Run engine vs external data at a snapshot epoch
│   ├── snapshots.py                   ObservatorySnapshot definitions (Blue Moon, etc.)
│   ├── crosscheck.py                  Per-body Δλ, Δβ, Δdistance vs external reference
│   ├── external_reference.py          Load frozen JSON; ExternalBodyReference types
│   ├── geocentric_planet.py           Geocentric apparent planet for Horizons OBSERVER compare
│   ├── vector_validation.py           Heliocentric x,y,z,v vs horizons_vectors/*.json
│   ├── horizons_live.py               Optional live Horizons fetch (not used in core path)
│   ├── health.py                      Observatory health / live-enable checks
│   ├── scorecard.json                 [artifact] Scorecard 2.0 subsystem accuracy scores
│   ├── vector_validation_report.json  [artifact] Position/velocity errors per body/epoch
│   └── external_data/                 [artifact] Frozen NASA/JPL Horizons DE441 exports
│       ├── horizons_j2000.json
│       ├── horizons_oracle_epoch.json
│       ├── horizons_winter_solstice_2012.json
│       ├── horizons_blue_moon_2026.json
│       ├── horizons_epoch_1900.json
│       ├── horizons_epoch_2030.json
│       ├── blue_moon_2026.json
│       ├── winter_solstice_2012.json
│       ├── blue_moon_timestamp_provenance.json
│       └── horizons_vectors/          Heliocentric J2000 vectors (AU, AU/day)
│           ├── j2000.json
│           ├── oracle_epoch.json
│           ├── winter_solstice_2012.json
│           ├── blue_moon_2026.json
│           ├── epoch_1900.json
│           └── epoch_2030.json
│
├── accuracy/                          ★ Accuracy audit (Phase 6+) — measurement only
│   ├── __init__.py
│   ├── report.py                      Build accuracy_report.json, SUMMARY.md, scorecard
│   ├── planetary_audit.py             Write planetary_audit.json (pre/post Phase 7)
│   ├── error_budget.py                Structured error budget JSON
│   ├── accuracy_report.json           [artifact] Full multi-epoch, multi-body deltas
│   ├── planetary_audit.json           [artifact] Pipeline source documentation per planet
│   ├── error_budget.json              [artifact] Error budget breakdown
│   └── SUMMARY.md                     [artifact] Human-readable accuracy summary
│
├── stability/                         Long-term structural stability (finite values, sane ranges)
│   ├── __init__.py
│   ├── report.py                      Audit years 1000–10000; write stability_report.json
│   └── stability_report.json          [artifact] Per-epoch stability findings
│
├── diagnostics/                       ★ Human-readable explanations (no math changes)
│   ├── __init__.py
│   ├── explain.py                     Natural-language CosmicState explanation
│   ├── serialize.py                   cosmic_state_to_dict for JSON APIs
│   ├── lunar.py                       Lunar pipeline diagnostic breakdown
│   ├── metadata.py                    Frame/source metadata helpers
│   └── frames.py                      Diagnostics-facing frame labels
│
├── api/                               Thin API serialization layer
│   ├── __init__.py
│   └── serialize.py                   Re-export cosmic_state_to_dict
│
└── validation/                        **Legacy shim** → forwards to observatory/
    ├── __init__.py
    ├── runner.py                      (if present) legacy; prefer observatory.runner
    ├── snapshots.py
    ├── crosscheck.py
    ├── external_reference.py
    ├── lunar_diagnostics.py
    └── external_data/
        └── blue_moon_2026.json        Legacy copy; canonical data under observatory/
```

**Outside COSMOLOGY but tightly coupled** (repository root):

```
scripts/
├── fetch_reference_data.py      Download/freeze Horizons JSON, J2000 archive, vectors, manifest
├── fetch_horizons_snapshot.py   Single-snapshot Horizons helper
├── parse_vsop87d_imcce.py       Parse IMCCE VSOP87B → vsop87_planet_rb_data.py
├── generate_phase6_audit.py     Regenerate Phase 6 artifacts
└── generate_phase7_audit.py     Planetary audit + vector report + accuracy + scorecard

docs/
├── TIME_SYSTEMS.md
├── FRAME_SYSTEMS.md
├── PHASE4_REPORT.md … PHASE7_1_REPORT.md   Phase completion notes

tests/
├── test_cosmic_engine.py
├── test_planet_pipeline_unification.py     Phase 7.1 enforcement
├── test_phase6_audit.py
├── test_phase7_planetary.py
└── …
```

---

## Subsystem Guide (Detailed)

### 1. `core/` — The conductor

| File | Purpose |
|------|---------|
| `engine.py` | **`CosmicEngine`**: wires time scales, ephemeris backend, orientation, and bodies into one `CosmicState`. Exposes **`compute_planet_state`** as the only supported planetary entry (Phase 7.1). |
| `state.py` | Immutable snapshot: `sun`, `moon`, `earth`, `planets` dict, lunar phase, nodes, `EarthOrientation`, JD. |
| `state_vector.py` | `StateVector` dataclass for archives where Cartesian + explicit `origin`/`frame`/`source` matter. |

**Dependency rule:** `core` should not import `observatory` or `diagnostics` on the hot computation path.

---

### 2. `ephemeris/` — Where positions come from

This is the largest **Core Engine** module group.

#### Production path (planets)

All major planets and Earth use **`planet_pipeline.py`**:

1. **`evaluate_vsop87b_lbr`** — full longitude, latitude, radius (VSOP87B truncated coefficients).
2. **`position_from_lbr`** — heliocentric Cartesian AU in **ECLIPTIC_J2000**.
3. **`compute_vsop87b_planet_state`** — attaches velocity via **`planet_velocity.py`** (central difference, 60 s, AU/day).
4. Output tagged **`VSOP87B_FULL`** via `PlanetState` → `BodyPosition`.

`vsop87.py` implements `VSOP87Backend`: Sun (geocentric apparent from Earth + light-time/aberration), Moon (via `astronomy.lunar`), and **`compute_planet_state`** delegation.

#### Coefficient data

| File | Contents |
|------|----------|
| `vsop87_data.py` | Earth L/B/R series; per-planet **L0** longitude terms. |
| `vsop87_planet_rb_data.py` | Per-planet **B0–B1**, **R0–R1** from IMCCE VSOP87B (via repo script). |

#### Alternate backends (not production for planets)

| File | Role |
|------|------|
| `kepler.py` | `KeplerFallbackBackend` — Sun/Moon only; **raises** on planetary calls. |
| `jpl_de.py` | Future SPICE/JPL DE; currently delegates to VSOP87. |
| `elp2000.py` | Lunar ephemeris adapter; planets pass through wrapped backend. |
| `base.py` | `BodyPosition` (scalar + vector fields), `EphemerisBackend` interface. |

---

### 3. `astronomy/` — Physics helpers

Not a second ephemeris — shared building blocks:

- **`lunar.py`** — Production Moon (Meeus/ELP-style enhanced path).
- **`frame_transform.py`** — Compare engine J2000 to Horizons ecliptic-of-date (Observatory).
- **`geometry.py`** — Aberration, light-time, coordinate conversions.
- **`barycenter.py`** — Optional SSB offset estimates for diagnostics.
- **`meeus_ch47*.py`** — Lunar tables and utilities.

---

### 4. `bodies/` — Naming convenience

Small module that **does not** implement alternate formulas:

- **`planets.py`** — `{mercury…neptune} → engine.compute_planet_state(...).to_body_position()`.
- **`sun.py`**, **`moon.py`** — Re-export astronomy functions for older import paths.

---

### 5. `time/` — Atomic time → TT → JD

Cosmology_v1 uses **`t`** = seconds since the **Mayan epoch** (2012-12-21 11:11:37 UTC), distinct from **J2000.0 TT** (mathematical ephemeris origin).

| File | Role |
|------|------|
| `atomic_time.py` | Convert UTC ↔ `t`. |
| `scales.py` | Full `TimeScales` (TT, TAI, UTC, UT1, ΔT). |
| `julian_date.py` | JD and VSOP87 τ. |
| `j2000.py` | TT-centric J2000 helpers. |
| `leap_seconds.py` | Leap-second table. |

See also **`docs/TIME_SYSTEMS.md`** at repo root.

---

### 6. `orientation/` — Earth orientation

IAU 2006 precession + IAU 2000B nutation + obliquity, bundled into `CosmicState.orientation`.

---

### 7. `utils/` — Shared types

- **`constants.py`** — `PLANETS`, `J2000_JD`, `MAYAN_EPOCH`, etc.
- **`frames.py`** — `CoordinateFrame`, `EphemerisSource` (includes `VSOP87B_FULL`), `ReferenceCenter`.
- **`vectors.py`** — `Vector3`, spherical/Cartesian.
- **`math.py`** — Angle normalization, Kepler (used by non-production Kepler backend).

---

### 8. `reference/` — Truth-adjacent archives

Immutable or slowly changing **reference** material:

| Asset | Purpose |
|-------|---------|
| `epochs.py` | Code-first registry: J2000, Mayan epoch, Winter Solstice 2012, Blue Moon 2026, etc. |
| `j2000_state_vectors.json` | Canonical J2000.0 state vectors from Horizons + checksum metadata. |
| `theory_registry.json` | Documents VSOP87B, lunar model, velocity FD method. |
| `constants_registry.json` | Named constants for audits. |
| `validation_manifest.json` | Per-file checksum + Horizons query provenance. |
| `validation_history/` | Historical phase comparison records. |

**`validation_manifest.py`** / **`reproducibility.py`** are the generators; run via `scripts/fetch_reference_data.py`.

---

### 9. `observatory/` — External comparison only

| File | Purpose |
|------|---------|
| `runner.py` | Run engine at snapshot time; compare to frozen external JSON. |
| `crosscheck.py` | Compute deltas; optional frame harmonization for Sun. |
| `geocentric_planet.py` | Express heliocentric pipeline states as geocentric for OBSERVER-style Horizons JSON. |
| `vector_validation.py` | 3D position and velocity vs `horizons_vectors/*.json`. |
| `external_reference.py` | Parse frozen Horizons body records. |
| `snapshots.py` | Named validation events (Blue Moon, solstice, etc.). |
| `horizons_live.py` | Live API (optional; not part of deterministic core). |

**`external_data/`** must be treated as **read-only truth from JPL** — never fed back into VSOP coefficients.

---

### 10. `accuracy/` — Scientific audit outputs

| File | Purpose |
|------|---------|
| `report.py` | Multi-epoch `accuracy_report.json` + Scorecard 2.0 (`sun_accuracy`, `moon_accuracy`, `planetary_position_accuracy`, `planetary_velocity_accuracy`). |
| `planetary_audit.py` | Documents pipeline sources in `planetary_audit.json`. |
| `error_budget.py` | Structured uncertainty/error budget artifact. |

Regenerate: `python scripts/generate_phase7_audit.py`.

---

### 11. `stability/` — Long-range sanity

`report.py` evaluates `compute_state` at historical/future Julian year noons (1000–10000) and records finiteness, latitude bounds, and distance plausibility in **`stability_report.json`**.

---

### 12. `diagnostics/` and `api/` — Presentation

| Module | Role |
|--------|------|
| `diagnostics/explain.py` | Human-readable narrative of a `CosmicState`. |
| `diagnostics/serialize.py` | JSON-safe dict (bodies, time scales, orientation). |
| `diagnostics/lunar.py` | Step-by-step lunar pipeline diagnostics. |
| `api/serialize.py` | Same serialization for external API consumers. |

---

### 13. `validation/` — Legacy alias

Historical import path (`COSMOLOGY.validation.*`). New code should use **`COSMOLOGY.observatory`**. The shim re-exports snapshot runners and aliases `VALIDATION_SNAPSHOTS` → `OBSERVATORY_SNAPSHOTS`.

---

### 14. `engine/` — Package facade

Re-exports `CosmicEngine`, `CosmicState`, `REFERENCE_EPOCHS`, and `compute_state` under the name **“Core Engine”** for documentation clarity. Implementation still lives in **`core/`**.

---

## Architectural Rules (Read Before Changing Code)

1. **Core Engine is authoritative** — Observatory and diagnostics only measure or explain.
2. **No calibration** — Horizons data never tunes VSOP coefficients.
3. **One planetary pipeline** — `compute_planet_state` → `planet_pipeline.compute_vsop87b_planet_state`.
4. **Frozen validation** — Compare against `observatory/external_data/`, not live JPL, in CI and audits.
5. **Explicit frames** — Heliocentric J2000 for vectors; geocentric apparent for traditional λ/β Horizons OBSERVER exports.

---

## Typical Workflows

| Goal | Where to look |
|------|----------------|
| Compute sky at time `t` | `core/engine.py`, `ephemeris/vsop87.py` |
| Understand planetary pipeline | `ephemeris/planet_pipeline.py`, `docs/PHASE7_1_REPORT.md` |
| Refresh Horizons reference files | `scripts/fetch_reference_data.py` |
| Regenerate scorecard / accuracy | `scripts/generate_phase7_audit.py`, `accuracy/report.py` |
| Add a validation epoch | `reference/epochs.py`, `accuracy/report.py` VALIDATION_EPOCHS, fetch script |
| Parse new VSOP87B terms | `scripts/parse_vsop87d_imcce.py` → `vsop87_planet_rb_data.py` |
| Frame comparison logic | `astronomy/frame_transform.py`, `docs/FRAME_SYSTEMS.md` |

---

## Phase Documentation (Repository Root)

| Document | Topic |
|----------|--------|
| `docs/PHASE5_REPORT.md` | Horizons snapshots, frame harmonization |
| `docs/PHASE6_REPORT.md` | Accuracy audit, stability, scorecard |
| `docs/PHASE7_REPORT.md` | Planetary L/B/R, vectors, velocity, epochs 1900/2030 |
| `docs/PHASE7_1_REPORT.md` | Pipeline unification |
| `docs/TIME_SYSTEMS.md` | Mayan atomic time vs TT vs UTC |
| `docs/FRAME_SYSTEMS.md` | J2000 vs ecliptic-of-date |

---

## Suggested Reading Order (New Contributors)

1. This README (structure and rules).
2. `core/engine.py` + `ephemeris/planet_pipeline.py` (how state is produced).
3. `ephemeris/vsop87.py` + `astronomy/lunar.py` (Sun/Moon).
4. `observatory/crosscheck.py` + `accuracy/report.py` (how validation is reported).
5. `reference/epochs.py` + `observatory/external_data/` (what “truth external” means).

---

## Glossary

| Term | Meaning in COSMOLOGY |
|------|----------------------|
| **Mayan epoch** | `t = 0` at 2012-12-21 11:11:37 UTC (calendrical anchor). |
| **J2000.0 TT** | JD 2451545.0 — mathematical origin for VSOP/IAU series. |
| **VSOP87B_FULL** | Production planetary pipeline source tag (L+B+R+velocity). |
| **Observatory** | Validation subsystem; frozen Horizons JSON only in audits. |
| **Atomic time `t`** | Seconds since Mayan epoch used internally by `CosmicEngine`. |

---

*Last aligned with Phase 7.1 (planetary pipeline unification). Update this README when folders are reorganized.*
