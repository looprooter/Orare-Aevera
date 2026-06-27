# Phase 8E — Calendar Ontology & Authority Audit

**Date:** 2026-06-01  
**Scope:** Read-only architectural audit. No code, UI, graph, indexer, or synthesizer changes.  
**Foundational rule:**

> CYCLES define geometry.  
> EVENT_RESOLVER discovers timestamps.  
> EVENT_GRAPHS preserve truth.  
> DYNAMIC_CYCLE_INDEXER assigns structure.  
> CALENDAR_SYNTHESIZER organizes structure for consumption.  
> UI displays structure.

Every structure must be justified by upstream truth. Nothing may exist solely because a screen needs it.

---

## Executive summary

After Phase 3, the calendar stack gained a rich **indexer layer** (`DynamicCycleRegistry`) and a thin **month-panel API** (`month_grid.py`) consumed by AstroApp. Phase 8B–8D moved day ordinals and lunar-week grid placement into the indexer; Phase 8D locked `month_grid.py` as a pure renderer.

**Verdict in brief:**

| Category | Count (approx.) | Examples |
|----------|-----------------|----------|
| **Green** | Core graph-backed cycles | `ZodiacWindowInstance`, `LunarCycleInstance`, `SolarYearInstance`, `EpochSegmentInstance`, base `ZodiacDayInstance` temporal fields |
| **Yellow** | Policy structures with debatable layer | `lunar_week_index` / `lunar_week_day_index`, `lunar_phase_label` (illumination mapping), `EventInterval`, `calendar_solar_year_index` numbering |
| **Red** | Panel / grid / display artifacts in indexer | `panel_membership`, `is_overflow_prev`, `is_overflow_next`, 8-column row chunking policy |

A future UI developer can **display** indexer fields without reorganizing time, but they still need product docs to understand **why** an 8-column lunar-week row exists and **why** overflow days appear on adjacent zodiac panels — because those rules are calendar-model policy, not raw graph events.

---

## Part 1 — Full Structure Inventory

Structures introduced or expanded **after Phase 3** (EVENT_GRAPHS population). Phase 3 itself only produced immutable `BoundaryEvent` tuples per cycle in JSON storage.

