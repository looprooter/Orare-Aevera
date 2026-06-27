# EVENT_RESOLVER Audit

**Phase:** CALENDAR architecture stabilization (read-only audit)  
**Date:** 2026-06-01  
**Scope:** `CALENDAR/EVENT_RESOLVER/` and resolver call sites  
**COSMOLOGY:** Not modified

---

## Executive summary

`EVENT_RESOLVER` is **mostly** solver-driven but is **not yet mathematically minimal**. The core path (`residual_for_boundary` → `bracket_root` → `bisection` → timestamp) is correct in intent. Several methods and heuristics violate the locked decision that the resolver must **only** discover when a boundary condition becomes true.

**Verdict:** Not solver-pure. Requires purification before new features or UI integration.

---

## Intended contract (locked)

| Allowed | Forbidden |
|---------|-----------|
| Map `CYCLES` static boundaries → residual functions | Sequence construction |
| Call `CosmicState(t)` only via injected `state_at` | Cycle indexing / labeling |
| Find next root after `t_start` in search direction | Calendar structure |
| Return raw timestamp + boundary identity + residual | Mean-period fallbacks |
| Bracket expansion + bisection | Event grouping / reordering |

---

## File inventory

| File | Role | Purity |
|------|------|--------|
| `event_definition.py` | `BoundaryEvent` dataclass | ✅ Storage shape only |
| `boundary_conditions.py` | Residual construction from `CYCLES` | ⚠️ Residual model incomplete (see circular contract) |
| `solver.py` | Bracket + bisection | ✅ Pure numeric |
| `resolver.py` | Public API | ❌ Multiple violations |
| `__init__.py` | Re-exports | ✅ |

---

## Violations found

### V1 — Lunar antipode retry loop (ARCHITECTURAL)

**Location:** `CALENDAR/EVENT_RESOLVER/resolver.py` lines 46–62

```python
for _ in range(8):
    result = solve_root(...)
    if cycle.kind != CycleKind.LUNAR_PHASE or is_angle_boundary_match(...):
        break
    t_cursor = result.mayan_atomic_s + 86400.0 * direction
```

**Issue:** Post-solve validation and +1-day retry is a **cycle-specific hack** compensating for a non-universal angular residual. It assumes false roots occur ~1 day away and that lunar phase needs special treatment inside the solver.

**Classification:** Architectural — violates “NO ad-hoc retry logic for phase ambiguity”.

**Recommended fix:** Replace `unwrap_angle_residual` with the circular S¹ contract (`docs/CIRCULAR_RESIDUAL_CONTRACT.md`). Remove retry loop entirely.

---

### V2 — `solve_sequence` with period heuristics (ARCHITECTURAL)

**Location:** `CALENDAR/EVENT_RESOLVER/resolver.py` lines 99–126

**Issue:**
- Iterates `count` times — assumes periodic repetition of the same boundary.
- Default `min_separation_s = 20 * 86400` for lunar phase — **mean-period assumption** (~20 days) to skip false roots caused by V1’s underlying residual bug.
- Default `3600` s for other cycles — arbitrary skip window.

**Classification:** Architectural — sequence structure and period guessing belong in a post-processor or caller loop, not the resolver core.

**Recommended fix:**
- Reduce to thin wrapper: `for _ in range(n): t = solve_next_event(...).t; t_start = t + ε`.
- Remove cycle-kind-specific `min_separation_s` defaults; use minimal ε (e.g. 1 s) or require caller to pass `t_after` explicitly.
- Long-term: delete wrapper from resolver; callers / graph builder iterate.

---

### V3 — `solve_next_in_cycle` boundary competition (ARCHITECTURAL)

**Location:** `CALENDAR/EVENT_RESOLVER/resolver.py` lines 71–97

**Issue:** Solves **all** boundaries in a cycle, then selects `min(mayan_atomic_s)` — this is **structural inference** (“which boundary comes next in the cycle graph”) not pure single-condition solving.

**Classification:** Architectural — conflates multi-boundary topology with physics.

**Recommended fix:** Remove or move to `DYNAMIC_CYCLE_INDEXER` / graph builder. Resolver exposes only `solve_next_event(cycle_id, boundary_id, t_after)`.

---

### V4 — Non-minimal event output (ARCHITECTURAL)

**Location:** `CALENDAR/EVENT_RESOLVER/event_definition.py`, `boundary_conditions.py` `make_boundary_event`

**Current output:**
```python
BoundaryEvent(
    event_type, cycle_id, boundary_id,
    mayan_atomic_s, metadata={label, target_angle, elongation/sun_lon, ...}
)
```

**Locked target output:**
```python
Event { cycle_id, boundary_id, t_event, residual_error }
```

**Issue:**
- `event_type` duplicates `cycle_id` kind.
- `metadata` includes labels from `CYCLES` (acceptable as static copy) **and** re-evaluated geometry (`elongation_deg`, `sun_longitude_deg`) via extra `state_at` call — blurs solver vs observation.
- **`residual_error` is computed in `SolveResult` but discarded** before event construction.

