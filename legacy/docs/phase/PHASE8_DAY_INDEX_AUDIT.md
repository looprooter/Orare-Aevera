# Phase 8A — Calendar Day Index Authority Audit

**Date:** 2026-06-01  
**Scope:** Read-only audit. No fixes, UI changes, graph regeneration, or indexer changes.  
**Foundational rule under test:** downstream layers may organize events but must not alter or invent them.

---

## Executive summary

**Month day numbering (`day_index`) is not authoritative today.** It is **invented and computed inside `CALENDAR/API/month_grid.py`**, not stored in EVENT_GRAPHS, DYNAMIC_CYCLE_INDEXER, or CALENDAR_STATE.

The AstroApp calendar UI is a **passthrough**: it renders `day.day_index` from the API without recomputation. All inference, clamping, and anchor selection (start vs midpoint) live in `month_grid.py`.

Upstream truth stops at **continuous zodiac window boundaries** (`ZodiacWindowInstance.start` / `.end` from `solar_zodiac` ingress events) and **lunar phase breakpoints** (from `lunar_phase` events). Neither layer defines “day 1 … day N of this zodiac month.”

A full-registry audit (444 zodiac windows) shows that the current lunar-week grid path fails strict day-index integrity on **~93% of months**. Recent UI-facing fixes (midpoint → start → hybrid anchor + `max(1, …)` clamp) improved appearance but **compensate for missing upstream structure**, not for bad graph data.

---

## Lineage report

### Architecture stack (as implemented)

```
UI Cell (CalendarMonthPanel.tsx)
  displays: day.day_index (string), day.lunar_phase_label, in_month / is_overflow styling
  does NOT compute day numbers
  ↓ HTTP GET /calendar/month
CalendarQueryAPI.month_panel()
  delegates unchanged to build_month_panel()
  ↓
month_grid.py  ← day_index FIRST CREATED HERE
  build_month_panel()
    ├─ window bounds ← registry.zodiac_windows[i].start/end.mayan_atomic_s
    ├─ duration_days ← len(_split_interval_days(window))  [also invented here]
    ├─ lunar_weeks ← build_lunar_week_rows()
    │     segments ← registry.lunar_months + lunar phase breakpoints
    │     cells ← _split_interval_days(segment)  [SI-day tiling invented here]
    │     day_index ← _month_day_index()  [INVENTED]
    │     lunar_week_day_index ← segment-local i + 1  [INVENTED]
    │     in_month ← window_start <= mid < window_end  [midpoint test]
    └─ header month_number ← SIGN_NAMES index  [presentation mapping]
  ↓
CalendarCache (CALENDAR_STATE)
  event_graphs: raw BoundaryEvent tuples per cycle
  dynamic_registry: DynamicCycleRegistry
  structure: CalendarStructure (intervals, lunar_months — no day ordinals)
  ↓
DynamicCycleIndexer.index()
  zodiac_windows ← build_zodiac_windows(solar_zodiac events)
  lunar_months ← build_lunar_months(lunar_phase events)
  NO zodiac-day or month-day ordinals
  ↓
EVENT_GRAPHS (immutable)
  solar_zodiac: ingress BoundaryEvents → consecutive window boundaries
  lunar_phase: phase BoundaryEvents → lunar month/quarter breakpoints
  NO day-of-month field
  ↓
EVENT_RESOLVER (offline only; not used at query time)
  ↓
CYCLES
  solar_zodiac, lunar_phase, seasonal geometry definitions
```

### Where `day_index` is first created

| Field | First created | Authoritative source? |
|-------|---------------|----------------------|
| `day_index` | `month_grid._month_day_index()` | **No — derived arithmetic** |
| `lunar_week_day_index` | `month_grid._split_interval_days()` (`i + 1`) | **No — layout index** |
| `duration_days` | `month_grid.build_month_panel()` | **No — `_si_day_count` on window span** |
| `in_month` | `month_grid._split_interval_days()` | **Partially — uses indexer window bounds + midpoint test** |
| `start_mayan_atomic_s` / `end_mayan_atomic_s` (cell) | `month_grid._split_interval_days()` | **No — SI-day grid anchored to segment start, not graph event** |
| Zodiac window bounds | `DynamicCycleIndexer.build_zodiac_windows()` | **Yes — from EVENT_GRAPHS** |
| Lunar quarter breakpoints | `month_grid._lunar_quarter_breakpoints()` | **Yes — timestamps from EVENT_GRAPHS events** |
| `zodiac_sign`, `lunar_phase_label` | `lookup.graph_lookup_snapshot()` | **Yes — graph lookup at cell midpoint** |