| Structure | Authority source | Graph events used | Calendrical concept? | UI concept? | Correct layer |
|-----------|------------------|-------------------|----------------------|-------------|---------------|
| **`BoundaryEvent`** (stored) | EVENT_RESOLVER → EVENT_GRAPHS | All resolved boundaries | Yes (timestamp truth) | No | **EVENT_GRAPHS** |
| **`EventInterval`** | Consecutive event pairs per `cycle_id` | All populated graphs | Yes (half-open segment between boundaries) | No | **DYNAMIC_CYCLE_INDEXER** (also re-exported via CALENDAR_SYNTHESIZER for compat) |
| **`EpochSegmentInstance`** | Mayan Epoch (`t=0`) + first VE policy | `seasonal` → `vernal_equinox`; horizon start from `EVENT_GRAPHS/horizon` | Yes (Calendar Year 0) | No | **DYNAMIC_CYCLE_INDEXER** |
| **`SolarYearInstance`** | VE → VE grouping policy | `seasonal` → consecutive `vernal_equinox` | Yes (tropical solar year) | No | **DYNAMIC_CYCLE_INDEXER** |
| **`LunarCycleInstance`** *(audit name: LunarMonthInstance)* | New Moon → New Moon policy | `lunar_phase` → `new_moon` anchors; member events in `[NM_i, NM_{i+1})` | Yes (synodic lunar month) | No | **DYNAMIC_CYCLE_INDEXER** |
| **`ZodiacWindowInstance`** | Ingress → ingress windows | `solar_zodiac` → `{sign}_ingress` events | Yes (tropical zodiac occupancy) | No | **DYNAMIC_CYCLE_INDEXER** |
| **`ZodiacDayInstance`** (base) | SI-day partition policy (`86400` s) | `solar_zodiac` ingress timestamps (window bounds) | Yes (zodiac-month day ordinals) | No | **DYNAMIC_CYCLE_INDEXER** |
| **`ZodiacDayInstance.lunar_week_index`** | Lunar quarter span + 8-day row chunking | `lunar_phase` events inside each `LunarCycleInstance` (quarter breakpoints) | **Partial** — quarter spans are calendrical; 8-column rows are grid policy | **Partial** — row/column exist to feed a fixed grid | **DYNAMIC_CYCLE_INDEXER** *(policy)* — legitimacy depends on freezing `calendar_v1.0` grid rules |
| **`ZodiacDayInstance.lunar_week_day_index`** | Position in 8-day chunk (1–8) | Same as above + temporal sort order within span | Partial | **Yes** — column slot for grid | **DYNAMIC_CYCLE_INDEXER** *(yellow)* or document as calendar_v1.0 display policy |
| **`ZodiacDayInstance.lunar_phase_label`** | Quarter anchor at span start + column illumination map | `lunar_phase` label at span start; columns 2–8 from `_illumination_label()` | **Partial** — col 1 is graph phase; cols 2–8 are derived labels | **Yes** — cell subtitle text | **Yellow:** col 1 = indexer; cols 2–8 = presentation mapping (could be UI-only) |
| **`ZodiacDayInstance.panel_membership`** | Lunar-week cohabitation with zodiac panel index | Indirect: lunar week rows + zodiac window indices | **No** | **Yes** — “which month panel shows this day” | **Red** — synthesizer or UI concern unless month panel is declared part of calendar_v1.0 |
| **`ZodiacDayInstance.is_overflow_prev` / `is_overflow_next`** | Derived from `panel_membership` overflow roles | None directly | **No** | **Yes** — styling / adjacency hints | **Red** — UI or API presentation |
| **`PlanetaryAspectInstance`** | Midpoint windows between aspect peaks | Per-aspect `BoundaryEvent` graphs (Phase 7; **not in Phase 3 registry**) | Yes (aspect occupancy windows) | No | **DYNAMIC_CYCLE_INDEXER** |
| **`RetrogradeWindowInstance`** | start/end event pairing | `retrograde_*` graphs (Phase 7; not populated in Phase 3) | Yes | No | **DYNAMIC_CYCLE_INDEXER** |
| **`OrbitalExtremeInstance`** | One record per extreme event | `earth_orbital_distance`, `lunar_distance` | Yes | No | **DYNAMIC_CYCLE_INDEXER** |
| **`event_layers`** (`dict[cycle_id → layer]`) | Static `CycleKind` → layer map in CYCLES | None (schema metadata) | No | **Partial** — UI grouping taxonomy | **CYCLES metadata** or **CALENDAR_SYNTHESIZER** |
| **`DynamicCycleRegistry`** | Container for all indexer outputs | All loaded graphs | Yes | No | **DYNAMIC_CYCLE_INDEXER** |
| **`CalendarStructure`** | Projection of registry subset | None new | No | **Partial** — “presentation-ready” bundle | **CALENDAR_SYNTHESIZER** |
| **`TemporalPosition` / `TemporalState`** | Point-in-time labels from registry + graphs | `lunar_phase`, `seasonal`, `solar_zodiac` lookups | Yes (instant labels) | **Partial** — UI snapshot shape | **CALENDAR_STATE** |
| **`CalendarCache`** | Runtime bundle | All of the above | No | No | **CALENDAR_STATE** |
| **Month panel dict** (`build_month_panel`) | Indexer + presentation assembly | None new at API layer | Partial | **Yes** | **API** (pass-through + presentation) |
| **Lunar week row dict** (`lunar_weeks[]`) | `groupBy(lunar_week_index)` + 8 slots | None at render time | Partial | **Yes** | **API / UI** |
| **Padding cell dict** (`is_padding: true`) | Empty grid slot filler | None | **No** | **Yes** | **UI only** (API may emit; not calendrical) |
| **`lunar_row_phases.py`** *(legacy module)* | Duplicates illumination mapping | Was graph phase at segment start | No | **Yes** | **Deprecated** — superseded by indexer `lunar_phase_label` (Phase 8D) |

