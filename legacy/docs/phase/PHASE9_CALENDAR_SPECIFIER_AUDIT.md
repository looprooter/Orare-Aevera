# Phase 9 — CALENDAR_SPECIFIER Foundation Audit

**Date:** 2026-06-01  
**Scope:** Architectural foundation only. No calendar redesign, no graph/resolver/COSMOLOGY changes, no UI changes.  
**Deliverables:** `CALENDAR_SPECIFIER/`, `CALENDAR_INDEXER/` (foundation), this audit.

---

## Executive summary

Phase 8E showed that **calendar policy leaked into `DYNAMIC_CYCLE_INDEXER`** because there was no formal home for calendar rules. Phase 9 introduces:

| Package | Role |
|---------|------|
| **`CALENDAR_SPECIFIER`** | Authoritative calendar geometry and policy (`calendar_v1-0-0`). No timestamps. |
| **`CALENDAR_INDEXER`** | Target layer that applies specifier rules to astronomical registry output. |

**Corrected pipeline hierarchy** (per Phase 9 note):

```
CYCLES
  ↓
EVENT_RESOLVER
  ↓
EVENT_GRAPHS
  ↓
DYNAMIC_CYCLE_INDEXER          ← astronomical instances only (target)
  ↓
CALENDAR_SPECIFIER             ← rules (parallel; not consumed by dynamic indexer)
  ↓
CALENDAR_INDEXER               ← calendar instances (target)
  ↓
CALENDAR_SYNTHESIZER
  ↓
CALENDAR_STATE
  ↓
API
  ↓
UI
```

Phase 9 **freezes the specification in documentation and constants** but **does not migrate runtime logic**. Existing behavior is unchanged; migration is explicitly deferred.

---

## What was created

| Artifact | Purpose |
|----------|---------|
| `CALENDAR_SPECIFIER/specification.py` | Machine-readable `calendar_v1-0-0` constants |
| `CALENDAR_SPECIFIER/version.py` | `calendar_v1-0-0` version parsing |
| `CALENDAR_SPECIFIER/README.md` | **Authoritative English rules** (Rules 1–9, Month Panel A–E) |
| `CALENDAR_INDEXER/instances.py` | Target schema: `CalendarDayInstance`, `CalendarRegistry` |
| `CALENDAR_INDEXER/indexer.py` | `CalendarIndexer` foundation (empty registry until migration) |
| `CALENDAR_INDEXER/README.md` | Migration plan |

### Minimal wiring (non-breaking)

- `CALENDAR_DAY_SECONDS` and `LUNAR_WEEK_MAX_COLUMNS` in legacy indexer now **reference specifier constants**
- `_illumination_label()` delegates to `illumination_label_for_column()` from specifier
- Policy comments in `DYNAMIC_CYCLE_INDEXER` point to specifier and this audit

---

## Layer responsibility matrix (target end-state)

| Layer | Creates | Must not create |
|-------|---------|-----------------|
| **CYCLES** | Angular geometry, boundary definitions | Timestamps, calendar policy |
| **EVENT_RESOLVER** | Resolved boundary timestamps | Calendar structure |
| **EVENT_GRAPHS** | Immutable event storage | Day numbers, grids, panels |
| **DYNAMIC_CYCLE_INDEXER** | Astronomical cycle instances, event intervals, zodiac/lunar **windows** from graphs | Calendar day ordinals, lunar-week grid, panel membership *(target)* |
| **CALENDAR_SPECIFIER** | Rules, constants, English spec | Timestamps, indexed instances |
| **CALENDAR_INDEXER** | Calendar days, lunar-week indices, year/month numbering per spec | Timestamps not in graphs; UI layout |
| **CALENDAR_SYNTHESIZER** | Projections (`CalendarStructure`, future `MonthPanelView`) | Rules; structure assignment |
| **CALENDAR_STATE** | Cache, `TemporalPosition` at instant | Grid generation |
| **API** | Query DTOs, pass-through render (`month_grid`) | Date arithmetic, policy |
| **UI** | Display styling | Any structural field |

---

## Part 1 — What remains in DYNAMIC_CYCLE_INDEXER (today)

*Current runtime — pending migration.*

