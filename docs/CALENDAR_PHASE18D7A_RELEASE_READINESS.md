# Phase 18D.7A — Release Readiness Cleanup

**Date:** 2026-06-25  
**Phase tag:** 18D.7A  
**Status:** Complete  
**Canonical artifact:** `calendar_v1-1-1`

---

## Objective

Eliminate known test noise from the artifact version migration and document the manifest vs panel window-count discrepancy. No behavior, API, UI, or compile-logic changes.

---

## Task 1 — Stale Version Assertion Cleanup

### Problem

Tests written during the `calendar_v1-1-12` era hardcoded artifact IDs and engine version `"12"`. After promotion of `calendar_v1-1-1` (`calendar_engine_version: 1`), these assertions failed without indicating any regression in artifact correctness.

### Files updated

| File | Change |
|------|--------|
| `tests/test_calendar_phase13_provider.py` | `CalendarVersion.default()` + `SETTINGS.event_graph_lineage_id` instead of hardcoded `calendar="12"` |
| `tests/test_calendar_phase14_artifact_certification.py` | Engine version asserted from frozen `manifest["calendar_engine_version"]` |
| `tests/test_calendar_phase15_5_configuration.py` | Lineage ID derived from `SETTINGS` axes; mode accepts configured `live` or `artifact` |
| `tests/test_calendar_phase15_artifact_lifecycle.py` | Release-suffix test uses `DEFAULT_ARTIFACT_ID` base |
| `tests/test_calendar_phase17_phase_event_timestamp.py` | Live/artifact fixtures use `DEFAULT_ARTIFACT_ID` |

### Pattern applied

Tests now prefer:

- `DEFAULT_ARTIFACT_ID` / `CalendarVersion.default()`
- `SETTINGS.calendar_lineage_id` and derived lineage strings
- Registry `current` artifact (via `DEFAULT_ARTIFACT_ID`)
- Manifest values for artifact-specific fields

No new hardcoded artifact IDs introduced.

### Verification

Repository test scan: **zero** remaining `calendar_v1-1-12` or `calendar == "12"` assertions in `tests/`.

---

## Task 2 — Window Count Forensic Audit (445 vs 444)

### Verdict: **A. Expected and intentional** (given current compile semantics)

Not a certification defect. A metadata naming asymmetry worth documenting.

### Measured counts (`calendar_v1-1-1`)

| Source | Count | Basis |
|--------|-------|-------|
| `dynamic_registry.zodiac_windows` | **444** | Dynamic indexer windows (indices `0`–`443`) |
| `registry.json` → `zodiac_window_count` | **444** | `len(dynamic.zodiac_windows)` at build time |
| `month_panels/` files | **444** | `0000.json`–`0443.json` |
| `manifest.json` → `month_panel_count` | **444** | Compile loop length |
| Unique `zodiac_window_index` on `calendar_days` | **445** | Indices `0`–`444` |
| `compiled.zodiac_window_indices` | **445** | Sorted unique day indices |
| `manifest.json` → `zodiac_window_count` | **445** | `len(compiled.zodiac_window_indices)` |

### Root cause

Two different counting bases are used at compile time:

1. **Month panel materialization** (`compile_calendar_artifact`):

```python
window_count = len(cache.dynamic_registry.zodiac_windows)  # 444
for zw in range(window_count):
    month_panels[zw] = build_month_panel(...)
```

2. **Manifest `zodiac_window_count`**:

```python
"zodiac_window_count": len(compiled.zodiac_window_indices),  # 445
```

`zodiac_window_indices` is built from **calendar day instances**, not dynamic windows:

```python
indices = tuple(sorted({d.zodiac_window_index for d in calendar_registry.calendar_days}))
```

### The extra index

| Field | Value |
|-------|-------|
| Orphan index | **444** |
| Calendar days at index 444 | **1** |
| Dynamic window entry at 444 | **None** |
| Month panel file `0444.json` | **Not generated** |

Index `444` is a **terminal horizon orphan day**: one calendar day references `zodiac_window_index=444`, but the dynamic registry defines only 444 navigable zodiac windows (`0`–`443`). The day sits beyond the last dynamic window boundary (~year 37 horizon edge).

### Why certification remains correct

Phase 14 certification sweeps:

```python
window_count = len(live.cache.dynamic_registry.zodiac_windows)  # 444
for zw in range(window_count):
    compare live vs artifact month_panel(zw)
```

