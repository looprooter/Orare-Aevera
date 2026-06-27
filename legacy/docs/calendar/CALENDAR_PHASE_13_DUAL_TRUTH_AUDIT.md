# CALENDAR Phase 13 — Dual Truth Audit

**Audit date:** Phase 13 (read-only)  
**Fields:** `lunar_week_index` (Layer 1) vs `week_id` (Layer 2)  
**Action:** Classification only — **no renames**

---

## Classification legend

| Class | Meaning |
|-------|---------|
| **A** | Canonical indexer truth (`lunar_week_index`) |
| **B** | SWAS truth (`week_id`) |
| **C** | Projection display metadata (may alias SWAS id under indexer field name) |

---

## Layer 1 — Indexer (`indexer/calendar/`)

| File | Symbol | Class | Notes |
|------|--------|-------|-------|
| `instances.py` | `CalendarDayInstance.lunar_week_index` | **A** | Primary day field |
| `instances.py` | `LunarWeekInstance.lunar_week_index` | **A** | Structural week record |
| `lunar_week_builder.py` | `lunar_week_index` | **A** | Week assignment loop |
| `anchor_first.py` | `lunar_week_index` | **A** | Week instance construction |
| `validation.py` | `lunar_week_index` | **A** | Structural validation |

**Verdict:** Clean — no `week_id` in indexer layer.

---

## Layer 2 — SWAS (`swas_reconciler/`)

| File | Symbol | Class | Notes |
|------|--------|-------|-------|
| `week_builder.py` | `week_id`, `day_to_week_id` | **B** | SWAS week identity |
| `v2_reconciler.py` | `week_id`, transfer logs | **B** | Reconciliation (frozen) |
| `v3_ecl.py` | `split_week_ids`, `week_id` | **B** | ECL overlay on SWAS weeks |
| `edge_fragment_builder.py` | `week_id` | **B** | Fragment lattice |

**Verdict:** Clean — no `lunar_week_index` assignment in SWAS layer.

---

## Layer 3 — Projection (`projection/`)

| File | Symbol | Class | Notes |
|------|--------|-------|-------|
| `month_projection.py` | `LunarPanelRow.lunar_week_index` | **C** | **Stores SWAS `week_id`** — naming debt |
| `month_projection.py` | local `week_id` variable | **B→C** | Reads SWAS, emits row |
| `panel_projection.py` | `week_id` via `day_to_week_id` | **B→C** | Panel cohabitation from SWAS |

**Known naming debt:** `LunarPanelRow.lunar_week_index` field holds SWAS `week_id`, not indexer `lunar_week_index`. Behavior is correct; name is misleading.

---

## UI layer (`AstroApp/calendar_ui_v1/`)

| File | Symbol | Class | Notes |
|------|--------|-------|-------|
| `cell_view.py` | `day.lunar_week_index` on cells | **A** | Indexer truth on day record |
| `week_row_view.py` | `lunar_week_index` param | **C** | Receives SWAS week id from month_view |
| `month_view.py` | `row.lunar_week_index` | **C** | From LunarPanelRow (SWAS id) |
| `types.py` | `WeekRowView.lunar_week_index` | **C** | Display row label |

**Mixed rows:** A SWAS row may contain cells with **different** indexer `lunar_week_index` values. This is valid (diagnostics updated Phase 12).

---

## Validation / forensics (read-only)

| Location | Class | Notes |
|----------|-------|-------|
| `validation/phase11_4_distribution_audit.py` | A + B + C | Compares indexer weeks vs SWAS vs UI |
| `_archive/phase11_forensics/*` | B | SWAS forensic traces |

---

## Risk summary

| Risk | Severity | Status |
|------|----------|--------|
| `LunarPanelRow.lunar_week_index` stores `week_id` | Medium (semantic) | Documented; no rename in Phase 13 |
| UI row field named `lunar_week_index` but holds SWAS id | Medium | Same as above |
| Cell-level `lunar_week_index` on day records | Low | Correctly Layer 1 |

---

## Conclusion

Dual truth is **preserved and intentional**:
- Layer 1 fields on `CalendarDayInstance` remain indexer truth.
- Layer 2 `week_id` drives month row grouping.
- Projection/UI alias SWAS id into fields named `lunar_week_index` at row level only.

**No merge occurred during Phase 12–13 migration.**