| Item | Astronomical or calendar? | Target layer |
|------|----------------------------|--------------|
| `EventInterval` | Astronomical (generic graph partition) | **Stay** |
| `partition_events()` | Astronomical | **Stay** |
| `LunarCycleInstance` / `build_lunar_months()` | Astronomical grouping (NM→NM) | **Stay** *(or calendar indexer if spec declares lunar month as calendar concept)* |
| `ZodiacWindowInstance` / `build_zodiac_windows()` | Astronomical (ingress windows) | **Stay** |
| `SolarYearInstance` / `build_solar_years()` | **Calendar policy** (VE→VE year) | **CALENDAR_INDEXER** or stay with epoch docs |
| `EpochSegmentInstance` / `build_epoch_segment()` | **Calendar policy** (Year 0) | **CALENDAR_INDEXER** |
| `PlanetaryAspectInstance`, retrograde, orbital extremes | Astronomical enrichment | **Stay** |
| `event_layers` | Taxonomy metadata | **CYCLES** or **Synthesizer** |
| `build_zodiac_days()` | **Calendar** (SI-day ordinals) | **CALENDAR_INDEXER** |
| `assign_lunar_week_structure()` | **Calendar** (grid + panel fields) | **CALENDAR_INDEXER** |
| `ZodiacDayInstance` (calendar fields) | **Calendar** | **CALENDAR_INDEXER.CalendarDayInstance** |
| `phase_label_at`, `season_label_at` | Lookup helpers | **Stay** (graph label at t) |
| `calendar_solar_year_index_at()` | **Calendar policy** | **CALENDAR_INDEXER** lookup |

---

## Part 2 — What belongs to CALENDAR_SPECIFIER

*Frozen in `calendar_v1-0-0` — no timestamps.*

| Policy | Spec constant / doc |
|--------|---------------------|
| SI-day length (86400 s Mayan atomic) | `CALENDAR_DAY_SECONDS` — Rule 7–8 |
| Leap seconds excluded from indexing | Rule 8 |
| Solar year begins Aries ingress | `SOLAR_YEAR_START_SIGN` — Rule 1 |
| Seasonal Day-1 anchors | `SEASONAL_DAY_ONE_ANCHORS` — Rule 2 |
| Lunar month NM→NM | `LUNAR_MONTH_*` — Rule 4 |
| Lunar week quarter anchors | `LUNAR_WEEK_ANCHOR_PHASES` — Rule 3 |
| Max 8 columns per lunar week | `LUNAR_WEEK_MAX_COLUMNS` — Month Panel B |
| Illumination map cols 2–8 | `ILLUMINATION_BY_WEEK_ANCHOR` — Month Panel D |
| Solar month order Aries=1…Pisces=12 | `SOLAR_MONTH_ORDER` |
| Solar/lunar day temporal coupling | Rule 5 (English) |
| Variable lengths from transit timing | Rule 6 (English) |
| UI display-only downstream | Rule 9 (English) |
| Overflow visibility (not split rows) | Month Panel Rule E (English) |
| Version id `calendar_v1-0-0` | `version.py` |

---

## Part 3 — What belongs to CALENDAR_INDEXER

*Structure assignment consuming registry + spec — not yet implemented.*

| Output | Source rules | Source data |
|--------|--------------|-------------|
| `CalendarDayInstance.day_ordinal` | Spec Rule 7 | Zodiac window bounds + `CALENDAR_DAY_SECONDS` |
| `lunar_week_index` / `lunar_week_day_index` | Month Panel A–B | Lunar quarter spans + temporal sort |
| `lunar_phase_label` | Month Panel C–D | Phase at span start + illumination map |
| `CalendarRegistry.calendar_days` | All above | `DynamicCycleRegistry` |
| Future: explicit `LunarWeekInstance` | Month Panel A | Derived from day grouping |

**Must not** import rules except via `CalendarSpecification`.

---

## Part 4 — What belongs to CALENDAR_SYNTHESIZER

*Organize only — Category B.*

| Item | Today | Target |
|------|-------|--------|
| `CalendarStructure` | Pass-through of intervals + lunar_months | **Stay** |
| `CalendarProjector` | Copies registry subset | **Stay** |
| `panel_membership` | On `ZodiacDayInstance` in indexer | **`MonthPanelView`** projection |
| `is_overflow_prev` / `is_overflow_next` | On `ZodiacDayInstance` | **Synthesizer or API DTO** |
| Future `MonthPanelView` | Not created | Rows from `lunar_week_index`, roles from panel map |

