# Aevara — COSMOLOGY → CALENDAR Handoff

**Purpose:** Paste this document (or the **New Chat Prompt** section at the bottom) into a fresh Cursor session to begin CALENDAR development with full context.

**Repository:** `Oracle_LLM/` (repository folder on disk — Aevara product root)  
**Date closed:** Phase 13 complete — COSMOLOGY scientifically certified, `ready_for_calendar: true`  
**Test status at handoff:** 127 tests passing

---

## 1. What Aevara Is

Aevara is a **deterministic cosmic state operating system**. Given atomic time `t` (seconds since the **Mayan Epoch**), it computes a frozen snapshot of the sky and labels that moment in the Aevaran Calendar and interpretive systems.

**Core data flow:**

```
atomic time t
  → COSMOLOGY.compute_state(t)  → CosmicState   [FROZEN / COMPLETE]
  → CALENDAR.compute(state)     → CalendarState [NEXT — TO BUILD]
  → DIVINATION.interpret()  → DivinationState [skeleton]
  → AstroApp                      display only
```

**Architectural law (non-negotiable):**

| Layer | Computes | Must NOT |
|-------|----------|----------|
| **COSMOLOGY** | Physical celestial state | Calendar labels, zodiac, UI, meaning |
| **CALENDAR** | Symbolic time structures from CosmicState | Orbits, precession, nutation, ephemeris |
| **DIVINATION** | Meaning from CosmicState (+ optional CalendarState) | Change COSMOLOGY math |
| **AstroApp** | Display | Any physics or calendar logic |
| **DATA** | Store frozen JSON, coefficients, audits | Computation |
| **Observatory** (inside COSMOLOGY) | Measure vs Horizons | Modify engine math or calibrate coefficients |

Horizons DE441 is **validation-only**. No coefficient fitting. No SPICE/DE441 production backend.

---

## 2. What We Built (Phases 6–13 Summary)

### Phase 6 — Accuracy foundation
- Multi-body accuracy reports vs frozen Horizons
- Scorecard, error budget, stability at millennial years
- Artifacts: `accuracy_report.json`, `scorecard.json`, `stability_report.json`

### Phase 7 / 7.1 — Planetary pipeline unification
- **Single canonical path:** `COSMOLOGY.ephemeris.planet_pipeline.compute_vsop87b_planet_state`
- All planets (including Earth) use VSOP87B L/B/R → Cartesian ECLIPTIC_J2000 + finite-difference velocity (60 s step)
- `CosmicEngine.compute_planet_state(body, t)` is the public entry
- Tests enforce no duplicate planetary math paths

### Phase 8 — Architecture reorganization
- Split into COSMOLOGY / CALENDAR / DIVINATION / DATA / AstroApp
- All JSON artifacts migrated to `DATA/` with `DATA/paths.py` resolution
- CALENDAR and DIVINATION left as **skeletons only**
- See `docs/PHASE8_ARCHITECTURE_REPORT.md`

### Phase 9 — Planetary fidelity
- VSOP87B expanded IMCCE coefficients (`scripts/parse_vsop87d_imcce.py`)
- Planetary position score ~99.3% near-term vs Horizons

### Phase 10 — Barycentric foundation
- `CosmicEngine.compute_ssb(t)` — mass-weighted Solar System Barycenter
- `compute_body_reference_states()`, `sun_barycentric_state()`
- Validated vs Horizons SSB vectors; Sun@SSB ~116 km @ J2000

### Phase 11 — Long-term validation
- Drift grid **1600–3000 CE** vs frozen DE441 (`DATA/horizons/drift_validation/`)
- `drift_audit.json`, `accuracy_envelope.json`, `scientific_validity_statement.json`
- Outer planets show growing position error at distant epochs (documented, not fixed)

### Phase 12 — Lunar investigation
- Parallel **ELP2000_FULL** backend (research only)
- EMB utilities: `compute_emb_state()`, `compute_earth_reference_states()` (additive, not default)
- **Production lunar model unchanged: Meeus Chapter 47**

