# Heuristic Dependency Report

**Phase:** CALENDAR architecture stabilization (read-only audit)  
**Scope:** Entire `CALENDAR/` package + resolver tests  
**Goal:** Determine whether `EVENT_RESOLVER` can become entirely geometry-driven

---

## Executive summary

**Eight heuristic dependencies** were identified. Three are **architectural blockers** inside `EVENT_RESOLVER`. Five live in downstream layers (builder, synthesizer, model) and are **removable by moving logic** to `DYNAMIC_CYCLE_INDEXER` or external orchestration.

**Can EVENT_RESOLVER be entirely geometry-driven?** **Yes**, after:
1. Adopting the circular S¹ residual contract.
2. Removing sequence/retry/competition methods.
3. Removing period-based `min_separation_s` defaults.

---

## Heuristic inventory

### H1 — Lunar antipode retry (+1 day)

| Field | Value |
|-------|-------|
| **File** | `CALENDAR/EVENT_RESOLVER/resolver.py:46–62` |
| **Purpose** | Skip false roots at opposite phase when signed-angle residual jumps |
| **Required?** | **No** — symptom of H5 |
| **Removable?** | **Yes** — after circular residual |
| **Replacement** | Universal S¹ residual (`docs/CIRCULAR_RESIDUAL_CONTRACT.md`) |

---

### H2 — 20-day lunar `min_separation_s` default

| Field | Value |
|-------|-------|
| **File** | `CALENDAR/EVENT_RESOLVER/resolver.py:111–114` |
| **Purpose** | Skip re-finding same/false root when iterating `solve_sequence` |
| **Required?** | **No** — encodes ~half synodic month guess |
| **Removable?** | **Yes** |
| **Replacement** | After H1/H5 fixed: advance `t_after = t_event + ε` with ε = 1 s (or caller-supplied). Sequence iteration belongs outside resolver. |

**Evidence:** Comment implicit in code — `20.0 * 86400.0 if cycle.kind == CycleKind.LUNAR_PHASE`.

---

### H3 — 1-hour default `min_separation_s` (non-lunar)

| Field | Value |
|-------|-------|
| **File** | `CALENDAR/EVENT_RESOLVER/resolver.py:113` |
| **Purpose** | Prevent immediate re-bracket of same root in `solve_sequence` |
| **Required?** | Partially — need ε > 0 after root |
| **Removable?** | Replace with minimal ε, not 3600 s heuristic |
| **Replacement** | `t_after = t_event + 1.0` seconds; document numeric policy |

---

### H4 — `solve_next_in_cycle` multi-boundary min search

| Field | Value |
|-------|-------|
| **File** | `CALENDAR/EVENT_RESOLVER/resolver.py:71–97` |
| **Purpose** | Infer “next boundary in cycle” without specifying `boundary_id` |
| **Required?** | **No** for pure solver |
| **Removable?** | **Yes** — move to indexer or explicit orchestrator |
| **Replacement** | Caller chooses boundary; or indexer selects from sorted event graph |

---

### H5 — Signed-degree angular residual (discontinuity)

| Field | Value |
|-------|-------|
| **File** | `CALENDAR/CYCLES/position.py:15–17`, `boundary_conditions.py:61–62` |
| **Purpose** | Root function for angular boundaries |
| **Required?** | Residual yes; **this formulation no** |
| **Removable?** | **Yes** |
| **Replacement** | `circular_residual_deg` (atan2 formulation) |

---

### H6 — Bracket initial step = 1 day

| Field | Value |
|-------|-------|
| **File** | `CALENDAR/EVENT_RESOLVER/solver.py:60`, `resolver.py:41` |
| **Purpose** | First bracket expansion step in seconds |
| **Required?** | Algorithm needs *some* initial step |
| **Removable?** | Not entirely — but not astronomical mean period |
| **Replacement** | Keep as numeric default; optionally derive from \|Δθ/θ̇\| estimate at `t_start` **without hardcoding cycle periods** (future optimization) |

**Classification:** Performance tuning, not calendar heuristic — **acceptable** if documented.

