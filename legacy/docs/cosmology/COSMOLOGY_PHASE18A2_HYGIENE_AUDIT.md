# Phase 18A.2 — Codebase Hygiene Audit (Read-Only)

**Date:** 2026-06-01  
**Phase tag:** 18A.2  
**Mode:** Forensic architecture audit — documentation only  
**Scope:** COSMOLOGY, CALENDAR, DIVINATION, api, AstroApp, tests, docs

---

## Executive Summary

This audit establishes a baseline picture of technical debt, duplication, and architectural inconsistencies across the Aevara codebase before any cleanup phase. The live-output pipeline (`CosmicEngine → Direct → Derived → ViewModel → UI`) is structurally sound and well-tested for Phase 17, but several **documented invariants contradict runtime behavior**, and presentation layers carry **duplicated logic** that increases drift risk.

### Top findings (by severity)

| # | Finding | Priority | Risk |
|---|---------|----------|------|
| 1 | `ast_oracle_time.py` imports CALENDAR inside COSMOLOGY view_model while `no_crossover: true` is asserted in live payload and tests | **P0** | High |
| 2 | `CALENDAR.api.month_panel` imports `AstroApp.calendar_ui_v1.renderer` — engine→UI boundary inversion | **P0** | High |
| 3 | Duplicate AST time/date formatting in `observatoryAstTime.ts` and `calendarPresentation.ts` (including duplicated `MAYAN_EPOCH_MS`) | **P1** | Medium |
| 4 | Metadata resolved through 6 layers (Python registry, Python consumption, API, TS hook, TS fallbacks, TS display aliases) | **P1** | Medium |
| 5 | Phase 17D/E1/H docs still describe astronomy/astrology as placeholders despite full implementation (17I.B) | **P1** | Low |
| 6 | UI accent split: `#6cf` (calendar/tabs) vs `#8af` / `OBS_ACCENT` (observatory) | **P2** | Low |
| 7 | Dead Python shims in `COSMOLOGY/validation/*`, `COSMOLOGY/api/*`, `ephemeris/elp2000.py` | **P2** | Low |
| 8 | Test suite: 75 modules, overlapping Phase 11 forensic tests, one fully skipped module, one likely obsolete 8-column grid test | **P2** | Medium |
| 9 | Astrology platform rebuilds astronomy platform on every live poll (double CALENDAR resolution path) | **P2** | Medium |
| 10 | Unused exports: `formatAstCalendarLine` in both AST time modules | **P3** | Low |

### Subsystem health snapshot

| Subsystem | Layering | Duplication | Docs | Tests |
|-----------|----------|-------------|------|-------|
| COSMOLOGY engine | Strong (core frozen) | Low in core | Good README | Strong |
| COSMOLOGY output | Violation at view_model→CALENDAR | Moderate (rad→deg in sections) | Stale Phase 17 platform docs | Strong Phase 17 suite |
| CALENDAR | Inverted dependency to AstroApp renderer | Low in indexer | Extensive phase docs | Heavy (45 files) |
| AstroApp Observatory | Clean HTTP boundary | High (formatting, metadata) | Partially stale | Indirect via API tests |
| AstroApp Calendar | Clean TS boundary; Python UI bypasses API | Moderate (presentation) | README polling claim wrong | Architecture tests |
| DIVINATION | Isolated skeleton | N/A | None | Phase 8 only |

**Recommendation for next phase:** Address P0 boundary contradictions (document or refactor `ast_oracle_time` crossover; extract calendar renderer from CALENDAR→AstroApp inversion) before consolidation work. P1 duplication can proceed in parallel with doc updates.

---

## Architecture Diagram

### Intended layering (design target)

```mermaid
flowchart TB
  CE["CosmicEngine<br/>(COSMOLOGY/core)"]
  DM["DirectMetrics<br/>(output/direct)"]
  DR["DerivedMetrics<br/>(output/derived)"]
  VM["ViewModel<br/>(output/view_model)"]
  UI["Platform UI<br/>(AstroApp/src)"]

  CE --> DM --> DR --> VM --> UI

  style CE fill:#e8f4e8
  style UI fill:#e8f0ff
```

### Actual runtime coupling (audit findings)

```mermaid
flowchart TB
  subgraph API["api/server.py"]
    LIVE["/cosmology/live"]
    META["/cosmology/metadata/fields"]
    CALAPI["/calendar/*"]
  end

  subgraph COSMOLOGY["COSMOLOGY"]
    ENGINE["core.engine"]
    PIPE["output.pipeline"]
    VM["view_model"]
    AOT["ast_oracle_time.py"]
    OBS["observatory/*"]
  end

  subgraph CALENDAR["CALENDAR"]
    CAPI["CalendarQueryAPI"]
    MP["api.month_panel"]
    IDX["indexer.*"]
    PROJ["projection.*"]
  end

  subgraph ASTROAPP["AstroApp"]
    TS["src/ — React TS"]
    CUI["calendar_ui_v1/ — Python"]
  end

  LIVE --> PIPE --> VM --> AOT
  AOT -->|"VIOLATION"| IDX
  AOT -->|"lazy"| CAPI
  CALAPI --> CAPI

  MP -->|"VIOLATION"| CUI
  CUI --> IDX
  CUI --> PROJ

  TS -->|"HTTP only ✓"| API
  CAPI -->|"mayan_seconds_since_epoch"| ENGINE
  OBS -.->|"no import"| CALENDAR

  style AOT fill:#fdd
  style MP fill:#fdd
  style TS fill:#dfd
```

