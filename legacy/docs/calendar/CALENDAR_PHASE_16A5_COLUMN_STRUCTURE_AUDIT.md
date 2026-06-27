# CALENDAR Phase 16A.5 — Column Structure & Legacy Limit Audit

**Status:** Read-only audit (no code changes)

**Prerequisite:** [CALENDAR_PHASE_16_LUNAR_PHASE_FORENSICS.md](./CALENDAR_PHASE_16_LUNAR_PHASE_FORENSICS.md)

---

## Executive Summary

The Phase 16A lunar phase defect is **not an isolated bug in one function**. It reflects a **system-wide semantic split** between three column concepts that were never fully reconciled after Phase 11.9:

| Concept | Constant | Value | Role |
|---------|----------|------:|------|
| **Label / alignment lattice** | `LUNAR_WEEK_MAX_COLUMNS`, `LUNAR_WEEK_COLUMNS` | **8** | Illumination label map (cols 1–8) |
| **Structural truth** | (none — week length from phase intervals) | **6–9** | Phase-interval lunar weeks |
| **UI presentation frame** | `UI_GRID_COLUMNS` | **9** | Fixed month-panel grid |

The 8-column assumption lives primarily in **specifier / alignment / labeling** layers. It is **not** used for structural week construction in the current indexer (Phase 11.9 removed chunk splitting). **9-day structural weeks are valid** and occur **49 times** globally — exactly matching the 49 null labels at structural position 9.

**Verdict:** The defect is a **labeling-layer legacy limit** applied to **valid 9-day structural weeks**, plus a **separate horizon-prefix labeling gap** (6 days at calendar start).

---

## A. Every Usage of `LUNAR_WEEK_MAX_COLUMNS`

| Location | Classification | Notes |
|----------|----------------|-------|
| `CALENDAR/specifier/specification.py:23` | **labeling / ontology** | Definition: `LUNAR_WEEK_MAX_COLUMNS = 8` |
| `CALENDAR/specifier/specification.py:84` | **labeling** | `illumination_label_for_column`: returns `None` when `column > 8` |
| `CALENDAR/specifier/specification.py:103` | **ontology** | `CalendarSpecification.lunar_week_max_columns` default |
| `CALENDAR/specifier/structure_rules.py:15` | **ontology (legacy alias)** | `LUNAR_WEEK_MAX_COLUMNS = LUNAR_WEEK_CONSTRUCTION_CHUNK_SIZE` — documents historical chunk size; **not used by current `lunar_week_builder`** |
| `CALENDAR/specifier/__init__.py:22,70` | **re-export** | Public specifier API |
| `tests/test_calendar_phase9_specifier.py:16,51` | **test** | Asserts value == 8 |
| `CALENDAR/validation/phase11_8_ontology_separation_audit.py:65,84,375+` | **diagnostics** | Traces max-column references; flags historical indexer chunk coupling |
| `docs/PHASE9_CALENDAR_SPECIFIER_AUDIT.md` | **documentation** | Describes 8-column month panel rule |
| `docs/PHASE11_8_ONTOLOGY_SEPARATION_AUDIT.json` | **diagnostics artifact** | Frozen audit trace |
| `docs/CALENDAR_PHASE_16_LUNAR_PHASE_FORENSICS.md` | **documentation** | Phase 16A root-cause reference |

**Runtime indexer usage:** `lunar_week_builder.py` does **not** read `LUNAR_WEEK_MAX_COLUMNS`. It only **forbids** legacy symbols (`max_cols`, `_chunk_span_length`) in a purity guard.

**Related constant (not identical name):**

| Location | Constant | Classification |
|----------|----------|----------------|
| `CALENDAR/specifier/ALIGNMENT_SPECIFIER/alignment_rules.py:79` | `LUNAR_WEEK_COLUMNS = 8` | **alignment / validation** |
| `CALENDAR/specifier/ALIGNMENT_SPECIFIER/enforcement.py:58` | uses `LUNAR_WEEK_COLUMNS` | **validation** — anchor-in-wrong-column check for cols ≤ 8 only |
| `tests/test_calendar_phase9_5_alignment.py:79` | comment | "illumination map span; not a structural width cap" |

---

## B. Discovered 8-Column Assumptions (CALENDAR + UI)

### B.1 Labeling & alignment (authoritative for the defect)