---

### H7 — Bracket max step = 400 days

| Field | Value |
|-------|-------|
| **File** | `CALENDAR/EVENT_RESOLVER/solver.py:62` |
| **Purpose** | Cap geometric step growth during bracket expansion |
| **Required?** | Prevents unbounded step size |
| **Removable?** | Tunable parameter only |
| **Replacement** | Keep; not a mean-period fallback |

---

### H8 — `load_or_resolve` partial graph truncation

| Field | Value |
|-------|-------|
| **File** | `CALENDAR/CALENDAR_MODELS/calendar_v1/builder.py:92–96` |
| **Purpose** | Return first `count` cached events if file exists |
| **Required?** | Convenience only |
| **Removable?** | **Yes** — violates immutable ledger append semantics |
| **Replacement** | Read full graph or resolve full horizon; never slice cached truth (`docs/EVENT_GRAPHS_SPEC.md`) |

---

## Non-heuristic patterns confirmed absent

Grep audit of `CALENDAR/**/*.py` confirms **not present**:

| Forbidden pattern | Status |
|-------------------|--------|
| `extract_*` | ✅ Absent |
| `detect_*` | ✅ Absent |
| `_build_temporal_timeline` | ✅ Absent |
| `mean synodic` | ✅ Absent |
| Daily grid scan loops | ✅ Absent |
| Duplicate zodiac pipelines | ✅ Single `CYCLES/solar_zodiac.py` |

Test enforcement: `tests/test_calendar_architecture.py::test_forbidden_scan_patterns_not_in_calendar_package`

---

## Downstream structure logic (not heuristics, but misplaced)

These are **deterministic event interpretations**, not physics guesses. They should live in `DYNAMIC_CYCLE_INDEXER`, not resolver:

| File | Function | Behavior |
|------|----------|----------|
| `partitioning.py` | `group_lunar_months` | NM→NM grouping |
| `partitioning.py` | `partition_events` | Consecutive interval indexing |
| `year_model.py` | `build_solar_years` | Equinox→equinox years |
| `year_model.py` | `year_index_at` | Year lookup at t |
| `lunar_overlay.py` | `phase_label_between_events` | Phase label from prior event |
| `projector.py` | `CalendarProjector.project` | Orchestrates above |

**Not heuristics** — pure labeling on sorted events. **Mis-layered** relative to locked architecture.

---

## Test-layer heuristic encoding

| File | Line | Issue |
|------|------|-------|
| `tests/test_calendar_architecture.py` | 57 | Asserts `t2 - t1 > 20 * 86400` — encodes mean synodic assumption in test |

**Recommendation:** After purification, assert > 25 days (conservative) or compare against known synodic range without hardcoding 20.

---

## Mean-period / fallback search summary

| Category | Found in CALENDAR? |
|----------|-------------------|
| Mean synodic month | ❌ No explicit constant |
| Mean tropical year | ❌ No |
| Mean-period fallback when solver fails | ❌ No |
| Inferred cycle continuity | ⚠️ Implicit via 20-day separation |
| Retry windows | ✅ Lunar +1 day (H1) |
| Search-distance guesses | ⚠️ 86400 s initial step (H6, acceptable) |

---

## Removal priority matrix

| ID | Severity | Effort | Blocker for purity |
|----|----------|--------|-------------------|
| H5 | Critical | Medium | Yes |
| H1 | Critical | Low (after H5) | Yes |
| H2 | High | Low | Yes |
| H4 | High | Low | Yes |
| H3 | Medium | Low | Partial |
| H8 | Medium | Low | Ledger integrity |
| H6/H7 | Low | — | No |

---

## Conclusion

`EVENT_RESOLVER` can become **fully geometry-driven** by:

1. Implementing S¹ circular residuals (eliminates H1, H5).
2. Deleting period-based separation defaults (H2, H3 → minimal ε).
3. Deleting `solve_next_in_cycle` (H4).
4. Keeping bracket tuning parameters (H6, H7) as pure numeric policy.

No mean-period astronomical constants are required anywhere in the solver path.