### Auxiliary grouping objects

| Object | Role | Layer |
|--------|------|-------|
| `zodiac_days_for_panel()` | Filter days by `panel_membership` | Indexer helper (uses panel fields) |
| `panel_role_for_day()` | Resolve `in_month` vs `overflow` for a panel | Indexer helper (uses panel fields) |
| `zodiac_days_for_window()` | Filter by `zodiac_window_index` | Indexer lookup (calendrical) |
| `graph_lookup_snapshot()` | Instant labels (sign, season, phase, indices) | Indexer lookup |
| `calendar_solar_year_index_at()` | Year 0 / Year N policy | Indexer lookup |
| `SIGN_NAMES` month number (`Aries=1…`) | Tropical month ordinal in solar year | CYCLES + API header |

---

## Part 2 — Field-Level Audit

### `ZodiacDayInstance`

| Field | Derived from | Would exist without AstroApp? | Calendar meaning | Display meaning |
|-------|--------------|-------------------------------|------------------|-----------------|
| `zodiac_window_index` | `ZodiacWindowInstance.cycle_index` | **Yes** | Which tropical sign month owns this day | Panel selection key |
| `day_ordinal` | Loop index in `build_zodiac_days()` (1..N per window) | **Yes** | Authoritative day number within zodiac month | Large cell numeral |
| `start_mayan_atomic_s` | `window.start + k × 86400` | **Yes** | Half-open interval start | Highlight / navigation timestamp |
| `end_mayan_atomic_s` | `min(start + 86400, window.end)` | **Yes** | Half-open interval end | Range display |
| `zodiac_sign` | Parent window sign | **Yes** | Active tropical sign | Header / cell context |
| `lunar_week_index` | Lunar quarter span overlap + 8-day chunk index | **Only if calendar_v1.0 grid policy is kept** | Row identity in lunar-week grid model | Row grouping in month panel |
| `lunar_week_day_index` | 1-based position in 8-day chunk | **Only with grid policy** | Column slot in grid model | Column position (1–8) |
| `lunar_phase_label` | Col 1: `phase_label_at` at quarter span start; cols 2–8: `_illumination_label()` | Col 1 **yes**; cols 2–8 **no** (derivable at display time) | Quarter anchor or illumination subtype | Small text inside cell |
| `is_overflow_prev` | `(zodiac_window_index - 1)` in overflow panels from `panel_membership` | **No** | None — adjacency flag | Dimmed/dashed styling hint |
| `is_overflow_next` | `(zodiac_window_index + 1)` in overflow panels | **No** | None | Styling hint |
| `panel_membership` | `_assign_panel_membership_from_lunar_weeks()` | **No** | None — visibility map for zodiac panels | Which panels render this day |

**If AstroApp were deleted tomorrow:**

| Still required | Not required |
|--------------|--------------|
| `zodiac_window_index`, `day_ordinal`, `start/end_mayan_atomic_s`, `zodiac_sign` | `panel_membership`, `is_overflow_prev`, `is_overflow_next` |
| Possibly `lunar_week_index` / `lunar_week_day_index` **if** calendar_v1.0 formally defines a lunar-week grid as part of the model | `lunar_phase_label` for columns 2–8 (could be recomputed from quarter + column at any consumer) |
| `lunar_phase_label` at column 1 **only if** the model declares per-cell phase annotation as indexed truth | Padding cells, `in_month` / `is_overflow` API flags |

### Lunar week structures (no separate dataclass)

Lunar weeks are **not** a standalone instance type. They are encoded as shared `lunar_week_index` on `ZodiacDayInstance` plus API row dicts.

| Concept | Stored where | Without AstroApp? |
|---------|--------------|-------------------|
| Row identity | `ZodiacDayInstance.lunar_week_index` | Policy-dependent |
| Column slot | `ZodiacDayInstance.lunar_week_day_index` | Policy-dependent |
| Row container | API `lunar_weeks[]` | **No** — serialization shape |
| `week_length: 8` | API constant | **No** |
| `week_index` (display order) | API renumber after sort | **No** |
| Padding slots | API `_padding_cell()` | **No** |