**Must not:** assign ordinals, chunk lunar weeks, or define illumination rules.

---

## Part 5 — What remains UI-only

| Item | Layer today | Correct layer |
|------|-------------|---------------|
| Padding cells (`is_padding`) | API `month_grid` | **UI** (API may emit empty slots) |
| Overflow opacity / dashed border | AstroApp | **UI** |
| Formatted header strings | API | **UI** |
| `day_index` alias | API | **API compat** (optional) |
| Column header labels `"1"…"8"` | API | **UI** |
| Selected-day detail panel | AstroApp | **UI** |
| `lunar_row_phases.py` | API (legacy) | **Remove** after migration |

---

## Part 6 — Policy leakage inventory (Phase 8E → Phase 9 status)

| Leaked policy | Phase 8E verdict | Phase 9 action |
|---------------|------------------|----------------|
| 86400 s day partition | Yellow | **Documented** in specifier; constant wired |
| 8-column lunar week | Yellow/Red | **Documented** Month Panel B; constant wired |
| Illumination labels | Yellow | **Moved** to `illumination_label_for_column()` in specifier |
| `panel_membership` | Red | **Documented** Rule E; migration → Synthesizer |
| Overflow flags | Red | **Documented**; migration → Synthesizer/API |
| Epoch Year 0 | Green/yellow | **Documented** Rule 1 + YEAR_ZERO |
| `calendar_solar_year_index` | Yellow | **Documented**; migration → CALENDAR_INDEXER |

**Runtime location unchanged** for red/yellow items except illumination helper delegation.

---

## Part 7 — Migration phases (recommended, not executed)

| Phase | Work |
|-------|------|
| **9** *(this)* | Specifier + indexer foundation + audit |
| **10** | Move `build_zodiac_days`, `assign_lunar_week_structure` to `CalendarIndexer.index()` |
| **11** | Split `DynamicCycleRegistry`: astronomical vs `CalendarRegistry` on cache |
| **12** | Move `panel_membership` to `MonthPanelView` in synthesizer |
| **13** | Rewire `CalendarV1Builder`, API to read `CalendarRegistry` |
| **14** | Deprecate calendar fields on `ZodiacDayInstance` |

**Freeze point:** No UI or indexer behavior fixes until Phase 10+ migration is scoped.

---

## Part 8 — Dependency rules (enforced by convention)

```
DYNAMIC_CYCLE_INDEXER  ──must NOT import──►  CALENDAR_SPECIFIER  ✓ (except Phase 9 minimal constant re-export from spec into lunar_week is FROM spec TO legacy — indexer imports spec for constants only)

CALENDAR_INDEXER       ──imports──►  CALENDAR_SPECIFIER + DYNAMIC_CYCLE_INDEXER

CALENDAR_SYNTHESIZER   ──imports──►  CALENDAR_INDEXER output (target)
```

**Note:** Phase 9 allows `DYNAMIC_CYCLE_INDEXER` to import **constants** from specifier (`CALENDAR_DAY_SECONDS`, illumination helper) as a transitional bridge. Full calendar logic must not read specifier rules directly after migration — only `CALENDAR_INDEXER` may.

---

## Part 9 — Version mapping

| Legacy id | Canonical spec id | Notes |
|-----------|-------------------|-------|
| `calendar_v1.0` | `calendar_v1-0-0` | EVENT_GRAPHS metadata unchanged |
| `cosmology_v1` | engine segment `1` | Frozen physics |
| Graph files in `cosmology_v1/` | graph segment `0` | Phase 3 population |

---

## Architectural verdict

| Status | Meaning |
|--------|---------|
| **Ontology frozen** | Rules 1–9 and Month Panel A–E are authoritative in `CALENDAR_SPECIFIER/README.md` |
| **Pipeline clarified** | Astronomical vs calendar indexing separated by layer contract |
| **Runtime unchanged** | Calendar still works via legacy path; no graph or UI edits |
| **Migration explicit** | Phase 8E red/yellow items have documented target homes |

A future UI developer should read **`CALENDAR_SPECIFIER/README.md`** for *what the calendar is*, **`CALENDAR_INDEXER`** output for *indexed structure*, and ask only **how to display** — not how to organize — after migration completes.

---

*End of Phase 9 audit.*