**Classification:** Architectural (shape); performance-related (extra `state_at` in `make_boundary_event`).

**Recommended fix:** Propagate `SolveResult.residual` into event record. Make geometry metadata optional or move to graph builder audit pass.

---

### V5 — Signed-angle residual discontinuity (ARCHITECTURAL / MATHEMATICAL)

**Location:** `CALENDAR/CYCLES/position.py` `unwrap_angle_residual`  
**Used by:** `CALENDAR/EVENT_RESOLVER/boundary_conditions.py`

**Issue:** Linear signed shortest-arc in degrees has a **jump at ±180°**, producing spurious bracket sign changes. This is the root cause of V1 (lunar hack). Solar zodiac and seasonal cycles are less affected because targets are sparse and motion is monotonic over bracket windows, but the math is still not S¹-correct globally.

**Classification:** Architectural — requires universal circular contract, not per-cycle fixes.

**Recommended fix:** See `docs/CIRCULAR_RESIDUAL_CONTRACT.md`.

---

### V6 — Bracket expansion parameters (PERFORMANCE)

**Location:** `CALENDAR/EVENT_RESOLVER/solver.py` `bracket_root`

| Parameter | Value | Notes |
|-----------|-------|-------|
| `initial_step_s` | 86400 (1 day) | Default search step |
| `max_expand` | 48 | Up to ~48 expansions |
| `max_step_s` | 400 days | Cap on step growth |
| `step` multiplier | 1.6× geometric | |

**Issue:** Not calendar logic, but **implicit time-scale assumptions** about how quickly roots appear. Could fail for fast-moving bodies or very tight brackets if misconfigured.

**Classification:** Performance / robustness — acceptable in solver if documented as numeric policy, not astronomical period knowledge.

**Recommended fix:** Keep in `solver.py`; document as algorithm tuning. Optionally accept cycle-agnostic `initial_step_s` from caller.

---

### V7 — Retrograde residual is non-angular (ACCEPTABLE)

**Location:** `boundary_conditions.py` lines 34–48

**Issue:** None — longitude **rate** crossing zero is a legitimate non-S¹ residual. `target_angle_deg=0` on `StaticBoundary` is a placeholder; actual residual is rate.

**Classification:** Acceptable — document as separate **RateCrossing** residual family in circular contract.

---

## Methods that ARE pure (keep)

| Method | Assessment |
|--------|------------|
| `residual_for_boundary` | ✅ Maps static cycle → `f(t)` (pending S¹ fix) |
| `bracket_root` / `bisection` / `solve_root` | ✅ Numeric only |
| `solve_boundary` (core path, minus V1 retry) | ✅ Single condition, single root |
| `default_state_fn` → `compute_state` | ✅ Required COSMOLOGY injection |

---

## Downstream leakage (not in EVENT_RESOLVER but affects purity story)

| Location | Issue |
|----------|-------|
| `CALENDAR/CALENDAR_MODELS/calendar_v1/builder.py` `load_or_resolve` | Truncates cached graph to `count` — partial graph semantics |
| `CALENDAR/CALENDAR_SYNTHESIZER/partitioning.py` `group_lunar_months` | Dynamic cycle grouping in synthesizer — belongs in `DYNAMIC_CYCLE_INDEXER` |
| `CALENDAR/CALENDAR_MODELS/calendar_v1/year_model.py` | Year indexing from equinox pairs — belongs in indexer |

These are **outside** EVENT_RESOLVER but confirm structure logic has not been fully separated.

---

## Purity scorecard

| Criterion | Status |
|-----------|--------|
| Single boundary → single root | ⚠️ Lunar retry undermines |
| No sequence / indexing | ❌ `solve_sequence`, `solve_next_in_cycle` |
| No mean-period assumptions | ❌ 20-day lunar separation |
| No calendar concepts | ✅ |
| No COSMOLOGY beyond `state_at(t)` | ⚠️ Extra calls in `make_boundary_event` |
| Output is raw physics timestamp | ⚠️ Missing `residual_error` |
| Universal angular residual | ❌ Signed-degree discontinuity |

---

## Recommended implementation order (post-audit)

1. Implement circular S¹ residual in `CYCLES/position.py` (contract doc first — done).
2. Remove lunar antipode retry (V1).
3. Collapse API to `solve_next_event(cycle_id, boundary_id, t_after) → Event`.
4. Demote `solve_sequence` to external helper or delete.
5. Remove `solve_next_in_cycle`.
6. Add `residual_error` to event record.
7. Move grouping/indexing to `DYNAMIC_CYCLE_INDEXER`.

---

## Conclusion

**Is EVENT_RESOLVER truly solver-only today?** **No.** The numeric core is sound, but three API surfaces (`solve_sequence`, `solve_next_in_cycle`, lunar retry) embed structure assumptions and period heuristics that must be removed. The angular residual must be upgraded to a universal S¹ formulation before retry logic can be safely deleted without regressions.