**Answer:** `day_index` originates exclusively in **`month_grid.py`**. It does not exist in EVENT_GRAPHS, DYNAMIC_CYCLE_INDEXER, CALENDAR_STATE, or CalendarQueryAPI logic (only passthrough).

---

## Visible cell anatomy (worked example)

**Panel:** zodiac window index 42 (Gemini / Month 3)  
**Cell:** lunar week 2, column 8 — duplicate month label 21

| Property | Value | Source |
|----------|-------|--------|
| `start_mayan_atomic_s` | `112145474.318` | `_split_interval_days(seg_start, …)` — segment-local SI grid |
| `end_mayan_atomic_s` | `112195086.995` | same (partial day: ~49 612 s ≈ 0.57 SI days) |
| `in_month` | `true` | `window_start <= mid < window_end` |
| `lunar_week_day_index` | `8` | segment-local loop index |
| `day_index` | `21` | `_month_day_index(anchor=start)` because `start >= window_start` |
| Zodiac window start | `110388938.764` | `ZodiacWindowInstance.start` (EVENT_GRAPHS) |
| Canonical month day 21 | `[112116938.764, 112203338.764)` | full-window SI split from same module |

The partial cell and the first cell of the next lunar week both map to month day **21** because their **start timestamps fall in the same SI-day bucket** relative to `window_start`, while the lunar-week grid cut the bucket at a quarter boundary.

**UI layer:** `CalendarMonthPanel.tsx` line 41:

```typescript
const dayLabel = day.day_index != null ? String(day.day_index) : "·";
```

No fallback, clamp, or recomputation in AstroApp.

---

## Full zodiac-month audit

**Population:** 444 zodiac windows (`registry.zodiac_windows`)  
**Method:** `CalendarQueryAPI.month_panel(i)` for `i ∈ [0, 443]`  
**In-month cells audited:** all `lunar_weeks[].days[]` where `in_month == true`  
**Reference length:** `panel.window.duration_days` (canonical SI-day count of full window, also computed in `month_grid.py`)

### Check definitions

| Check | Criterion |
|-------|-----------|
| First day | first in-month cell (by `start_mayan_atomic_s`) has `day_index == 1` |
| Last day | last in-month cell has `day_index == duration_days` |
| No day 0 | no `day_index == 0` |
| No negatives | no `day_index < 1` |
| No skips | `{day_index} ⊇ {1…duration_days}` among in-month cells |
| No duplicates | `len(set(indices)) == len(indices)` |
| Count match | in-month lunar cell count `== duration_days` |

### Results summary

| Check | Failures | Pass rate |
|-------|----------|-----------|
| No day 0 | **0** | 100% (after `max(1, …)` clamp) |
| No negatives | **0** | 100% |
| First day == 1 | **1** | 99.8% |
| Last day == duration | **172** | 61.3% |
| No skipped numbers | **264** | 40.5% |
| No duplicated numbers | **389** | 12.4% |
| Lunar cell count == duration | **230** | 48.2% |
| **Strict** (all of: unique, 1…N, count match) | **411 fail** | **7.4% pass (33/444)** |
| **Relaxed** (non-decreasing, first=1, last=dur, all in range) | **173 fail** | **61.0% pass (271/444)** |

### Notable failure cases

**Panel 0 (Capricorn, epoch-adjacent window)**  
- `duration_days = 29` but only **8** in-month lunar cells rendered (days **22–29** only).  
- Days **1–21 are absent** from the lunar-week grid entirely.  
- First visible cell has `day_index == 22` → fails “first day == 1”.  
- Root cause: `build_lunar_week_rows()` only emits cells inside lunar-quarter segments; early zodiac-window SI days have no overlapping segment mids classified as `in_month`.

**Panel 42 (Gemini — UI test month)**  
- `duration_days = 31`, **32** in-month lunar cells.  
- Duplicate `day_index`: **21** appears twice (partial 8th column of week 2 + 1st column of week 3).  
- Skips: none among displayed indices; last day correct (31).