### Calendar build path (separate pipeline)

```mermaid
flowchart LR
  CE["CosmicEngine"]
  ER["EVENT_RESOLVER"]
  EG["EVENT_GRAPHS"]
  IX["INDEXERS"]
  SY["SYNTHESIZERS"]
  AR["ARTIFACTS"]

  CE --> ER --> EG --> IX --> SY --> AR
```

---

## Dead Code Inventory

| ID | Location | Why unused | Safe to remove? | Confidence | Priority | Risk | Effort | Recommendation |
|----|----------|------------|-----------------|------------|----------|------|--------|----------------|
| DC-01 | `COSMOLOGY/diagnostics/barycentric_report.py` | Zero imports outside file | Likely yes | High | P2 | Low | Small | Deprecate |
| DC-02 | `COSMOLOGY/diagnostics/frames.py` | Re-export shim, no consumers | Likely yes | High | P2 | Low | Small | Deprecate |
| DC-03 | `COSMOLOGY/ephemeris/elp2000.py` | Superseded by `elp2000_full.py` | Likely yes | High | P2 | Low | Small | Deprecate |
| DC-04 | `COSMOLOGY/engine/__init__.py` | Facade never imported; callers use `COSMOLOGY.core.engine` | Likely yes | High | P2 | Low | Small | Deprecate |
| DC-05 | `COSMOLOGY/api/__init__.py`, `COSMOLOGY/api/serialize.py` | `api/server.py` imports pipeline directly | Likely yes | High | P2 | Low | Small | Deprecate |
| DC-06 | `COSMOLOGY/validation/crosscheck.py` | Deprecated shim → `observatory.crosscheck` | Yes (after grep confirm) | High | P2 | Low | Small | Deprecate |
| DC-07 | `COSMOLOGY/validation/external_reference.py` | Deprecated shim | Yes | High | P2 | Low | Small | Deprecate |
| DC-08 | `COSMOLOGY/validation/snapshots.py` | Deprecated shim | Yes | High | P2 | Low | Small | Deprecate |
| DC-09 | `COSMOLOGY/validation/lunar_diagnostics.py` | Deprecated shim | Yes | High | P2 | Low | Small | Deprecate |
| DC-10 | `COSMOLOGY/validation/__init__.py` | Only `validation/runner.py` used by server | Partial | High | P3 | Low | Small | Leave (package marker) |
| DC-11 | `COSMOLOGY/metadata/consumption.py` | `build_field_tooltip` used in tests only; UI builds tooltips client-side | Yes for runtime | High | P2 | Low | Small | Document or Deprecate |
| DC-12 | `DIVINATION/` (4 modules) | Phase 8 skeleton; only `test_phase8_architecture.py` | Yes for production | High | P3 | Low | Small | Leave (future subsystem) |
| DC-13 | `CALENDAR/_archive/legacy_models/calendar_v1/builder.py` | Archive shim, zero imports | Yes | High | P3 | Low | Small | Leave (archive) |
| DC-14 | `AstroApp/src/lib/observatoryAstTime.ts` — `formatAstCalendarLine` | Exported, zero import sites | Yes | High | P3 | Low | Small | Deprecate |
| DC-15 | `AstroApp/src/lib/calendarPresentation.ts` — `formatAstCalendarLine` | Exported, zero import sites | Yes | High | P3 | Low | Small | Deprecate |
| DC-16 | `AstroApp/calendar_ui_v1_diagnostics/diff_report.py` | CLI-only; not imported by app | N/A (tooling) | High | P3 | Low | Small | Leave |
| DC-17 | `useLiveMayanAtomicSeconds.ts` | Removed in Phase 17H.D.4 (rAF infinite loop) | Already removed | High | — | — | — | — |
| DC-18 | `CALENDAR/_archive/deprecated_reconcilers/swas_v2_boundary_optimizer.py` | Superseded; migration scripts only | No (forensics) | Medium | P3 | Low | Small | Leave (archive) |
| DC-19 | `COSMOLOGY/accuracy/planetary_audit.py` | Audit scripts only | No (audit tooling) | Medium | P3 | Low | Small | Leave |
| DC-20 | `AstroApp/src/lib/calendarPresentation.ts` — `formatUtcClockFromMayanAtomic` | Only called by dead `formatAstCalendarLine` | Yes if DC-15 removed | Medium | P3 | Low | Small | Deprecate |

### Commented-out / abandoned experiments

| Location | Evidence | Notes |
|----------|----------|-------|
| No large commented-out blocks found in active Observatory/Calendar paths | Grep for legacy patterns | Archive dirs (`CALENDAR/_archive/`, `docs/PHASE*.md`) intentionally preserve history |
| `tests/test_calendar_swas_v2_boundary_optimizer.py` | Entire module `pytest.mark.skip` | Legacy reconciler — kept for reference |

