# Phase 11.13 — SWAS v1 (Synthesizer Week Assignment Spec)

## Scope

SWAS v1 is a **CALENDAR_SYNTHESIZER-only** transformation. It does not modify:

- EVENT_GRAPH / COSMOLOGY / DYNAMIC_CYCLE_INDEXER
- CALENDAR_INDEXER (phase-anchored interval truth remains frozen)

## Core rule

Each SI-day interval `D` is assigned to exactly one lunar week by **nearest phase anchor**:

```
W_k = argmin_i |center(D) - A_i|
```

Where:

- `center(D) = (start(D) + end(D)) / 2`
- `A_i` = quarter-phase anchor timestamp from EVENT_GRAPH (`lunar_phase`)
- Ties resolve to the **earlier** anchor timestamp (deterministic)

## Week formation

1. Group SI-days by assigned anchor instance ID
2. Order members by `start_mayan_atomic_s` ascending
3. No splitting, merging, length enforcement, or next-anchor cutoff
4. Natural week lengths emerge from proximity geometry (typically 7–8 days)

## Synthesizer output

`LunarWeek` (see `week_builder.py`):

| Field | Description |
|---|---|
| `week_id` | Sequential synthesizer week index |
| `anchor_id` | Dominant phase anchor instance |
| `si_day_members` | Ordered SI-day membership |
| `start_timestamp` / `end_timestamp` | Span of members |
| `length` | Derived count only |

No projection fields: no `panel_membership`, overflow flags, `max_cols`, or UI grid assumptions.

## Implementation

| Module | Role |
|---|---|
| `lunar_week_assignment.py` | Nearest-anchor partition + diagnostics |
| `week_builder.py` | Week grouping + `SwasWeekModel` |
| `month_projection.py` | Month rows from SWAS weeks |
| `panel_projection.py` | Overflow cohabitation from SWAS weeks |

## Validation oracle

`tests/test_calendar_swas_v1_assignment.py` validates:

1. Every SI-day assigned exactly once
2. Nearest-anchor geometry rule
3. Deterministic re-run stability
4. No double assignment
5. Reconstruction from midpoint + anchor timestamps only

Diagnostics emitted:

- Week-length histogram
- Assignment distance distribution
- Tie-break event count

## Architectural principle

> **Indexer truth defines phase-anchored intervals. Synthesizer SWAS defines presentation week membership by nearest-anchor geometry.**

---

*Phase 11.13 — synthesizer-only, deterministic, audit-ready.*