Certification tests **navigable month panels**, not orphan day indices. Result: **444 / 444 PASS**, zero mismatches.

### Impact assessment

| Area | Affected? |
|------|-----------|
| Phase 14 certification | No — uses dynamic window count |
| HTTP `/calendar/month` navigation | No — indices `0`–`443` |
| Artifact purity (18D.3) | No |
| AST resolution (18D.4) | No — temporal index covers dynamic windows |
| Runtime artifact load | No |

### Recommended future action (out of scope for 18D.7A)

Optional metadata clarification in a later phase (not required for release):

- Rename manifest field to `compiled_day_window_index_count`, or
- Align manifest `zodiac_window_count` with `month_panel_count` and document orphan index separately

**No compile change made in 18D.7A** — forensic only.

---

## Task 3 — Certification Re-run

**Command:**

```bash
poetry run python -m pytest \
  tests/test_calendar_phase13_provider.py \
  tests/test_calendar_phase14_artifact_certification.py \
  tests/test_calendar_phase15_artifact_lifecycle.py \
  tests/test_calendar_phase15_5_configuration.py \
  tests/test_calendar_phase17_phase_event_timestamp.py \
  tests/test_calendar_phase18d3_artifact_purity.py \
  tests/test_calendar_phase18d4_ast_boundary.py \
  tests/test_calendar_phase18d5b_calendar_service.py \
  -q
```

### Results

| Suite | Tests | Result |
|-------|-------|--------|
| Phase 13 — Provider delegation | 6 | **PASS** |
| Phase 14 — Artifact certification | 4 | **PASS** (444/444 windows via `test_full_phase14_certification_passes`) |
| Phase 15 — Artifact lifecycle | 13 | **PASS** |
| Phase 15.5 — Configuration | 11 | **PASS** |
| Phase 17 — Phase event timestamp | 12 | **PASS** |
| Phase 18D.3 — Artifact purity | 9 | **PASS** |
| Phase 18D.4 — AST boundary | 5 | **PASS** |
| Phase 18D.5B — Calendar service | 6 | **PASS** |
| **Total** | **57** | **57 PASS / 0 FAIL** |

### Phase 14 detail

- `test_full_phase14_certification_passes` — **PASS**
- Identity check — **PASS**
- Global structure — **PASS**
- Window failures — **0**
- Hash mismatches — **0**

---

## Task 4 — Release Readiness Report

### Test status

| Metric | Value |
|--------|-------|
| Total pass | **57** |
| Total fail | **0** |
| Remaining stale-assertion failures | **0** |

### Window count explanation

**Expected asymmetry**, not a blocking defect:

- `manifest.zodiac_window_count = 445` counts unique day-level window indices (includes orphan index `444`).
- `month_panel_count = 444` counts materialized navigable panels from dynamic windows.
- Certification correctly validates all **444** navigable panels.

### Current release configuration

| Item | Value |
|------|-------|
| Registry `current` | `calendar_v1-1-1` |
| `DEFAULT_ARTIFACT_ID` | `calendar_v1-1-1` |
| `SETTINGS.calendar_engine_version` | `1` |
| `SETTINGS.mode` | `artifact` |
| Registered artifacts | `calendar_v1-1-12`, `calendar_v1-1-1` |

### Release readiness verdict

## **A. Release-ready**

The certified artifact system is ready for packaging:

- Canonical artifact `calendar_v1-1-1` promoted and certified
- All targeted test suites pass with zero failures
- Stale version assertions eliminated
- Window-count discrepancy explained and non-blocking
- No behavior, API, or compile changes required

### Non-blocking follow-ups (future phases)

1. Optional manifest field semantics clarification (`zodiac_window_count` vs `month_panel_count`)
2. Optional documentation note on orphan horizon day index `444` in compile pipeline docs

---

## Related documents

- [Phase 18D.3 Artifact Purity](CALENDAR_PHASE18D3_ARTIFACT_PURITY.md)
- [Phase 18D.4 AST Boundary](CALENDAR_PHASE18D4_AST_BOUNDARY_ISOLATION.md)
- [Phase 18D.5B Calendar Service](CALENDAR_PHASE18D5B_CALENDAR_SERVICE_CONSOLIDATION.md)
- [Phase 18D.5A Completeness Audit](CALENDAR_PHASE18D5A_ARTIFACT_COMPLETENESS_AUDIT.md)