---

## Duplicate Utility Inventory

| Category | Canonical implementation | Duplicate(s) | Call sites | Priority | Risk | Effort | Recommendation |
|----------|-------------------------|--------------|------------|----------|------|--------|----------------|
| **Mayan epoch → Date** | `COSMOLOGY/utils/constants.py` — `MAYAN_EPOCH` | `observatoryAstTime.ts`, `calendarPresentation.ts` — `MAYAN_EPOCH_MS` | MayanAtomicPanel, CalendarAstHeader, CalendarDayInspector | P1 | Medium | Medium | Consolidate (shared TS module or server-only) |
| **AST clock formatting** | `observatoryAstTime.ts` — `formatAstClock` (fractional seconds) | `calendarPresentation.ts` — `formatAstTimeUtc`, `formatUtcClockFromMayanAtomic` | Observatory vs Calendar headers | P1 | Medium | Medium | Consolidate |
| **AST calendar d/m/y** | `ast_oracle_time.py` — `resolve_ast_oracle_calendar()` | `observatoryAstTime.ts` — `computeAstCalendarDate`; `calendarPresentation.ts` — `formatAstDate`, `formatAstNowDateTime` | Server bundles `{day,month,year}`; Calendar derives from panel cells | P1 | High | Large | Document contract; optionally unify Calendar to server field |
| **Number formatting** | `observatoryFormat.ts` | `index.tsx` local `fmt(n, digits)` | Observatory vs legacy Cosmology tab | P2 | Low | Small | Consolidate |
| **Angle normalization** | `COSMOLOGY/utils/math.py` — `normalize_degrees` | `labels.ts` — private `normalizeDegrees()` | Python engine + CALENDAR; TS zodiac/moon phase | P2 | Medium | Small | Document; TS cannot import Python — consider shared spec |
| **Zodiac sign names** | `CALENDAR/events/cycles/solar_zodiac.py` — `SIGN_NAMES` | `labels.ts` — `ZODIAC_SIGNS`; `calendarPresentation.ts` — `zodiacLabelForSign` | Indexer, Observatory labels, Calendar headers | P2 | Medium | Medium | Document canonical list; consolidate TS |
| **Moon phase naming** | `labels.ts` — `moonPhaseName()` | `COSMOLOGY/observatory/runner.py` — `_moon_phase_name()`; CALENDAR phase event maps | AstronomyFieldRow, index.tsx, audits | P2 | Medium | Medium | Consolidate Python or generate from one source |
| **Metadata tooltip build** | `fieldMetadata.ts` — `buildFieldTooltip` | `consumption.py` — `build_field_tooltip` | Active TS; Python tests only | P2 | Low | Small | Deprecate Python mirror |
| **Field display names** | `field_registry.py` labels (snake_case defaults) | `astronomyDisplayNames.ts` — ~50+ aliases | AstronomyFieldRow titles | P2 | Medium | Medium | Document; consider codegen from registry |
| **Temporal metadata fallbacks** | `field_registry.py` | `observatoryTemporalMetadata.ts` — `FALLBACKS` | MayanAtomicPanel, AstronomyFieldRow when registry empty | P1 | Medium | Medium | Document sync requirement; consider build-time generation |
| **Rad→deg presentation** | Engine outputs radians | `astronomy_sections.py` uses `math.degrees()` | View model curation | P3 | Low | Small | Leave (intentional curation) |
| **Sorting helpers** | Various inline sorts in tests/scripts | No shared TS/Python sort lib | — | P3 | Low | — | Leave |

---

## Duplicate Metadata Inventory

| Primary source | Secondary source | Overlap | Drift risk | Priority | Risk | Effort | Recommendation |
|----------------|------------------|---------|------------|----------|------|--------|----------------|
| `COSMOLOGY/metadata/field_registry.py` | `observatoryTemporalMetadata.ts` FALLBACKS | `ast_oracle_time`, `utc_iso`, `julian_date` full metadata copies | **High** — explicit comment requires manual sync | P1 | Medium | Medium | Document + codegen or remove fallbacks when API always available |
| `field_registry.py` | `astronomyDisplayNames.ts` | Labels for distance, UTC, Julian Date, nested aspect fields | Medium — presentation aliases | P2 | Medium | Medium | Document |
| `field_registry.py` | `fieldMetadata.ts` | Tooltip shape, short descriptions | Low if API is sole fetch path | P2 | Low | Small | Document |
| `field_registry.py` | `consumption.py` | Identical tooltip builder logic | Low (Python unused in API) | P2 | Low | Small | Deprecate Python |
| API `/cosmology/metadata/fields` | Client `useFieldMetadata` + `resolveObservatoryFieldMetadata` | Runtime merge: registry ?? fallback | Medium | P1 | Medium | Small | Document resolution order |
| `COSMOLOGY/output/view_model/astronomy_sections.py` pruning keys | `field_registry.py` `visible_in` | Platform visibility vs curated tree | Low — complementary | P3 | Low | Small | Leave |
| Calendar TS types `types/calendar.ts` | Python calendar API responses | `mayan_atomic_s` vs `ast_mayan_atomic_s` naming | **High** for cross-subsystem clients | P1 | Medium | Medium | Document mapping table (do not rename wire keys) |

