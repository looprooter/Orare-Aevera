# CALENDAR Phase 16A — Lunar Phase Missing Cell Forensics

**Status:** Read-only audit (Phase 16A — no fixes applied)

**Audit tool:** `CALENDAR/validation/phase16_lunar_phase_forensics.py`  
**Run:** `python -m CALENDAR.validation.phase16_lunar_phase_forensics`

---

## Executive Summary

Missing lunar phase labels in the Zodiac Calendar UI originate at **Layer A (CalendarIndexer)** — not SWAS, projection, provider, API, or UI rendering logic.

| Finding | Value |
|---------|-------|
| First failure layer | **CalendarIndexer** (`lunar_week_builder`) |
| Live vs artifact | **IDENTICAL** (both inherit indexer truth) |
| Root cause class | **A. Indexer defect** |
| Affected days globally | **55 / 13,515** (0.41%) |
| Primary pattern | **49 days** at structural `lunar_week_day_index == 9` in **9-day** phase-interval weeks |
| Secondary pattern | **6 days** at calendar horizon prefix (week 0, window 0) |

The UI symptom (day number appearing lower than neighbors) is explained by `CalendarCellView`: when `lunar_phase_label` is null, no phase `Text` is rendered below the day number, so the cell content is vertically centered differently than cells with a phase label.

---

## Affected Dates

| User label | Zodiac window | Day ordinal | Sign | Structural week | Structural position | `lunar_phase_label` |
|------------|---------------|-------------|------|-----------------|---------------------|---------------------|
| Y14 M11 D17 | 169 | 17 | aquarius | 698 | 9 | **null** |
| Y14 M5 D7 | 163 | 7 | leo | 672 | 9 | **null** |
| Y12 M8 D10 | 142 | 10 | scorpio | 586 | 9 | **null** |

All three are the **9th day** of a **9-day structural lunar week**. Positions 1–8 in the same week carry valid labels; position 9 does not.

Example — week 698 (contains Y14 M11 D17):

| Position | Zodiac day | Phase label |
|----------|------------|-------------|
| 1 | (169, 9) | Last Quarter |
| 2–8 | (169, 10–16) | Waning Crescent |
| **9** | **(169, 17)** | **null** ← affected cell |

---

## Layer-by-Layer Trace

Authority chain audited for all three dates. Results are identical across dates except coordinates.

### Layer A — CalendarIndexer

**Inspect:** `CalendarDayInstance` in `calendar_registry.calendar_days`

| Check | Y14 M11 D17 | Y14 M5 D7 | Y12 M8 D10 |
|-------|-------------|-----------|------------|
| Valid lunar week assignment | ✓ (698 / 672 / 586) | ✓ | ✓ |
| Valid lunar week day index | ✓ (9) | ✓ (9) | ✓ (9) |
| Valid lunar phase label | **✗ null** | **✗ null** | **✗ null** |

**Verdict: FAIL** — indexer assigns week membership but **does not produce a phase label** for these days.

### Layer B — SWAS

**Inspect:** `SwasWeekModel` — week membership, day object references

| Check | Result |
|-------|--------|
| Same day object as indexer | **PASS** (`same_object_as_indexer: true`) |
| SWAS alters `lunar_phase_label` | **PASS** (label remains null, unmodified) |
| SWAS `week_id` | 698 / 672 / 586 (matches structural week index) |
| SWAS grid `day_position` | 4 (SWAS column placement — separate from structural position 9) |

**Verdict: PASS** — SWAS preserves indexer metadata; does not create or drop phase labels.

### Layer C — Projection

**Inspect:** month panel cells via `build_month_panel` → `cell_from_calendar_day`

| Field | Value (all three dates) |
|-------|-------------------------|
| `lunar_phase_label` in cell | **null** |
| `lunar_week_day_index` in cell | 4 (SWAS grid column) |
| Panel membership | `in_month` |

**Verdict: FAIL** — but only because source `CalendarDayInstance` already has null label. Projection copies indexer fields faithfully (`cell_view.py` line 72).