| File | Pattern / logic | Classification |
|------|-----------------|----------------|
| `specifier/specification.py` | `ILLUMINATION_BY_WEEK_ANCHOR`: 7 derived labels (cols 2–8) | **labeling** |
| `specifier/specification.py` | `column > LUNAR_WEEK_MAX_COLUMNS → None` | **labeling** — **position 9 root** |
| `specifier/ALIGNMENT_SPECIFIER/alignment_rules.py` | `DERIVED_ILLUMINATION_COLUMN_END = 8` | **alignment** |
| `specifier/ALIGNMENT_SPECIFIER/alignment_rules.py` | ALIGN-4/5: "columns 2–8", "position N (1..8)" | **alignment docs** |
| `specifier/ALIGNMENT_SPECIFIER/enforcement.py` | `expected_phase_label_for_day` → `illumination_label_for_column` | **validation / labeling** |
| `indexer/calendar/lunar_week_builder.py` | `_phase_label_for_position` → `illumination_label_for_column` | **labeling (indexer calls specifier)** |
| `validation/alignment_certification.py` | `audit_phase_to_column` compares day label to `illumination_label_for_column` | **diagnostics** — treats `None == None` as PASS |
| `validation/cosmological_boundaries.py:82` | "illumination map handles cols 2–8" | **validation docs** |

### B.2 Structural / indexing (historical or absent)

| File | Pattern | Classification | Current status |
|------|---------|----------------|----------------|
| `specifier/structure_rules.py` | `LUNAR_WEEK_CONSTRUCTION_CHUNK_SIZE = 8` | **legacy ontology** | Not consumed by live indexer |
| `lunar_week_builder.py` | forbidden: `max_cols`, `_chunk_span_length` | **diagnostics guard** | Confirms chunk splitting removed (Phase 11.9) |
| `validation/phase11_8_ontology_separation_audit.py` | `_chunk_span_length` classification | **diagnostics** | Historical reference only |

### B.3 Display / projection (9-column — separate system)

| File | Pattern | Classification |
|------|---------|----------------|
| `CALENDAR_UI_GRID_ADAPTER/fixed_grid.py` | `UI_GRID_COLUMNS = 9`, `range(1, 10)` labels | **display-only** |
| `AstroApp/calendar_ui_v1/layout_invariants.py` | asserts 9 columns per row | **display validation** |
| `AstroApp/calendar_ui_v1/week_row_view.py` | `week_length=UI_GRID_COLUMNS` (9) | **display serialization** |
| `CALENDAR/swas_reconciler/edge_fragment_builder.py` | `UI_GRID_COLUMNS = 9`, `INNER_COLUMN_END = 8` | **projection / ECL** — 9-col UI frame, 7-day inner block |

### B.4 Diagnostics & audits (reference 8 explicitly)

| File | Pattern | Classification |
|------|---------|----------------|
| `validation/phase11_3_edge_case_audit.py:373` | `if week_length == 8` | **diagnostics** |
| `validation/phase11_4_distribution_audit.py:254` | `if 7 <= length <= 8` | **diagnostics** |
| `validation/phase11_12_lunar_phase_interval_audit.py` | buckets 6,7,8,**9** | **diagnostics** — 9-day weeks treated as **valid extreme** |
| `scripts/diag_swas_v2.py:26` | `if w.length > 8` | **diagnostics** (SWAS week length, not structural) |

### B.5 Tests encoding 8-column expectations

| File | Note |
|------|------|
| `tests/test_calendar_phase9_specifier.py` | `illumination_label_for_column` tested through col 8 only |
| `tests/test_calendar_phase8c_lunar_rows.py` | label tests cols 1–5 |
| `tests/test_calendar_phase11_0_2_single_canon_enforcement.py:105` | asserts 8 cells (legacy?) |
| `tests/test_calendar_phase11_10_variable_width_panels.py:102` | asserts renderer does **not** embed `LUNAR_WEEK_COLUMNS = 8` |

**Not found in live CALENDAR runtime:** pervasive `range(1, 9)` for structural indexing. The dominant numeric split is **8 = labels**, **9 = UI grid**.

---

## C. Structural vs Display-Only Classification

```
┌─────────────────────────────────────────────────────────────┐
│  STRUCTURAL TRUTH (Layer 1 — CalendarIndexer)                 │
│  Phase-interval weeks: 6, 7, 8, 9 days VALID                 │
│  Histogram: {6:157, 7:868, 8:757, 9:49}                     │
│  No max-column split in lunar_week_builder (Phase 11.9)       │
└──────────────────────────┬──────────────────────────────────┘
                           │
                           ▼
┌─────────────────────────────────────────────────────────────┐
│  LABEL / ALIGNMENT LATTICE (Specifier)                        │
│  LUNAR_WEEK_MAX_COLUMNS = 8                                   │
│  Labels defined for positions 1–8 ONLY                        │
│  Position 9 → None  ← DEFECT ORIGIN (49 days)                 │
└──────────────────────────┬──────────────────────────────────┘
                           │
                           ▼
┌─────────────────────────────────────────────────────────────┐
│  SWAS / PROJECTION (Layer 2–3)                                │
│  Preserves CalendarDayInstance fields; remaps grid columns    │
│  ECL: 9-column UI frame, inner 7-day canonical block          │
└──────────────────────────┬──────────────────────────────────┘
                           │
                           ▼
┌─────────────────────────────────────────────────────────────┐
│  UI DISPLAY (9-column frame)                                  │
│  UI_GRID_COLUMNS = 9 — presentation padding, not truth width  │
│  Cells render; missing label = empty phase Text (UI ok)       │
└─────────────────────────────────────────────────────────────┘
```