---

## Dependency Audit

### Boundary violations

| ID | Violation | Evidence | Priority | Risk | Effort | Recommendation |
|----|-----------|----------|----------|------|--------|----------------|
| DEP-01 | **View_model → CALENDAR crossover** | `ast_oracle_time.py` imports `CALENDAR.indexer.*`, `SIGN_NAMES`, lazy `CalendarQueryAPI` | P0 | High | Large | Document as intentional exception OR move resolution to CALENDAR API sidecar |
| DEP-02 | **`no_crossover: true` contradicts DEP-01** | `pipeline.py` L64; `test_cosmology_phase17b_live_output.py` L131; `api/server.py` docstring "Independent of CALENDAR" | P0 | High | Small | **Document** — update architecture flag and tests to reflect actual coupling |
| DEP-03 | **CALENDAR → AstroApp renderer inversion** | `CALENDAR/api/month_panel.py` → `AstroApp.calendar_ui_v1.renderer` | P0 | High | Large | Refactor — extract shared layout package or move renderer into CALENDAR |
| DEP-04 | **CALENDAR validation → AstroApp** | `phase11_4_distribution_audit.py` imports renderer | P1 | Medium | Medium | Refactor with DEP-03 |
| DEP-05 | **AstroApp Python UI → CALENDAR internals** | `calendar_ui_v1/month_view.py` → `build_month_projection` directly | P1 | Medium | Medium | Document — intentional for artifact parity |
| DEP-06 | **Astrology double-builds astronomy** | `observatory_sections.py`: `_build_astrology_platform` calls `_build_astronomy_platform` then `build_astrology_platform` | P2 | Medium | Small | Refactor — cache astronomy tree or build once |
| DEP-07 | **UI-side epoch math** | TS `MAYAN_EPOCH_MS` duplicates Python `MAYAN_EPOCH` | P1 | Medium | Medium | Consolidate or server-authoritative clock only |
| DEP-08 | **Presentation importing engine internals** | AstroApp TS: **none** (HTTP only) ✓ | — | — | — | Leave |
| DEP-09 | **CALENDAR → COSMOLOGY core** | Expected: `CosmicState`, `mayan_seconds_since_epoch`, `normalize_degrees` | — | — | — | Leave (upstream dependency) |
| DEP-10 | **Observatory ↔ Calendar TS imports** | **None** — separate lib modules | — | — | — | Leave |

### Circular import assessment

| Scope | Result |
|-------|--------|
| Within `COSMOLOGY/output/` | **No hard cycles** — `serialize` → `builder` one-way; `astrology_sections` → `astronomy_sections` one-way |
| COSMOLOGY view_model → CALENDAR → COSMOLOGY time | **Soft runtime cycle** — mitigated by lazy `CalendarQueryAPI` import; top-level indexer imports still load CALENDAR at import time |
| CALENDAR ↔ AstroApp calendar_ui_v1 | **Bidirectional coupling** — no ImportError loop, architectural tight coupling |

### Import chain: live AST calendar resolution

```
api/server.py
  └─ COSMOLOGY.output.pipeline.build_live_output
       └─ view_model.builder.build_view_model
            └─ observatory_sections.build_observatory_sections
                 └─ astronomy_sections.build_astronomy_platform
                      └─ ast_oracle_time.resolve_ast_oracle_calendar
                           ├─ CALENDAR.indexer.calendar.lookup.calendar_day_containing
                           ├─ CALENDAR.indexer.dynamic.lookup.calendar_solar_year_index_at
                           ├─ CALENDAR.events.cycles.solar_zodiac.SIGN_NAMES
                           └─ [lazy] CALENDAR.api.CalendarQueryAPI
```

---

## Naming Audit

### Convention summary

| Layer | Convention | Examples | Consistency |
|-------|------------|----------|-------------|
| Python modules/files | `snake_case` | `ast_oracle_time.py`, `field_registry.py` | Strong |
| Python functions | `build_*` dominant | `build_live_output`, `build_astronomy_platform`, `build_derived_metrics` | Strong — no `create_*` / `make_*` leaks in output pipeline |
| Python classes | `PascalCase` | `AstOracleCalendar`, `DirectMetrics`, `CosmicEngine` | Strong |
| Python constants | `SCREAMING_SNAKE` | `J2000_JD`, `MAYAN_EPOCH`, `SYNODIC_MONTH_DAYS` | Strong |
| TS/React files | `camelCase` / `PascalCase` components | `observatoryAstTime.ts`, `MayanAtomicPanel.tsx` | Strong |
| TS functions | `camelCase` | `formatAstClock`, `resolveObservatoryFieldMetadata` | Strong |
| TS types | `PascalCase` | `AstOracleCalendar`, `FieldMetadata` | Strong |
| API JSON keys | `snake_case` | `ast_mayan_atomic_s`, `ast_oracle_calendar`, `mayan_atomic_s` | Strong but **cross-subsystem inconsistency** (see Serialization) |
| Frozen historical | `oracle_*`, `ast_oracle_*` | Justified per Phase 18A.1 | Intentional leaks |