### `DynamicCycleRegistry`

| Field | Derived from | Without AstroApp? | Calendar meaning | Display meaning |
|-------|--------------|-------------------|------------------|-----------------|
| `cosmology_version` | Builder config | Yes | Model lineage | Footer / debug |
| `calendar_model_id` | Builder config | Yes | Model id (`calendar_v1.0`) | Footer |
| `epoch_segment` | `build_epoch_segment(seasonal)` | Yes | Year 0 interval | Year navigation |
| `lunar_months` | `build_lunar_months(lunar_phase)` | Yes | Synodic months | Overlays / queries |
| `solar_years` | `build_solar_years(seasonal)` | Yes | VE→VE years | Year navigation |
| `zodiac_windows` | `build_zodiac_windows(solar_zodiac)` | Yes | Sign occupancy months | Month navigation |
| `zodiac_days` | `build_zodiac_days` + `assign_lunar_week_structure` | Yes (possibly without lunar-week/panel fields) | Atomic day index | Grid cells |
| `intervals` | `partition_events` per graph | Yes | Generic cycle segments | Debug / analytics |
| `metadata` | Indexer version, `SIGN_NAMES` | Partial | Indexer provenance | Debug |
| `planetary_aspects` | `build_planetary_aspects` | Yes (when graphs exist) | Aspect windows | Future UI |
| `orbital_extremes` | `build_orbital_extremes` | Yes (when graphs exist) | Apsis/perigee events | Future UI |
| `retrograde_windows` | `build_retrograde_windows` | Yes (when graphs exist) | Retrograde intervals | Future UI |
| `event_layers` | `CycleKind` → layer string | **No** (taxonomy only) | None | UI layer grouping |

---

## Part 3 — Lunar Week Legitimacy Audit

### What exactly is a “lunar week” in `calendar_v1.0`?

**It is not** a traditional 7-day civil week, a lunar phase week, or an astronomically named interval in CYCLES.

**It is** an **8-slot grid row** (`LUNAR_WEEK_COLUMNS = 8`) assigned to consecutive `ZodiacDayInstance` records that overlap the same **lunar quarter span**, with optional continuation rows when a quarter span contains more than eight overlapping days.

There is **no** `LunarWeekInstance` type and **no** boundary event named “lunar week start/end.”

### Authoritative events involved

```
lunar_phase graph:
  new_moon → first_quarter → full_moon → last_quarter → (next new_moon)

LunarCycleInstance:
  [NM_i, NM_{i+1}) with all phase events inside

Lunar quarter span:
  consecutive breakpoints within one LunarCycleInstance
  (month start, each phase event, month end)
```

Implementation: `_lunar_quarter_spans()` in `lunar_week_structure.py`.

### Assignment rules (documented from code)

1. **Span selection:** For each lunar quarter span `[t_a, t_b)`, collect all `ZodiacDayInstance` days whose half-open interval overlaps the span.
2. **Ordering:** Sort by `(start_mayan_atomic_s, zodiac_window_index, day_ordinal)`.
3. **Row creation:** Chunk ordered days into blocks of **8**. Each block receives one `lunar_week_index`; within a block, `lunar_week_day_index` = 1..8 by temporal position.
4. **Phase label:** At span start, `row_phase = phase_label_at(lunar_phase, span_start)`. Column `c` gets `lunar_phase_label = _illumination_label(row_phase, c)`.
5. **Unassigned tail:** Days not placed in any quarter span (edge cases) are chunked in groups of 8 by `(zodiac_window_index, day_ordinal)` with midpoint phase lookup — fallback path.
6. **Panel membership pass:** Any day sharing a `lunar_week_index` with an in-month day for zodiac panel P is visible on P (`overflow` if from another window).

### Does it emerge naturally from NM → FQ → FM → LQ?