**Panel 3 (Aries)**  
- Even the **canonical full-window split** (same module, no lunar segmentation) produces duplicate `day_index == 8` due to **floating-point drift** when computing `int((ws + i·86400 - ws) // 86400) + 1` at large `ws`.  
- Observed: `8 * 86400` offset evaluates to `691199.9999999991`, flooring to bucket 7 → label 8 twice.

### Canonical vs lunar paths

| Path | Role | Integrity |
|------|------|-----------|
| Full-window `_split_interval_days(window_start, window_end)` | Sets `duration_days`; not sent to UI as primary grid | 441/444 produce 1…N; **3/444** have float duplicate |
| Lunar-week `_split_interval_days(segment_start, segment_end)` | **UI grid source** | 389/444 have duplicate labels; 264/444 skip numbers |

The UI consumes the **lunar-week path only**. The canonical path is used for `duration_days` metadata but not for cell labels.

---

## Lunar-week segmentation and duplicate month-day labels

### Can lunar-week segmentation create duplicate month-day labels?

**Yes — routinely.** 389 of 444 months (87.6%) exhibit at least one duplicate `day_index` among in-month lunar cells.

### Why duplicates occur

1. **Independent SI-day grids per lunar quarter segment**  
   `_split_interval_days()` tiles from `seg_start + i·86400`, not from `window_start + k·86400`. Adjacent segments can produce two cells whose starts fall in the same zodiac-month SI bucket.

2. **Partial trailing sliver in 7/8-day rows**  
   `_si_day_count()` can emit an 8th cell shorter than one SI day at a quarter boundary. The next row’s first full cell can share the same month bucket → same label (e.g. panel 42, day 21 twice).

3. **Float bucket arithmetic**  
   `int((anchor - window_start) // 86400) + 1` is sensitive to IEEE-754 accumulation at large Mayan atomic timestamps (panel 3).

4. **Leading cells before window open**  
   Cells with `start < window_start` but `mid ∈ window` require the hybrid anchor rule (midpoint vs start). This was added to avoid day 0, not because upstream defines those cells as “day 1.”

### Presentation artifact vs calendar semantics

| Phenomenon | Classification |
|------------|----------------|
| Duplicate label for two cells covering one SI month bucket | **Presentation artifact** — consequence of tiling by lunar quarter segments + local SI grid |
| Missing days 1–21 on panel 0 | **Presentation artifact** — lunar-week rows do not cover the full zodiac window |
| “Day N of zodiac month = Nth SI day after ingress” as a concept | **Plausible calendar semantics**, but **not persisted upstream**; currently inferred in `month_grid.py` |
| Zodiac window duration in SI days | **Derivable from authoritative boundaries**, but day ordinals are not assigned by indexer |

Duplicates are **not** duplicated EVENT_GRAPHS events. They are **layout-level label collisions** from downstream inference.

---

## Workarounds inventory (compensating for missing structure)

| Workaround | Location | What it masks |
|------------|----------|---------------|
| Midpoint anchor for `start < window_start` | `_month_day_index()` | Negative bucket → day 0 |
| Start anchor when `start >= window_start` | `_month_day_index()` | Midpoint mis-bucketing consecutive full days |
| `max(1, index)` clamp | `_month_day_index()` | Non-positive indices |
| Hybrid start/mid selection | `_month_day_index()` | No single authoritative rule for “which instant defines the day” |
| `in_month` via cell **midpoint** | `_split_interval_days()` | Cells can be `in_month` while starting before ingress |
| Tests relaxed to allow duplicates / non-unique | `tests/test_calendar_phase6.py` | Strict 1…N uniqueness abandoned for lunar path |

**None of these exist in AstroApp.** All are server-side in `month_grid.py`.

---

## Explicit answers

### A. Is `day_index` currently authoritative?

**No.** It is computed at query time in `month_grid.py` from window boundaries and SI-day arithmetic. It is not loaded from EVENT_GRAPHS, assigned by DYNAMIC_CYCLE_INDEXER, or stored in CALENDAR_STATE.

### B. Is `day_index` currently derived in `month_grid.py`?

**Yes.** `_month_day_index()` is the sole origin. Related derived fields in the same module: `duration_days`, `lunar_week_day_index`, SI-day cell boundaries, `in_month`, and lunar-week row structure.

### C. Should day indexing be elevated into DYNAMIC_CYCLE_INDEXER / CALENDAR_STATE as a first-class calendar concept?

**Yes — recommended before further calendar UI work.**

Proposed shape (conceptual, not implemented):