### Inconsistencies (document only)

| Pattern | Locations | Issue | Priority | Recommendation |
|---------|-----------|-------|----------|----------------|
| `ast_mayan_atomic_s` vs `mayan_atomic_s` | COSMOLOGY live vs Calendar API | Same axis, different wire names | P1 | Document |
| `ast_oracle_calendar` vs client `AstOracleCalendar` | Python/TS types vs user-facing "Aevaran" | Frozen key vs branding | P3 | Leave (18A.1) |
| `view_model` vs `ViewModel` vs `viewModel` | Python module vs class vs JSON | Acceptable cross-language | P3 | Leave |
| `platform` vs `presentation` | `observatory_sections` uses "platform"; docs sometimes "presentation" | Terminology drift in docs | P2 | Document |
| `Cosmology Observatory` vs `Aevaran Engine` | `observatory.tsx` title vs subtitle | Branding incomplete | P3 | Document |
| `Cosmology_v1` / `Calendar_v1` | Tab titles in `index.tsx`, `calendar.tsx` | Historical version suffix in UI | P3 | Document |
| Pluralization | `observatory_sections` vs `astronomy_sections` | Consistent `_sections` suffix | ✓ | Leave |
| Builder naming | All `build_*` in output pipeline | No `create_x`/`make_x` split | ✓ | Leave |

---

## Serialization Contract Audit

### Safe to rename (presentation/docs only)

| Identifier | Notes |
|------------|-------|
| UI labels, tooltips, subtitles | Phase 18A.1 already migrated user-visible "Oracle" → "Aevara" |
| Python/TS **internal** symbol names not on wire | e.g. future rename of `AstOracleCalendar` class (not API key) |
| Doc titles and README branding | Ongoing |

### Unsafe to rename (frozen wire/API/snapshot keys)

| Identifier | Location | Consumers |
|------------|----------|-----------|
| `ast_mayan_atomic_s` | Live view model, field registry | Observatory UI, tests, metadata |
| `ast_oracle_calendar` | `mayan_atomic` section `{day, month, year}` | MayanAtomicPanel, tests |
| `ast_oracle_time` | Field registry id (metadata, not JSON tree key) | Tooltips, temporal fallbacks |
| `mayan_atomic_s` | Calendar API top-level | `types/calendar.ts`, calendar UI |
| `start_mayan_atomic_s` / `end_mayan_atomic_s` | Calendar day cells | Calendar grid, inspector |
| `lunar_phase_event_mayan_atomic_s` | Phase event enrichment | Calendar panel |
| `oracle_epoch` | `epochs.py`, DATA artifacts | Horizons reference compatibility |
| `horizons_oracle_epoch.json` | DATA paths | Frozen filename |
| `precession_since_mayan_epoch_*` / `since_mayan_epoch_*` | Derived/view model | Renamed once; further rename breaks snapshots |
| `pipeline: cosmology_live_v1` | Live payload | Client discrimination |
| `architecture.no_crossover` | Live payload | Tests assert value — semantic drift if renamed without behavior change |
| `legacy_calendar_model_id: calendar_v1.0` | Artifact versioning | Calendar compilation |
| `legacy_event_graph_dir: cosmology_v1` | Event graph storage | Migration paths |
| Internal audit JSON keys `oracle_stage_*` | `COSMOLOGY/observatory/elp_*.py` | Historical audit artifacts in DATA |

### Historical only (preserve in archives)

| Pattern | Location |
|---------|----------|
| "Oracle" in `docs/PHASE*.md` | Phase reports |
| `Oracle_LLM` folder name | Disk path |
| `oracle-llm` Poetry package name | pyproject.toml distribution id |
| `CALENDAR._archive/**` module paths | Migration forensics |

---

## Constant Audit