### Layer D — Provider

**Inspect:** `MemoryCacheBackend` vs `ArtifactDiskBackend` month panel payloads

| Provider | `lunar_phase_label` | Match |
|----------|---------------------|-------|
| Live | null | — |
| Artifact | null | **IDENTICAL** |

**Verdict: FAIL** (data absent at source) — provider does not strip fields.

### Layer E — API

**Inspect:** `CalendarQueryAPI.month_panel()`

Live and artifact API responses both carry `lunar_phase_label: null` for affected cells.

**Verdict: FAIL** (data absent at source) — API passes provider output unchanged.

### Layer F — UI

**Inspect:** `AstroApp/src/components/CalendarCellView.tsx`

```tsx
const phaseLabel = day.lunar_phase_label ?? null;
// ...
{phaseLabel ? (
  <Text style={styles.phase}>…</Text>
) : null}
```

| Check | Result |
|-------|--------|
| UI receives phase data | **FAIL** (null) |
| UI would render if data existed | **PASS** (conditional is correct) |
| Lower day-number appearance | **Expected** — no phase `Text` → different vertical balance |

**Verdict: FAIL receive / PASS render logic** — UI is not dropping a non-null label.

---

## Audit Task 2 — Live vs Artifact Comparison

| Date | Live phase | Artifact phase | Live week_id | Artifact week_id | Identical |
|------|------------|----------------|--------------|------------------|-----------|
| Y14 M11 D17 | null | null | 698 | 698 | **YES** |
| Y14 M5 D7 | null | null | 672 | 672 | **YES** |
| Y12 M8 D10 | null | null | 586 | 586 | **YES** |

**First divergence point:** Layer A (CalendarIndexer) — both providers consume the same indexer truth; artifact panels were compiled from the same pipeline.

---

## Audit Task 3 — Global Integrity Sweep

| Metric | Count |
|--------|------:|
| Total zodiac days | 13,515 |
| Days with `lunar_phase_label is null` | **55** |
| Days with empty string phase | 0 |
| Days with lunar week assigned but no phase | **55** |

### Null-phase distribution by structural position

| `lunar_week_day_index` | Count |
|------------------------|------:|
| 1 | 1 |
| 2 | 1 |
| 3 | 1 |
| 4 | 1 |
| 5 | 1 |
| 6 | 1 |
| **9** | **49** |

### Null-phase distribution by structural week length

| Week length (days) | Null-phase count |
|--------------------|-----------------:|
| 6 | 6 (horizon prefix week 0 only) |
| **9** | **49** |

### Pattern classification

This is a **recurring pattern**, not isolated corruption:

- **89%** (49/55) of null-phase days are **position 9** in **9-day** phase-interval weeks.
- **11%** (6/55) are horizon-prefix orphan days (window 0, week 0, positions 1–6).

Note: Phase labels elsewhere use Title Case strings (`"Full Moon"`, `"Waning Crescent"`, etc.). These are valid runtime labels; they are not enum/snake_case tokens.

---

## Audit Task 4 — Indexer Validation (Highest Priority)

**Requirement:** Every `CalendarDayInstance` should have lunar day, lunar phase, and lunar day number.

| Violation type | Count |
|----------------|------:|
| Has `lunar_week_index >= 0` but `lunar_phase_label is null` | **55** |
| Missing lunar week assignment (`lunar_week_index < 0`) | 0 |

All 55 violations listed in forensic output. Full list available via:

```bash
python -m CALENDAR.validation.phase16_lunar_phase_forensics
```

Sample (includes all three user-reported dates):

```
(zw=142, ord=10)  Y12 M8 D10   week=586  pos=9
(zw=163, ord=7)   Y14 M5 D7    week=672  pos=9
(zw=169, ord=17)  Y14 M11 D17  week=698  pos=9
```

---

## Root Cause Classification

### **A. Indexer defect**

**Evidence:**