### Phase 12.1–12.3 — ELP scientific closure
- Aevaran ELP ≈ IMCCE at machine precision
- ELP does NOT beat Meeus vs Horizons (RMS Δλ ~83.8° on drift grid vs Meeus ~0.0055°)
- Raw ELP vs Horizons ~1.82° at J2000 — frame lineage gap, not implementation bug
- **ELP labeled RESEARCH_ONLY; Meeus retained for production**

### Phase 12.5 — Solar decomposition
- Sun longitude error ~**88% Earth model**
- Earth–Sun longitude correlation r ≈ 0.9997
- Primary limit: Earth heliocentric VSOP87, not aberration/frame
- Sun stored ECLIPTIC_J2000; Observatory converts to apparent-of-date for validation

### Phase 13 — Scientific closure & certification
- Documentation: `docs/COSMOLOGY_SCIENTIFIC_STATUS.md`, `VALIDATED_RANGE.md`, `LIMITATIONS.md`, `MODEL_REGISTRY.md`
- Machine audits: `cosmology_closure_report.json`, `cosmology_capabilities.json`, `cosmology_error_envelope.json`
- Generator: `scripts/generate_cosmology_closure_audit.py`
- **COSMOLOGY development cycle closed**

---

## 3. COSMOLOGY Codebase Map

```
COSMOLOGY/
├── core/
│   ├── engine.py          CosmicEngine — compute_state, compute_planet_state, compute_ssb, EMB APIs
│   ├── state.py           CosmicState, EarthOrientation (immutable dataclasses)
│   └── state_vector.py    StateVector for archives
├── ephemeris/
│   ├── planet_pipeline.py ★ canonical VSOP87B planetary path
│   ├── vsop87.py          VSOP87Backend — sun_position, moon_position, compute_state backend
│   ├── planet_velocity.py FD velocity (dt=60s)
│   ├── vsop87_data.py     coefficient tables
│   ├── elp2000_full.py    RESEARCH ONLY
│   └── base.py            BodyPosition, PlanetState
├── astronomy/
│   ├── meeus_ch47.py      ★ production Moon
│   ├── lunar.py           lunar_position_enhanced, phase, nodes
│   ├── solar_system_barycenter.py
│   └── earth_moon_barycenter.py
├── time/
│   ├── atomic_time.py     t since Mayan Epoch
│   ├── scales.py          UTC/TAI/TT/TDB/JD via compute_time_scales(t)
│   └── julian_date.py
├── orientation/
│   ├── precession.py      IAU 2006
│   ├── iau2000b.py        IAU 2000B nutation (77-term)
│   └── obliquity.py
├── observatory/           MEASURE ONLY — crosscheck, drift, ELP/solar audits, closure
├── accuracy/              Audit generators (drift, scorecard, history)
├── diagnostics/           explain.py, serialize.py → cosmic_state_to_dict
├── models/                registry.json, lunar/registry.py (recommended_lunar_model → MEEUS_CH47)
└── __init__.py            exports CosmicEngine, compute_state
```

### Production entry points

```python
from COSMOLOGY import CosmicEngine, compute_state
from COSMOLOGY.ephemeris import VSOP87Backend

engine = CosmicEngine(VSOP87Backend())
state = engine.compute_state(t)           # full CosmicState
planet = engine.compute_planet_state("mars", t)
ssb = engine.compute_ssb(t)               # additive, not in default state
```

### CosmicState fields (what CALENDAR consumes)

```python
@dataclass(frozen=True)
class CosmicState:
    t: float                          # atomic seconds since Mayan Epoch
    time: TimeScales                  # UTC, TAI, TT, TDB, JD, ISO strings
    sun: BodyPosition                 # geocentric apparent (J2000 ecliptic stored)
    moon: BodyPosition                # geocentric Meeus (J2000 ecliptic)
    earth: BodyPosition               # heliocentric VSOP87B
    planets: Dict[str, BodyPosition]  # mercury..neptune heliocentric
    lunar_phase_deg: float
    lunar_nodes: tuple[float, float]  # ascending/descending node longitudes
    orientation: EarthOrientation     # precession, nutation, obliquity
    julian_date: float

    # convenience: state.sun_longitude, state.moon_longitude
```

**BodyPosition** includes ecliptic longitude/latitude, distance, RA/Dec, Cartesian components, velocity — see `COSMOLOGY/ephemeris/base.py`.