| Assumption | Structural? | Display-only? |
|------------|---------------|---------------|
| 9-day phase-interval weeks | **Yes — valid** | — |
| 8-column illumination map | **No** — labeling policy | — |
| 9-column UI grid | **No** | **Yes** |
| SWAS `week.length > 9` ECL split | **No** — projection overlay | Presentation |
| Legacy 8-column chunk splitting | **Removed** (11.9) | Was structural; no longer active |

**Conclusion:** The 8-column limit is **not structural** in the current indexer. It is a **labeling and alignment-spec artifact** that predates acceptance of 9-day phase-interval weeks as valid truth.

---

## D. Position-9 Label Root Cause

### `illumination_label_for_column()` — complete mapping

**Source:** `CALENDAR/specifier/specification.py`

| Column | Behavior |
|--------|----------|
| `< 1` | `None` |
| `1` | Returns `week_anchor_phase` (quarter anchor string) |
| `2–8` | Returns `ILLUMINATION_BY_WEEK_ANCHOR[anchor][column - 2]` |
| `≥ 9` | **`None`** (`column > LUNAR_WEEK_MAX_COLUMNS`) |

**Anchor → columns 2–8 labels (each anchor has exactly 7 derived slots):**

| Week anchor (col 1) | Cols 2–8 label |
|---------------------|----------------|
| New Moon | Waxing Crescent × 7 |
| First Quarter | Waxing Gibbous × 7 |
| Full Moon | Waning Gibbous × 7 |
| Last Quarter | Waning Crescent × 7 |

**Fallback behavior:**

- Unknown anchor (not in map) → cols 2–8 also `None`
- `week_anchor_phase is None` → all columns `None`

**Why position 9 returns `None`:**

1. Phase 11.9 allows structural weeks spanning **anchor SI-day → day before next anchor**, yielding **9 SI-days** when the phase interval quantizes to 9 days.
2. `lunar_week_builder._assign_week_span` assigns positions `1..len(span)` with labels via `_phase_label_for_position`.
3. For position 9, `illumination_label_for_column(anchor, 9)` hits `column > 8` → **`None`**.
4. Positions 1–8 receive valid labels; position 9 is the **only** day in each 9-day week without a label.

**Empirical confirmation:**

- **49** structural weeks of length 9
- **49** days at `lunar_week_day_index == 9` with `lunar_phase_label is null`
- **100% correlation**

Example (week 698, Y14 M11 D17): positions 1–8 labeled; position 9 `(169, 17)` → `null`.

---

## E. Horizon-Prefix Week 0 Analysis

| Metric | Value |
|--------|------:|
| Days affected | 6 (window 0, ordinals 1–6) |
| Structural week index | 0 |
| Positions | 1–6 |
| Week length | 6 |

### Mechanism

1. `build_lunar_week_assignments` calls `_assign_orphan_span` for SI-days **before the first in-grid lunar phase anchor**.
2. Orphan path sets `anchor_at_start=False`.
3. `row_phase = phase_label_at(phase_events, mid_timestamp)`.
4. For week 0, **`phase_label_at` returns `None`** for all prefix timestamps because **no lunar phase event exists at or before t=0** in the event graph (`prior` list is empty).
5. With `row_phase=None`, every position falls through to `illumination_label_for_column(None, pos)` → **`None`**.

### Classification

| Option | Assessment |
|--------|------------|
| Intentional unlabeled days | **Unlikely** — days have valid structural week assignment; only labels missing |
| Bug | **Yes** — horizon prefix lacks ephemeris/graph-backed phase derivation when `phase_label_at` is empty |
| Separate mechanism from position-9 | **Yes** — different code path (`_assign_orphan_span` + empty graph history), different root cause |

This is a **second indexer labeling gap**, not an 8-column limit issue (positions 1–6 are within the 8-column map but never reach it because `row_phase` is null).

---

## F. Components Treating 9-Day Weeks as Invalid

**Audit result: None in live runtime reject 9-day structural weeks.**

| Component | Behavior for 9-day weeks |
|-----------|--------------------------|
| `lunar_week_builder` | Creates 9-day spans; assigns positions 1–9 |
| `validate_alignment` | Does not reject position 9 |
| `validate_forbidden_coupling` | No chunk splitting |
| `build_fixed_month_grid` | Accepts SWAS positions 1–9; pads to 9 UI columns |
| SWAS / ECL | Operates on SWAS weeks (may split **>9** edge weeks for UI, unrelated to structural 9) |
| `phase11_12` interval audit | Explicitly analyzes 9-day weeks as **legitimate** phase-interval extremes |
| `audit_phase_to_column` | **Masks defect** — expects `None` for col 9, actual `None` → counted PASS |