```text
ZodiacDayInstance
  zodiac_window_index: int
  day_ordinal: int          # 1 .. N, immutable once indexed
  start_mayan_atomic_s: float
  end_mayan_atomic_s: float
```

Properties:

- Built once in **DYNAMIC_CYCLE_INDEXER** from `ZodiacWindowInstance` bounds using a **single anchored SI-day partition** (`window.start + k·86400`).
- Use **integer ordinal `k + 1`**, not float bucket floor, to avoid duplicate/skipped labels.
- Exposed via **CALENDAR_STATE** / `CalendarStructure` and referenced by **CalendarQueryAPI** month panels.
- Lunar-week layout should **attach to** pre-indexed zodiac days (by timestamp overlap or explicit foreign key), not re-derive day numbers.

This respects the foundational rule: indexer assigns structure from graph truth; downstream only organizes.

### D. Are UI workarounds compensating for missing upstream structure?

**There are no UI workarounds** — AstroApp is clean.

**Server-side workarounds in `month_grid.py` are compensating for missing upstream structure:** hybrid anchor selection, clamping, separate canonical vs lunar SI grids, and midpoint-based `in_month` membership.

---

## Architecture recommendations

### 1. Freeze `month_grid.py` day logic pending indexer elevation

Treat current `day_index` as **provisional presentation debt**. Avoid additional heuristic patches (midpoint/start/clamp toggles).

### 2. Add `zodiac_days` to DYNAMIC_CYCLE_INDEXER

- Partition each `ZodiacWindowInstance` into half-open SI-day intervals anchored at ingress.
- Assign `day_ordinal` sequentially (integer index, not float division).
- Persist in `DynamicCycleRegistry` and project into `CalendarStructure`.

### 3. Refactor `month_grid.py` to layout-only

- **Lookup** `day_ordinal` for each cell by overlap with pre-indexed zodiac days.
- Keep lunar-week rows as **organization** of existing days, not a second source of day numbers.
- `duration_days` becomes `len(zodiac_days)` from registry, not a recomputed `_si_day_count`.

### 4. Separate layout index from month ordinal

- `lunar_week_day_index` (column 1–8) remains layout metadata.
- `day_index` / `day_ordinal` remains the month label — single authority, no recomputation.

### 5. Audit gate before Phase 8B UI

Do not proceed with calendar UI polish until:

- [ ] Strict audit passes: unique 1…N, full coverage, no float duplicates (444/444 or documented exceptions with semantic justification).
- [ ] Panel 0–class edge cases (epoch/overlap windows) have explicit coverage rules.
- [ ] Tests assert indexer-sourced ordinals, not lunar-path heuristics.

### 6. Optional: epoch-segment policy

Panel 0 suggests the first zodiac window overlaps the Year 0 epoch segment with sparse lunar-quarter coverage. Document whether partial months at epoch boundaries are **expected** and how many day ordinals must appear in the grid vs overflow.

---

## Files reviewed

| File | Relevance |
|------|-----------|
| `AstroApp/src/components/CalendarMonthPanel.tsx` | UI passthrough |
| `AstroApp/src/lib/calendarPresentation.ts` | No day logic |
| `CALENDAR/API/CalendarQueryAPI.py` | Delegates to `month_grid` |
| `CALENDAR/API/month_grid.py` | **Origin of `day_index`** |
| `CALENDAR/DYNAMIC_CYCLE_INDEXER/indexer.py` | Zodiac/lunar structure, no day ordinals |
| `CALENDAR/DYNAMIC_CYCLE_INDEXER/instances.py` | Registry types |
| `CALENDAR/DYNAMIC_CYCLE_INDEXER/lookup.py` | Graph snapshot, no day ordinals |
| `CALENDAR/CALENDAR_STATE/temporal_state.py` | No `day_index` |
| `CALENDAR/CALENDAR_SYNTHESIZER/projector.py` | No day ordinals |
| `tests/test_calendar_phase6.py` | Relaxed day-index assertions |

---

## Conclusion

Month day numbering is **downstream inference**, not graph truth. The presentation layer (AstroApp) is correctly passive; the authority gap lives in **`month_grid.py`**, which both defines and labels SI-day cells while also building the lunar-week grid.

Elevating **zodiac day ordinals** into DYNAMIC_CYCLE_INDEXER — and consuming them read-only in CalendarQueryAPI — is the architecturally consistent path before additional calendar UI work.

**Status:** Audit complete. No code changes made in this phase.