### compute_state internal pipeline

1. `compute_time_scales(t)` → TimeScales
2. Sun: negated Earth heliocentric + light-time + Meeus aberration
3. Moon: `lunar_position_enhanced` (Meeus Ch. 47)
4. Earth + planets: `planet_pipeline.compute_vsop87b_planet_state`
5. Lunar phase + nodes from astronomy/lunar
6. Orientation: IAU 2006 precession + IAU 2000B nutation

---

## 4. Time Systems (Critical for CALENDAR)

Read **`docs/TIME_SYSTEMS.md`** before implementing calendar logic.

| Anchor | Instant | Role |
|--------|---------|------|
| **Mayan Epoch** | 2012-12-21 11:11:37 UTC | `t = 0` — calendrical atomic origin |
| **J2000.0** | 2000-01-01 12:00:00 TT (JD 2451545.0) | Ephemeris series origin — do NOT use as calendar epoch |

- Ephemeris math uses **TT** (via TAI + 32.184 s), not UTC irregularities
- UTC/leap seconds exist for civil/observer calendars only
- Winter solstice 2012 validation instant differs from Mayan Epoch by 627 ms (Observatory only)

**CALENDAR should treat `CosmicState.time` as the authoritative time-scale bundle**, not re-derive TT from scratch unless implementing Observer Calendar civil time rules.

---

## 5. Frame Systems (Critical for CALENDAR)

Read **`docs/FRAME_SYSTEMS.md`**.

- Engine stores Sun/Moon in **ECLIPTIC_J2000**
- Apparent-of-date ecliptic requires orientation pipeline (precession + nutation)
- Observatory applies frame harmonization when comparing to Horizons
- CALENDAR seasonal/solar-day logic may need apparent-of-date longitudes — derive from CosmicState + orientation, do NOT call back into COSMOLOGY engine internals

---

## 6. Measured Scientific Baseline

All numbers from frozen audits in `DATA/audits/`. Full detail in `docs/COSMOLOGY_VALIDATED_RANGE.md`.

### Recommended production models (frozen)

| Domain | Model |
|--------|-------|
| Planetary | VSOP87B |
| Lunar | MEEUS_CH47 |
| Solar | EARTH_DERIVED_GEOCENTRIC |
| Barycentric | MASS_WEIGHTED_SSB |
| Earth | VSOP87B_HELIOCENTRIC (geocenter default) |

### Key accuracy envelopes

| Domain | Metric | Value |
|--------|--------|-------|
| Moon (Meeus) | RMS Δλ drift grid | 0.00547° (~20 arcsec) |
| Moon | Max \|Δλ\| | 0.014° @ 1600 |
| Sun | J2000 Δλ | −0.0046° |
| Sun | RMS Δλ drift grid | 0.554° (Earth-dominated) |
| Planets | Near-term position score | ~99.3% |
| Jupiter | RMS position error | ~19,010 km (distant epochs) |
| SSB Sun@J2000 | Position error | ~116 km |
| SSB Earth@J2000 | Position error | ~1,001 km |

### Validated ranges

- Planetary/lunar/solar drift grid: **1600–3000 CE**
- Barycentric stability: **1000–10000 CE**

### Known limitations CALENDAR must respect

See `docs/COSMOLOGY_LIMITATIONS.md`. Summary:
- VSOP87 drift grows at distant epochs
- Sun accuracy limited by Earth model (~88%)
- Meeus is not ELP-class (but sub-arcminute vs Horizons)
- Geocenter default, not EMB
- No DE441/SPICE production backend
- Horizons validation-only

**CALENDAR should document its own accuracy assumptions relative to this envelope, not promise ephemeris precision beyond it.**

---

## 7. Peripheral Systems

### DATA/ (`DATA/paths.py`)

All non-code artifacts. Key paths:
- `DATA/audits/` — 53+ audit JSON files + Phase 13 closure
- `DATA/horizons/` — frozen DE441 geocentric exports
- `DATA/horizons/drift_validation/` — 1600–3000 grid
- `DATA/reference/` — theory_registry, J2000 vectors, ELP coefficients, manifests

### api/ (FastAPI)