1. **First failure layer** is CalendarIndexer — `lunar_phase_label` is null before SWAS, projection, provider, or API touch the day.

2. **Mechanism (position 9 in 9-day weeks):**

   Phase-interval lunar weeks (`lunar_week_builder.py`) assign labels via `_phase_label_for_position()` → `illumination_label_for_column(row_phase, position)`.

   In `CALENDAR/specifier/specification.py`:

   ```python
   LUNAR_WEEK_MAX_COLUMNS = 8

   def illumination_label_for_column(week_anchor_phase, column):
       if column == 1:
           return week_anchor_phase
       labels = ILLUMINATION_BY_WEEK_ANCHOR.get(week_anchor_phase)
       if labels is None or column > LUNAR_WEEK_MAX_COLUMNS:
           return None   # ← column 9 always returns None
       return labels[column - 2]
   ```

   The illumination map defines labels for **columns 1–8 only** (anchor + 7 illumination slots). Phase-interval weeks can span **9 SI-days** (anchor through day before next anchor). The 9th day receives `column=9` → **`None`**.

3. **Mechanism (horizon prefix, 6 days):**

   Week 0 orphan span (days before first phase anchor) assigns positions 1–6 but `_phase_label_for_position` returns null for all six — likely because `phase_label_at()` returns null for the orphan mid-timestamp and `anchor_at_start=False` prevents anchor labeling on position 1.

4. **Downstream layers propagate null faithfully** — not a SWAS, projection, serialization, or UI bug.

5. **Live == Artifact** — confirms defect is in shared indexer truth, not provider mode.

### Ruled out

| Class | Ruled out because |
|-------|-------------------|
| B. SWAS defect | Same object reference; label unchanged |
| C. Projection defect | Copies `day.lunar_phase_label` directly |
| D. Serialization defect | Live and artifact both null; no field loss |
| E. UI defect | UI correctly hides null; would render non-null |
| F. Mixed defect | Single origin at indexer label assignment |

---

## UI Symptom Explanation

Observed: valid day number, valid SWAS week placement, no phase label, day number slightly lower.

| Observation | Explanation |
|-------------|-------------|
| Valid day number | `day_ordinal` present |
| Valid lunar week placement | SWAS assigns `week_id` and grid column |
| No phase label | `lunar_phase_label` is null from indexer |
| Lower day number | `CalendarCellView` renders phase with `marginTop: 2` below day number; absent phase → cell appears vertically centered |

SWAS grid column (e.g. 4) differs from structural `lunar_week_day_index` (9) because SWAS repositions days into a 9-column UI grid — this is expected and unrelated to the missing label.

---

## Proposed Fix Direction (Phase 16B — NOT IMPLEMENTED)

> **No fixes in Phase 16A.** The following is diagnostic guidance only.

Likely corrective surface:

1. **`illumination_label_for_column`** — extend label assignment for structural position 9 when phase-interval week length exceeds 8 (e.g. continue crescent/gibbous sequence or derive from ephemeris).

2. **`_assign_orphan_span`** — ensure horizon-prefix days receive labels when `phase_label_at` is available.

Any patch must preserve Phase 11.9 truth-layer semantics (phase-interval weeks, no display-width splitting in indexer) unless explicitly approved.

---

## Reproduction

```bash
# Full JSON forensic report
python -m CALENDAR.validation.phase16_lunar_phase_forensics

# Inspect a specific week
python -c "
from CALENDAR.provider import create_calendar_provider
live = create_calendar_provider(mode='live')
cal = live.cache.calendar_registry
for d in sorted(cal.calendar_days, key=lambda x: x.lunar_week_day_index):
    if d.lunar_week_index == 698:
        print(d.lunar_week_day_index, d.day_ordinal, d.lunar_phase_label)
"
```

---

## Invariants Confirmed Unchanged

- SWAS Rules B/C/D — not modified
- Projection algorithms — not modified
- Provider behavior — not modified
- Artifact certification — not modified
- UI components — not modified

This document is forensic evidence only.
