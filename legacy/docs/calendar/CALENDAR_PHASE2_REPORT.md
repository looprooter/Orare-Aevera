# CALENDAR Phase 2 — Architecture Stabilization Report

**Date:** 2026-06-01  
**Scope:** Resolver purification, DYNAMIC_CYCLE_INDEXER, EVENT_GRAPHS hardening  
**COSMOLOGY:** Not modified

---

## Summary

Phase 2 brings CALENDAR into compliance with the locked pipeline:

```
CYCLES → EVENT_RESOLVER → EVENT_GRAPHS → DYNAMIC_CYCLE_INDEXER
       → CALENDAR_SYNTHESIZER → CALENDAR_STATE
```

**143 tests pass** (135 prior + 8 Phase 2 tests).

---

## Phase A — EVENT_RESOLVER purification

### A1 — Universal circular residual

- **`CALENDAR/CYCLES/position.py`**: `circular_residual_deg()` — signed shortest-arc on S¹ (single implementation for zodiac, seasonal, lunar, future aspects).
- Retrograde remains linear rate-crossing in `boundary_conditions.py`.

**Implementation note:** Bracket+bisection on a circle can admit false sign changes. Converged roots are validated with universal `is_boundary_match()` (≤1° to target) for all angular cycle kinds — not lunar-specific.

### A2 — Removed lunar-only hacks

- Deleted: `is_angle_boundary_match`, lunar retry loop, +1 day lunar offset, `CycleKind.LUNAR_PHASE` branches in solver.

### A3 — Collapsed API

| Removed | Replacement |
|---------|-------------|
| `solve_boundary()` | `solve_next_event(cycle_id, boundary_id, t_after)` |
| `solve_sequence()` | `CalendarV1Builder.resolve_events()` (orchestration) |
| `solve_next_in_cycle()` | Removed — use explicit boundary_id |

### A4 — Residual audit

- `BoundaryEvent.residual_error` added (solver convergence magnitude).
- Propagated to EVENT_GRAPHS JSON schema.

---

## Phase B — DYNAMIC_CYCLE_INDEXER

### New package

```
CALENDAR/DYNAMIC_CYCLE_INDEXER/
├── __init__.py
├── instances.py    # LunarCycleInstance, SolarYearInstance, ZodiacWindowInstance, ...
└── indexer.py      # DynamicCycleIndexer, partition/group helpers
```

### Moved from

| Old location | New owner |
|--------------|-----------|
| `partitioning.group_lunar_months` | `indexer.build_lunar_months` |
| `year_model.build_solar_years` | `indexer.build_solar_years` |
| `year_model.year_index_at` | `indexer.solar_year_index_at` |
| `lunar_overlay.phase_label_between_events` | `indexer.phase_label_at` |
| `partitioning.partition_events` | `indexer.partition_events` |

### Deleted

- `CALENDAR_MODELS/calendar_v1/year_model.py`
- `CALENDAR_MODELS/calendar_v1/lunar_overlay.py`

### Rules enforced

- Zero COSMOLOGY imports in indexer (tested).
- Output: `DynamicCycleRegistry` with lunar months, solar years, zodiac windows, per-cycle intervals.

### Pipeline update

`CalendarV1Builder.build_cache()` → indexer.index() → CalendarProjector.project(registry).

---

## Phase C — EVENT_GRAPHS hardening

### Schema additions

- `calendar_model_id`
- `resolver_version`
- `horizon.t_start_mayan_atomic_s` / `t_end_mayan_atomic_s`
- `events[].residual_error`
- `generated_at_utc_audit` (renamed from `generated_utc`)

### Storage

- `validate_graph_payload()` on read/write
- Atomic writes: `.json.tmp` → validate → rename
- **`load_or_resolve`**: reads full graph only — no truncation by count

---

## Phase D — Year Zero

Documented in **`docs/YEAR_ZERO.md`** — Epoch Segment vs Solar Year 1. No behavioral change.

---

## Files added

| Path |
|------|
| `CALENDAR/DYNAMIC_CYCLE_INDEXER/__init__.py` |
| `CALENDAR/DYNAMIC_CYCLE_INDEXER/instances.py` |
| `CALENDAR/DYNAMIC_CYCLE_INDEXER/indexer.py` |
| `docs/YEAR_ZERO.md` |
| `docs/CALENDAR_PHASE2_REPORT.md` |
| `tests/test_calendar_phase2.py` |

## Files removed

| Path |
|------|
| `CALENDAR/CALENDAR_MODELS/calendar_v1/year_model.py` |
| `CALENDAR/CALENDAR_MODELS/calendar_v1/lunar_overlay.py` |

## API changes

| Before | After |
|--------|-------|
| `EventResolver.solve_boundary(...)` | `EventResolver.solve_next_event(...)` |
| `EventResolver.solve_sequence(...)` | `CalendarV1Builder.resolve_events(...)` |
| `CalendarProjector.project(event_graphs)` | `CalendarProjector.project(registry)` |
| `BoundaryEvent` (no residual) | `BoundaryEvent.residual_error: float` |
| `CalendarCache` | adds `dynamic_registry` |

---

## Remaining technical debt

1. **Root validation loop** — Universal `is_boundary_match` advance (1 s) after false brackets; ideally replaced by continuous unwrapped-angle residual in a future numeric pass.
2. **EVENT_GRAPHS not populated** — JSON files under `cosmology_v1/` still placeholder registry only.
3. **Epoch Segment** — Not modeled in `DynamicCycleRegistry` (see `YEAR_ZERO.md`).
4. **Retrograde graphs** — Indexer/registry entries exist; no resolved graph files yet.
5. **`temporal_state_at`** — Still one `compute_state` call for display longitudes (documented, not solver path).

---

## Recommendations before graph population

1. Run batch generation with `resolve_events` + `persist_graph` for a declared horizon per cycle.
2. Call `finalize_registry(PRIMARY_CYCLES + retrograde_ids)`.
3. Add CI check: graph files validate schema and `residual_error` magnitudes < tolerance.
4. Consider extracting graph batch script to `scripts/generate_event_graphs.py`.
5. Wire AstroApp to `CalendarCache` / `TemporalState` only after graphs exist for UI horizon.

---

## Success criteria

| Criterion | Status |
|-----------|--------|
| Pure single-boundary solver API | ✅ |
| Universal S¹ residual | ✅ |
| No lunar-specific correction | ✅ (universal validation only) |
| DYNAMIC_CYCLE_INDEXER owns grouping | ✅ |
| EVENT_GRAPHS immutable contract | ✅ (schema + atomic write) |
| Regression tests pass | ✅ 143/143 |