| Aspect | Natural from graph? | Introduced for rendering? |
|--------|---------------------|---------------------------|
| Lunar quarter spans (NM/FQ/FM/LQ breakpoints) | **Yes** | No |
| Associating SI days with quarter spans | **Partial** — overlap is time geometry; SI-day size is separate policy (`86400` s) | SI-day policy is calendrical, not lunar |
| **Exactly 8 columns per row** | **No** | **Yes** — grid convenience (~7.4 days per quarter ≈ 7–8 days, but not exact) |
| Splitting a span into multiple rows at 8 days | **No** | **Yes** — prevents wide rows in UI |
| Illumination labels for columns 2–8 | **No** | **Yes** — `_illumination_label()` mapping (Waxing/Waning Crescent/Gibbous) |
| Shared row across zodiac month boundaries | **Partial** — time spans cross ingress naturally | **Yes** — motivated by single-row month-open layout |

### Critical finding

The **lunar quarter span** is graph-legitimate. The **8-column lunar week row** is a **calendar-model display policy** frozen into the indexer during Phase 8C–8D. It is defensible as part of `calendar_v1.0` **if documented as policy** — it is **not** an emergent astronomical object.

---

## Part 4 — Overflow Legitimacy Audit

### `panel_membership: tuple[(panel_index, role)]`

| Question | Answer |
|----------|--------|
| Calendar concept? | **No.** A day belongs to exactly one zodiac window by construction (`zodiac_window_index`). |
| Synthesizer concept? | **Could be.** It is a **view index**: “render this day when showing panel P.” |
| UI concept? | **Primarily yes.** It exists because the month panel shows one zodiac window while lunar-week rows can include days from adjacent windows. |
| Without month panel? | **Would not be required.** Consumers could query `zodiac_days_for_window(P)` only and never show cross-window days. |

**Rule in code:** `_assign_panel_membership_from_lunar_weeks()` — if any day in lunar week row W belongs to panel P, all days in W are members of P (`in_month` or `overflow`).

### `is_overflow_prev` / `is_overflow_next`

| Question | Answer |
|----------|--------|
| Calendar concept? | **No.** |
| Synthesizer concept? | **Optional** denormalized hint. |
| UI concept? | **Yes** — dashed/dimmed styling for non-primary month days. |
| Without month panel? | **No.** |

Derived as: overflow on panel `(zodiac_window_index ± 1)` ⇒ flag true.

### API mirrors (`in_month`, `is_overflow`)

These are **roles** copied from `panel_membership` at API render time (`month_grid._cell_from_zodiac_day`). They are **not** stored on `ZodiacDayInstance`. Classification: **API/UI presentation**.

---

## Part 5 — Synthesizer Boundary Audit

`CALENDAR_SYNTHESIZER` today is **minimal**:

| Component | Behavior | Category |
|-----------|----------|----------|
| `partition_events` | Re-export from indexer | **A** (assigns interval indices) — lives in indexer |
| `CalendarProjector.project()` | Copies `intervals`, `lunar_months`, metadata counts into `CalendarStructure` | **B** — organizes only |
| `CalendarStructure` | Wrapper dataclass + `to_dict()` | **B** |

**Nothing in CALENDAR_SYNTHESIZER currently assigns lunar weeks, day ordinals, or panel membership.** All category-A work for calendar_v1.0 primary structures happens in **DYNAMIC_CYCLE_INDEXER**.

### Category A assignments currently in indexer (not synthesizer)

- Cycle indices (`cycle_index` on months, years, windows)
- `ZodiacDayInstance` / ordinals
- Lunar week row/column indices
- Panel membership and overflow flags
- Planetary aspect windows (midpoint-derived)
- Retrograde pairings
- Event layer map

### Leakage assessment

**UI/grid concerns leaked into indexer** during Phase 8C–8D (`panel_membership`, overflow flags, 8-column chunking, illumination column mapping). **CALENDAR_SYNTHESIZER did not absorb these** — the indexer became the catch-all for “month panel needs.”