- `GET /state?t=` → `compute_state` → `cosmic_state_to_dict`
- `GET /diagnostics/state?t=` → natural language explanation
- `GET /validation/snapshot/{id}` → Observatory comparison
- Bridge between COSMOLOGY and AstroApp; CALENDAR will likely need new routes later

### AstroApp/ (Expo/React Native)

- Consumes HTTP API only — no Python imports
- `src/lib/cosmicApi.ts`, `src/types/cosmic.ts`
- Presentation labels (zodiac, moon phase names) are **UI-only**, not authoritative

### DIVINATION/ (skeleton)

- `DivinationEngine.interpret(cosmic, calendar=None) -> DivinationState`
- Future: western, vedic, oracle_native systems
- Must not alter COSMOLOGY; may consume CalendarState once built

### tests/ (127 passing)

Phase-gated certification tests. CALENDAR should add `tests/test_calendar_*.py` following same patterns.

### scripts/

Audit regenerators per phase + `generate_cosmology_closure_audit.py`. Pattern: write to `DATA/audits/`, run with `PYTHONPATH=.`.

---

## 8. CALENDAR Skeleton (Starting Point)

```
CALENDAR/
├── README.md
├── __init__.py                 exports CalendarEngine, CalendarModel, CalendarState
├── core/
│   ├── engine.py               CalendarModel ABC + CalendarEngine facade
│   └── state.py                CalendarState placeholder
├── models/calendar_v1.0/
│   └── README.md                 frozen-history policy (no compute() yet)
├── reference/README.md           reserved for calendar manifests
└── Solar_T.py                    standalone simulation script (T threshold search) — NOT wired to engine
```

### Existing interfaces

```python
class CalendarModel(ABC):
    @property
    def model_id(self) -> str: ...
    def compute(self, state: CosmicState) -> CalendarState: ...

class CalendarEngine:
    def __init__(self, model: CalendarModel): ...
    def compute(self, state: CosmicState) -> CalendarState:
        return self.model.compute(state)
```

### CalendarState placeholder (to be expanded)

```python
@dataclass(frozen=True)
class CalendarState:
    model_id: str
    placeholder: bool = True
    metadata: dict[str, Any] | None = None
    # Future: year, season, month, day, solar_day, lunar_day, seasonal_day
```

### Planned calendar types (from CALENDAR/README.md)

1. **Universal Calendar** — global TT-based grid
2. **Relative Calendar** — intervals from astronomical events
3. **Observer Calendar** — location-dependent civil time (UTC, leap seconds)

### calendar_v1.0 policy (`models/calendar_v1.0/README.md`)

- Historical calendar output is **frozen** when oracle_v2 ships
- CosmicState remains source of truth for sky geometry
- Calendar models **label** time; they do not change ephemeris

---

## 9. What NOT to Change When Building CALENDAR

Do **not** modify unless explicitly requested in a CALENDAR phase that requires it:

- `CosmicEngine.compute_state()` production path
- VSOP87B coefficients or planet_pipeline
- Meeus lunar production path
- Barycentric mass-weighted SSB logic
- Observatory comparison algorithms
- `recommended_lunar_model()` production decision
- Horizons calibration or coefficient fitting

CALENDAR work should be **additive** in `CALENDAR/` (+ tests, + optional api routes, + DATA/calendar/ artifacts if needed).

---

## 10. Recommended CALENDAR Development Approach

### Principles

1. **Input is CosmicState, not raw `t`** — calendar derives from physical snapshot; allows replay and audit
2. **Versioned models** under `CALENDAR/models/calendar_v1.0/` — implement `CalendarModel` ABC
3. **Separate concerns** — Universal vs Relative vs Observer as distinct modules or model facets
4. **Use `state.time` and `state.orientation`** — don't duplicate time-scale or precession math inside CALENDAR unless implementing Observer civil time (then use COSMOLOGY.time APIs, not reimplement VSOP)
5. **Frozen history** — design calendar_v1.0 outputs to be immutable once published
6. **Test against known events** — Blue Moon 2026, winter solstice 2012, J2000 already in DATA/validation/

### Suggested first implementation targets