| Constant | Canonical location | Duplicates | Centralized? | Priority | Recommendation |
|----------|-------------------|------------|--------------|----------|----------------|
| `MAYAN_EPOCH` / epoch instant | `COSMOLOGY/utils/constants.py` L14 | TS `MAYAN_EPOCH_MS` ×2 | **Duplicated** | P1 | Consolidate TS; document JS month 11 = Dec |
| `J2000_JD = 2451545.0` | `constants.py` | `scripts/fetch_reference_data.py`, audit JSON refs | Mostly centralized | P3 | Leave |
| `SYNODIC_MONTH_DAYS = 29.530588` | `derived/builder.py` L31 | — | Centralized in derived | P3 | Leave |
| `EARTH_ORBITAL_PERIOD_DAYS = 365.256363004` | `constants.py` | — | Centralized | P3 | Leave |
| `365.25` (approx year) | Test fixtures only | 10+ cosmology phase tests | Acceptable test literal | P3 | Leave |
| `365.2422` | Not found in active code paths | — | N/A | — | — |
| VSOP `365250.0` | `constants.py` — `VSOP_TJY` | — | Centralized | P3 | Leave |
| Sidereal ayanamsha offsets | `sidereal_frames.py` — `_J2000_AYANAMSHA_OFFSET_DEG` | — | Centralized | P3 | Leave |
| UI accent colors | `observatoryTheme.ts` — `OBS_ACCENT` rgba | `#6cf`, `#8af` hardcoded in calendar/index/layout | **Duplicated** | P2 | Consolidate theme tokens |
| UI spacing/font sizes | `OBS_TYPO` ladder | Calendar AST header ad-hoc 14–16px | Partial | P2 | Consolidate |
| Animation durations | Minimal usage | No central animation token file | N/A | P3 | Leave |
| `SECONDS_PER_DAY = 86400.0` | `constants.py` | Inline in tests | Centralized | P3 | Leave |
| Lunar week anchor phase labels | `calendarPresentation.ts` — `LUNAR_WEEK_ANCHOR_PHASE_LABELS` | CALENDAR reconciler strings | Cross-layer | P2 | Document |

### Magic numbers that should remain duplicated

| Case | Reason |
|------|--------|
| Test sample times (`365.25 * 12 years`) | Fixture isolation |
| Audit script thresholds | Forensic reproducibility |
| ELP parity expected effect sizes in observatory audits | Tied to frozen audit JSON |

---

## Testing Audit

### Suite structure

| Area | Files | Classification |
|------|------:|----------------|
| Calendar | 45 | Core calendar + Phase 11 forensic cluster |
| Cosmology Phase 17+ | 13 | Core engine output, platforms, metadata |
| Legacy phase (engine/ELP) | 10 | Regression protection |
| Cross-cutting | 7 | Architecture, barycentric, stability, validation |
| **Total** | **75** | ~500 test functions |

### Overlapping / duplicate tests

| Overlap | Files | Priority | Recommendation |
|---------|-------|----------|----------------|
| `test_indexer_v6_truth_layer` identical pattern | phase11_5, phase11_7, phase11_9 | P2 | Consolidate |
| `test_phase_anchor_integrity` variants | phase11_7, phase11_9, phase11_10 | P2 | Consolidate |
| `assert_fixed_nine_column_grid` | 5 files (phase8d, phase11_0_3, phase11_10, phase11_11, phase11_ui_canon) | P2 | Shared helper (already may exist) |
| Phase 11.17 equivalence audit | `phase11_17_production_patch_equivalence_audit.py` + `swas_v2_reconciler.py` | P2 | Dedupe runner invocation |
| Forbidden-import scans | phase6, phase11_ui_canon, phase10, architecture | P3 | Leave (different scopes) |

### Obsolete / low-value tests

| File | Issue | Priority | Recommendation |
|------|-------|----------|----------------|
| `test_calendar_swas_v2_boundary_optimizer.py` | Fully skipped — superseded | P2 | Deprecate / remove in cleanup phase |
| `test_calendar_phase8c_grid_stability.py` | Asserts **8 columns**; canon is **9** | P1 | Fix or retire |
| `test_calendar_phase7.py` | 3 tests skipped (manual resolver) | P3 | Document |
| Phase 11 forensic suite (~14 files) | Archive-style; slow | P2 | Mark `@pytest.mark.slow` |
| Audit artifact tests | Conditional skip if DATA missing | P3 | Leave |

### Coverage gaps

| Gap | Priority | Recommendation |
|-----|----------|----------------|
| No `docs/COSMOLOGY_PHASE17IA*.md` — astrology documented only in tests + code | P2 | Document |
| No AstroApp component unit tests (Observatory UI) | P2 | Document — covered indirectly via API/integration |
| `no_crossover` test does not verify absence of CALENDAR imports | P1 | Document test gap |
| Calendar TS presentation (`calendarPresentation.ts`) | P3 | Document |

### Classification by protection value

| Class | Examples | Status |
|-------|----------|--------|
| Core engine | `test_cosmic_engine.py`, `test_barycentric.py` | Active |
| Calendar | SWAS reconciler, phase11 canon | Active (some redundant) |
| View model | Phase 17B, 17H, 17IA | Active |
| UI presentation | Architecture forbidden-import tests | Indirect |
| Regression protection | Validation snapshots, long-term stability | Active (artifact-dependent) |

---

## Documentation Audit

### Current / aligned

| Document | Status |
|----------|--------|
| `README.md` | Current — Aevara branding, subsystem map |
| `docs/COSMOLOGY_PHASE18A1_NOMENCLATURE_REPORT.md` | Current |
| `COSMOLOGY/README.md`, `docs/FRAME_SYSTEMS.md`, `docs/CALENDAR_HANDOFF_PROMPT.md` | Updated per 18A.1 |
| `tests/test_cosmology_phase17ia_astrology_platform.py` | De facto astrology spec |

### Stale / contradictory