**Alignment certification blind spot:**

```
checked: 13,515  passed: 13,515  failures: 0
```

All 49 position-9 null labels pass because `expected == actual == None`.

---

## G. Broader Dependency Assessment

The 8-column labeling assumption is **part of a broader undocumented dual-column model**, but **not** a broad structural dependency:

| Area | Coupled to 8-col limit? |
|------|-------------------------|
| Structural week lengths | **No** (6–9 valid) |
| SWAS assignment | **No** |
| Panel projection | **No** (copies day fields) |
| 9-column UI grid | **Independent** (display frame) |
| Illumination labels | **Yes** — sole active consumer |
| ALIGN-4/5 spec text | **Yes** — documentation says 1..8 |
| Certification audits | **Partially** — encodes 8-col label expectation |
| Artifact / provider | **No** — propagate indexer nulls |

Phase 11.9 **decoupled structural week length from 8-column chunking**, but **did not extend the illumination label map to position 9**. That incomplete migration is the systemic issue.

---

## H. Recommended Phase 16B Patch Scope (Proposal Only — NOT IMPLEMENTED)

### H.1 Primary fix (49 days — position 9 in 9-day weeks)

**Target:** Label assignment for structural position 9 when week length == 9.

**Candidate surfaces (choose one coordinated change):**

1. **`illumination_label_for_column`** — extend map for column 9 (e.g. continue last crescent/gibbous label, or derive from ephemeris).
2. **`_phase_label_for_position` in `lunar_week_builder`** — special-case position 9 using row_phase continuity rule.
3. **Specifier `ILLUMINATION_BY_WEEK_ANCHOR`** — add 8th derived slot + bump `LUNAR_WEEK_MAX_COLUMNS` to 9 **only if** ALIGN rules are updated consistently.

**Must also update:**

- `LUNAR_WEEK_MAX_COLUMNS` / `LUNAR_WEEK_COLUMNS` / `DERIVED_ILLUMINATION_COLUMN_END` if alignment spec changes
- `audit_phase_to_column` — fail when structural week length ≥ 9 and label is null
- Tests in `test_calendar_phase9_specifier.py`, `test_calendar_phase8c_lunar_rows.py` — add column 9 cases
- Re-run Phase 14 certification (should remain PASS if only labels added)

**Out of scope for minimal fix:**

- SWAS rules, ECL, UI grid adapter (already 9 columns)
- Artifact schema changes (labels are in panel JSON cells)

### H.2 Secondary fix (6 days — horizon prefix week 0)

**Target:** `_assign_orphan_span` when `phase_label_at` returns None before first graph anchor.

**Candidate approaches:**

- Derive label from cosmology engine at SI-day midpoint (if approved for truth layer)
- Forward-fill from first anchor's preceding phase
- Explicit "horizon" label policy in specifier

**Separate from position-9 fix** — different mechanism, different policy decision.

### H.3 Diagnostics hardening (recommended alongside fix)

- `audit_phase_to_column`: treat `expected is None` and `actual is None` for positions within valid week length as **FAIL** when week length > 8
- Add Phase 16 regression test: zero null labels for assigned lunar weeks (except explicitly documented horizon policy)

---

## Reproduction Commands

```bash
# Phase 16A forensics (layer trace + global counts)
python -m CALENDAR.validation.phase16_lunar_phase_forensics

# Illumination map probe
python -c "from CALENDAR.specifier import illumination_label_for_column as f; \
  [print(i, f('Last Quarter', i)) for i in range(1, 11)]"

# 9-day week histogram
python -c "
from collections import defaultdict
from CALENDAR.provider import create_calendar_provider
cal = create_calendar_provider(mode='live').cache.calendar_registry
by = defaultdict(list)
for d in cal.calendar_days:
    if d.lunar_week_index >= 0: by[d.lunar_week_index].append(d)
from collections import Counter
print(Counter(len(v) for v in by.values()))
"

# Alignment audit (note: currently passes null-null for col 9)
python -c "
from CALENDAR.provider import create_calendar_provider
from CALENDAR.validation.alignment_certification import audit_phase_to_column
cal = create_calendar_provider(mode='live').cache.calendar_registry
f, c, p = audit_phase_to_column(cal)
print('checked', c, 'passed', p, 'failures', len(f))
"
```

---

## Invariants Confirmed

- No code modified in this audit
- No artifacts rebuilt
- No SWAS changes
- 9-day structural weeks remain **valid truth**
- Defect is **labeling-layer legacy limit**, not UI grid width

---

*Phase 16A.5 — read-only column structure audit. Phase 16B corrective patch to be proposed separately.*