---

## Part 6 — Target End-State Definition

Ideal frozen authority chain for **`calendar_v1.0`**:

```
CYCLES (geometry only, no timestamps)
  ↓
EVENT_RESOLVER (offline root solving)
  ↓
EVENT_GRAPHS (immutable BoundaryEvent storage)
  ↓
DYNAMIC_CYCLE_INDEXER (all calendrical structure assignment)
  ↓
CALENDAR_SYNTHESIZER (views / bundles for consumers)
  ↓
CALENDAR_STATE (cache, TemporalState)
  ↓
API (pass-through queries, optional presentation DTOs)
  ↓
UI (display only)
```

### Layer permissions

| Layer | MAY create | MAY NOT create |
|-------|------------|----------------|
| **EVENT_GRAPHS** | Timestamped boundary events; horizon metadata | Intervals, indices, day numbers, grids, panel roles |
| **DYNAMIC_CYCLE_INDEXER** | Cycle instances; SI-day partitions; **declared calendar_v1.0 policies** (year numbering, lunar month grouping, optional grid policy if frozen in model spec) | Timestamps not in graphs; UI layout padding; formatted strings; styling flags |
| **CALENDAR_SYNTHESIZER** | Read-only projections (`CalendarStructure`); panel visibility maps **if** separated from core day records; consumer-specific bundles | New timestamps; recomputed ordinals; phase inference not derivable from registry |
| **CALENDAR_STATE** | Cached registry + structure; `TemporalPosition` at instant | Grid rows; padding cells |
| **API** | JSON DTOs; sort orders for display; aliases (`day_index`) | Date arithmetic; row splitting; phase grouping; `86400` bucketing |
| **UI** | Typography, colors, opacity, dashed borders, highlight | Any structural field not in upstream DTOs |

### Recommended split (future, not this phase)

| Structure | Ideal home |
|-----------|------------|
| Core `ZodiacDayInstance` temporal + ordinal fields | Indexer |
| Lunar quarter spans | Indexer (from `LunarCycleInstance`) |
| 8-column row/column indices | Indexer **only if** frozen in `calendar_v1.0` spec; else Synthesizer view |
| `panel_membership`, overflow flags | **CALENDAR_SYNTHESIZER** or **API** |
| Padding cells, `column_labels`, formatted headers | **UI** or API presentation |
| Illumination labels cols 2–8 | **UI** or Synthesizer (derivable from quarter + column) |

---

## Part 7 — Architectural Verdict

### Green structures (unquestionably placed)

| Structure | Layer | Justification |
|-----------|-------|---------------|
| `BoundaryEvent` in EVENT_GRAPHS | EVENT_GRAPHS | Resolver output; immutable truth |
| `EpochSegmentInstance` | Indexer | YEAR_ZERO policy on `seasonal` + horizon |
| `SolarYearInstance` | Indexer | VE→VE from `seasonal` |
| `LunarCycleInstance` | Indexer | NM→NM from `lunar_phase` |
| `ZodiacWindowInstance` | Indexer | Ingress windows from `solar_zodiac` |
| `ZodiacDayInstance` core fields (`day_ordinal`, intervals) | Indexer | CALENDAR_DAY_DEFINITION policy on ingress bounds |
| `zodiac_days_for_window()` | Indexer lookup | Pure filter on calendrical ownership |
| `graph_lookup_snapshot()` | Indexer lookup | Point-in-time labels from graphs |
| `CalendarProjector` / `CalendarStructure` | Synthesizer | Pass-through organization |
| `TemporalPosition` instant labels | CALENDAR_STATE | Query snapshot, no new structure |
| Phase 8D `month_grid.py` | API | Pure renderer over indexer |

### Yellow structures (may belong elsewhere)