| Document | Stale claim | Current reality | Priority | Recommendation |
|----------|-------------|-----------------|----------|----------------|
| `COSMOLOGY_PHASE17D_OBSERVATORY_PLATFORMS.md` | Astronomy/astrology placeholders | Full platforms (17I.B) | P1 | Document |
| `COSMOLOGY_PHASE17E1_REACT_CONSUMPTION.md` | "Placeholder components" | Full AstronomyPlatform | P1 | Document |
| `COSMOLOGY_PHASE17E1_VIEWMODEL_MAPPING.md` | "Placeholder shells only" | Curated trees | P1 | Document |
| `COSMOLOGY_PHASE17H_ASTRONOMY_PLATFORM.md` | Old section list (time, solar_system…) | Mayan Atomic, Heliocentric, … Aspects, Earth Orientation | P1 | Document |
| `COSMOLOGY_PHASE17F_METADATA_REGISTRY.md` | "Future: Astronomy/Astrology" | Implemented | P2 | Document |
| `COSMOLOGY_PHASE17HB_HIDDEN_STATE_AUDIT.md` | Astrology "prepared for future" | 17IA tests validate curation | P2 | Document |
| `AstroApp/README.md` | "Screen refreshes every 5 seconds" | Calendar does not poll | P2 | Document |
| `api/server.py` + `pipeline.py` | "Independent of CALENDAR" / `no_crossover: true` | `ast_oracle_time` imports CALENDAR | **P0** | Document |
| `docs/PHASE*.md` (94 total in docs/) | Historical "Oracle" terminology | Intentionally preserved | P3 | Leave |

### Missing documentation

| Topic | Priority | Recommendation |
|-------|----------|----------------|
| Astrology platform (17IA/17IB) | P1 | Add phase doc |
| AST three-path date resolution (server vs Observatory vs Calendar panel) | P1 | Document |
| `ast_mayan_atomic_s` ↔ `mayan_atomic_s` mapping | P1 | Document |
| Aevaran Engine / Calendar / Atomic Time unified architecture diagram | P2 | Document |
| Sidereal frames curation (`sidereal_frames.py`) | P2 | Extend FRAME_SYSTEMS |
| Observatory performance polling contract | P3 | Document |

---

## UI Audit

### Single source of truth assessment

| Concern | Source of truth | Duplicates | Priority | Recommendation |
|---------|----------------|------------|----------|----------------|
| Observatory typography | `observatoryTheme.ts` — `OBS_TYPO` | Calendar AST header ad-hoc sizes | P2 | Consolidate |
| Observatory colors | `OBS_ACCENT*` tokens | `#8af` inline in observatory.tsx, index.tsx | P2 | Consolidate |
| Calendar/tab accent | `#6cf` in `_layout.tsx`, calendar.tsx | `CalendarSelectorBox` duplicates rgba matching OBS_ACCENT | P2 | Consolidate |
| Accordion behavior | `ObservatoryAccordion.tsx` + `sectionBoxStyle` | Consistent across Developer/Astronomy/Astrology | ✓ | Leave |
| Section headers | `AstronomyPlatform.tsx` section config | Astrology delegates to same component | ✓ | Leave |
| Tooltip pattern | Info icon + `FieldTooltipPanel` + `useFieldMetadata` | Temporal fallbacks parallel path | P1 | Document |
| Unit rendering | `formatObservatoryValueWithUnit` | Legacy `index.tsx` fmt | P2 | Consolidate |
| Precision rendering | `formatObservatoryNumber` maxFractionDigits | Field-specific overrides in display names | P3 | Leave |
| Platform selector | Shared `PlatformSelector` + `CalendarSelectorBox` | Good cross-screen reuse | ✓ | Leave |
| Screening UI | Removed from Astrology (17I.B) | Still in Developer + legacy index.tsx | ✓ | Leave (intentional) |

### Theme consistency diagram

```
Calendar tab (#6cf) ──────┐
                          ├──► Two blue accent families
Observatory (#8af/OBS_ACCENT) ──┘

Panel backgrounds: #0a0a0a (calendar) vs #050505 (accordion) — minor drift
```

---

## Performance Audit

| ID | Location | Issue type | Description | Priority | Risk | Effort | Recommendation |
|----|----------|------------|-------------|----------|------|--------|----------------|
| PERF-01 | `observatory.tsx` L58–61 | **Actual** | Full `/cosmology/live` poll every 5s; replaces entire `platforms` object | P2 | Low | Medium | Memoize platform trees; consider delta updates |
| PERF-02 | `index.tsx` L91–94 | **Actual** | Second 5s poller for Cosmology tab + validation snapshot | P2 | Medium | Small | Pause when tab inactive |
| PERF-03 | `observatory_sections.py` | **Actual** | Astrology path builds full astronomy platform then prunes — double CALENDAR resolution | P2 | Medium | Small | Refactor single build |
| PERF-04 | `CalendarAstHeader.tsx` L27–30 | **Actual** | `setInterval` 1s for UTC clock — header re-render every second | P3 | Low | Small | Leave or isolate clock subcomponent |
| PERF-05 | `calendar.tsx` | **Actual** | No refresh interval — AST date stale until navigation | P3 | Low | Small | Document (by design post-17H.D.4) |
| PERF-06 | Metadata fetch | **False positive** | Fetched once on mount — not re-fetched on poll | — | — | — | Leave |
| PERF-07 | Platform unmount | **False positive** | Inactive platforms not rendered — good | — | — | — | Leave |
| PERF-08 | No `React.memo` on Observatory tree | **Potential** | Full subtree re-render on 5s poll | P2 | Low | Medium | Refactor if profiling shows jank |
| PERF-09 | `ast_oracle_time._calendar_api()` LRU | **Potential** | Cached API singleton — good; first call loads full calendar cache | P3 | Low | Small | Leave |
| PERF-10 | Expensive formatting loops | **False positive** | No evidence of hot-path formatting loops in Observatory render | — | — | — | Leave |
| PERF-11 | Platform switching | **False positive** | Conditional render guards — low cost | — | — | — | Leave |
| PERF-12 | `useLiveMayanAtomicSeconds` rAF loop | **Resolved** | Removed 17H.D.4 — was actual infinite update bug | — | — | — | — |