1. Expand `CalendarState` with real fields (year, day-of-year, solar/lunar day indices)
2. Implement `CalendarV1_0CalendarModel.compute(state)` in `CALENDAR/models/calendar_v1.0/`
3. Universal Calendar: TT/JD-based year and day-from-equinox rules using `state.sun_longitude` + orientation for apparent seasons
4. Wire test: `CalendarEngine(CalendarV1_0()).compute(engine.compute_state(t))` deterministic
5. Optional: `GET /calendar?t=` API route mirroring `/state`
6. Document accuracy assumptions relative to COSMOLOGY envelope

### Useful COSMOLOGY fields for calendar logic

- `state.time.tt`, `state.time.utc_iso`, `state.julian_date`
- `state.sun_longitude` (may need apparent-of-date correction via `state.orientation`)
- `state.moon_longitude`, `state.lunar_phase_deg`, `state.lunar_nodes`
- Reference epochs in `COSMOLOGY/reference/epochs.py` and `DATA/reference/validation_manifest.json`

---

## 11. Key Files to Read First in New Session

| Priority | File |
|----------|------|
| 1 | `docs/COSMOLOGY_SCIENTIFIC_STATUS.md` |
| 2 | `docs/TIME_SYSTEMS.md` |
| 3 | `docs/FRAME_SYSTEMS.md` |
| 4 | `CALENDAR/README.md` + `CALENDAR/models/calendar_v1.0/README.md` |
| 5 | `COSMOLOGY/core/state.py` (CosmicState shape) |
| 6 | `DATA/audits/cosmology_closure_report.json` |
| 7 | `docs/PHASE8_ARCHITECTURE_REPORT.md` |

---

## 12. New Chat Prompt (Copy Below This Line)

```
You are continuing development of Aevara (Oracle_LLM repository folder on disk).

CONTEXT: COSMOLOGY (Layer 1 — physical celestial mechanics) is COMPLETE and scientifically certified (Phase 13). 127 tests pass. Do not modify production astronomy: compute_state(), VSOP87B, Meeus lunar, barycentric logic, Observatory algorithms, or Horizons calibration.

YOUR TASK: Begin CALENDAR (Layer 2) development — convert CosmicState into CalendarState (symbolic time structures: years, seasons, months, days, solar/lunar/seasonal days).

READ FIRST:
- docs/CALENDAR_HANDOFF_PROMPT.md (this handoff — full context)
- docs/COSMOLOGY_SCIENTIFIC_STATUS.md
- docs/TIME_SYSTEMS.md
- CALENDAR/README.md and CALENDAR/models/calendar_v1.0/README.md

ARCHITECTURE RULES:
- CALENDAR consumes CosmicState; it does NOT compute orbits, precession, or nutation
- COSMOLOGY computes physical reality only; CALENDAR labels time
- Versioned models under CALENDAR/models/ (start with calendar_v1.0)
- Historical calendar output must be frozen when aevara_v2 ships
- Use state.time (TimeScales) for time-scale work; Mayan Epoch t=0 is 2012-12-21 11:11:37 UTC (NOT J2000)
- Apparent-of-date solar longitude may require state.orientation (precession/nutation) — do not modify COSMOLOGY engine for this

EXISTING SKELETON:
- CalendarModel ABC with compute(CosmicState) -> CalendarState
- CalendarEngine facade
- CalendarState placeholder (model_id, placeholder=True, metadata)

PRODUCTION COSMOLOGY BASELINE:
- Planets: VSOP87B | Moon: Meeus Ch.47 | Sun: Earth-derived geocentric | SSB: mass-weighted
- Moon RMS ~0.0055° vs Horizons; Sun error ~88% Earth model; validated 1600-3000 CE
- DATA/audits/cosmology_closure_report.json confirms ready_for_calendar: true

START BY: Reading the handoff doc, then propose/implement calendar_v1.0 CalendarModel with expanded CalendarState, tests in tests/test_calendar_*.py, following existing repo conventions (PYTHONPATH=., DATA/ for artifacts, no production COSMOLOGY changes unless explicitly required).

Windows/PowerShell: use semicolons not && for command chaining.
```

---

*Generated at Phase 13 closure. COSMOLOGY is frozen; CALENDAR development may begin.*