| Structure | Current layer | Concern | Recommended layer |
|-----------|---------------|---------|-------------------|
| `lunar_week_index` / `lunar_week_day_index` | Indexer | 8-column chunking is grid policy, not graph event | **Keep in indexer** if `calendar_v1.0` spec declares lunar-week grid; else move to Synthesizer view |
| `lunar_phase_label` (cols 2–8) | Indexer | Derived illumination map, not graph label | **Synthesizer or UI** |
| `lunar_phase_label` (col 1) | Indexer | Graph quarter at span start — legitimate | **Indexer** (or lookup at render) |
| `EventInterval` | Indexer (+ synthesizer re-export) | Generic — useful beyond UI | **Indexer** (correct) |
| `calendar_solar_year_index` (Year 0 = epoch) | Indexer lookup | Policy, not event | **Indexer** (document in YEAR_ZERO) |
| `month_number` from `SIGN_NAMES` | API header | Tropical convention Aries=1 | **Indexer metadata** or API |
| `PlanetaryAspectInstance` midpoint windows | Indexer | Assigns windows not explicit in graphs | **Indexer** (acceptable policy) or graph schema extension |
| `event_layers` | Indexer | Static taxonomy | **CYCLES** metadata |

### Red structures (exist primarily for UI / month panel)

| Structure | Current layer | Why red | Recommended layer |
|-----------|---------------|---------|-------------------|
| `panel_membership` | Indexer | Exists so month panel can show cross-window row mates | **CALENDAR_SYNTHESIZER** (`PanelView`) or API |
| `is_overflow_prev` / `is_overflow_next` | Indexer | Styling adjacency hints | **UI** (derive from role) or API DTO |
| `_illumination_label()` cols 2–8 | Indexer | Presentation taxonomy | **UI** or Synthesizer |
| `LUNAR_WEEK_COLUMNS = 8` | Indexer | Fixed grid width | **Model spec** + indexer if frozen; else Synthesizer |
| Padding cells (`is_padding`) | API | Empty grid slots | **UI only** |
| `day_index` API alias | API | Backward compatibility | **API** (acceptable) |
| Formatted header strings (`"Solar Year N"`) | API | Display copy | **UI** |
| `lunar_row_phases.py` | API (legacy) | Pre-8D UI mapping | **Remove** when consumers migrate |

---

## Success criterion assessment

| Question | Status |
|----------|--------|
| Can a new UI build without asking “how should I organize this data?” | **Mostly yes** for grid layout after Phase 8D — rows/columns come from indexer |
| Can a new UI only ask “how should I display this data?” | **Partially** — overflow/panel membership and illumination sublabels are organizational commitments embedded in indexer/API |
| Is ontology fully defined upstream? | **Partially** — core cycles and day ordinals are upstream; lunar-week grid and panel overflow are **policy structures** that blurred indexer vs presentation |

### Recommended documentation actions (docs only, future phases)

1. Add **`calendar_v1.0` Lunar Week Grid Policy** appendix referencing quarter spans + 8-column rule (formalize yellow items as model policy).
2. Split **`PanelView`** concept in spec: optional synthesizer output mapping `(zodiac_window_index → visible days + roles)` without mutating core `ZodiacDayInstance`.
3. Mark **`lunar_row_phases.py`** deprecated in API docs.
4. Update **`CALENDAR_DAY_DEFINITION.md`** to reference lunar-week fields and their policy status.

---

## Appendix — Authority chain diagram (as built today)

```mermaid
flowchart TD
  C[CYCLES geometry] --> R[EVENT_RESOLVER]
  R --> G[EVENT_GRAPHS]
  G --> I[DYNAMIC_CYCLE_INDEXER]
  I --> |zodiac_days + lunar week + panel fields| REG[DynamicCycleRegistry]
  I --> S[CALENDAR_SYNTHESIZER]
  S --> |CalendarStructure| ST[CALENDAR_STATE]
  REG --> ST
  ST --> API[CalendarQueryAPI]
  REG --> API
  API --> MG[month_grid pure renderer]
  MG --> UI[AstroApp display]
```

**Legend:** Solid calendrical truth = green. Dashed policy/UI-adjacent = yellow/red fields on `ZodiacDayInstance`.

---

*End of Phase 8E audit. No code was modified in producing this document.*