---

## Technical Debt Priorities

### Master prioritization table

| ID | Category | Finding | Priority | Risk | Effort | Recommendation |
|----|----------|---------|----------|------|--------|----------------|
| DEP-01/02 | Dependency | View_model→CALENDAR vs `no_crossover` | P0 | High | Large | Document then Refactor |
| DEP-03 | Dependency | CALENDAR→AstroApp renderer inversion | P0 | High | Large | Refactor |
| META-01 | Metadata | Temporal fallbacks duplicate registry | P1 | Medium | Medium | Document / Consolidate |
| META-02 | Metadata | `mayan_atomic_s` vs `ast_mayan_atomic_s` | P1 | Medium | Medium | Document |
| DUP-01 | Duplication | AST time/date TS modules | P1 | Medium | Medium | Consolidate |
| DOC-01 | Documentation | Phase 17D/E1/H stale platform docs | P1 | Low | Medium | Document |
| DOC-02 | Documentation | `no_crossover` contradicts runtime | P0 | High | Small | Document |
| TEST-01 | Tests | `phase8c_grid_stability` 8 vs 9 columns | P1 | Medium | Small | Refactor |
| PERF-03 | Performance | Double astronomy build for astrology | P2 | Medium | Small | Refactor |
| DC-01–09 | Dead code | COSMOLOGY shims and stubs | P2 | Low | Small | Deprecate |
| UI-01 | UI | Accent color split (#6cf vs #8af) | P2 | Low | Small | Consolidate |
| DC-14/15 | Dead code | `formatAstCalendarLine` unused exports | P3 | Low | Small | Deprecate |
| DIV-01 | Subsystem | DIVINATION skeleton unused | P3 | Low | Small | Leave |

### Suggested cleanup phases (informational — not in scope for 18A.2)

1. **18B — Contract honesty:** Update architecture docs, `no_crossover` semantics, serialization mapping doc, Phase 17 platform doc refresh.
2. **18C — Presentation consolidation:** Merge AST time modules; theme tokens; metadata codegen from registry.
3. **18D — Boundary refactor:** Extract calendar renderer from CALENDAR↔AstroApp inversion; evaluate moving `ast_oracle_calendar` resolution behind Calendar API.
4. **18E — Test hygiene:** Retire skipped/obsolete tests; mark slow forensic suite; dedupe Phase 11 overlaps.
5. **18F — Dead code removal:** Remove confirmed shims after deprecation period.

---

## Appendix A — File index (audit touchpoints)

```
COSMOLOGY/output/pipeline.py
COSMOLOGY/output/view_model/ast_oracle_time.py
COSMOLOGY/output/view_model/observatory_sections.py
COSMOLOGY/output/view_model/astrology_sections.py
COSMOLOGY/output/view_model/astronomy_sections.py
COSMOLOGY/metadata/field_registry.py
COSMOLOGY/metadata/consumption.py
COSMOLOGY/utils/constants.py
CALENDAR/api/month_panel.py
CALENDAR/events/cycles/solar_zodiac.py
api/server.py
AstroApp/src/app/observatory.tsx
AstroApp/src/app/index.tsx
AstroApp/src/app/calendar.tsx
AstroApp/src/lib/observatoryAstTime.ts
AstroApp/src/lib/calendarPresentation.ts
AstroApp/src/lib/observatoryFormat.ts
AstroApp/src/lib/observatoryTheme.ts
AstroApp/src/lib/observatoryTemporalMetadata.ts
AstroApp/src/lib/astronomyDisplayNames.ts
AstroApp/src/lib/fieldMetadata.ts
AstroApp/src/components/observatory/AstronomyPlatform.tsx
AstroApp/src/components/observatory/AstrologyPlatform.tsx
AstroApp/src/components/CalendarAstHeader.tsx
tests/ (75 modules)
docs/ (94 markdown files)
```

---

## Appendix B — Explicit prohibitions honored

This phase performed **no** code modifications, renames, deletions, formatting changes, patches, TODO comments, or test updates. Output is this document only.

---

*End of Phase 18A.2 hygiene audit.*
