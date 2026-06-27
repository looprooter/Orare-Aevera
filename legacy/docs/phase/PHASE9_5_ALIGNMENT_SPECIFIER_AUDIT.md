# Phase 9.5 — ALIGNMENT_SPECIFIER Audit

**Date:** 2026-06-01  
**Scope:** Specifier extension only. No indexer, synthesizer, API, UI, graph, or resolver changes.

---

## Executive summary

Phase 9.5 introduces **`CALENDAR_SPECIFIER/ALIGNMENT_SPECIFIER`** — a declarative **constraint contract** that freezes anchor alignment rules separately from calendar grammar.

Version bumped: **`calendar_v1-0-0` → `calendar_v1-0-1`** (spec axis C only; cosmology and event graph unchanged).

---

## What rules were introduced

| Rule ID | Name | Constraint |
|---------|------|------------|
| ALIGN-1 | Solar year alignment | Aries ingress; Aries Day 1 = Solar Year Day 1 |
| ALIGN-2 | Season alignment | VE/SS/ASE/WS on Day 1 of Aries/Cancer/Libra/Capricorn |
| ALIGN-3 | Lunar week alignment | NM/FQ/FM/LQ each anchor Day 1 of a lunar week |
| ALIGN-4 | Phase-to-column alignment | Col 1 = anchor; cols 2–8 = derived illumination |
| ALIGN-5 | Fixed column semantics | Day position N must equal column N; no reflow |
| ALIGN-6 | Solar–lunar coupling | 1:1 temporal intervals; solar ordinal displayed only |
| ALIGN-7 | Alignment ≠ structure | No rows/panels/padding/overflow/grid in alignment layer |
| ALIGN-8 | Indexer respects alignment | Alignment overrides conflicting grouping |
| ALIGN-9 | Synthesizer must not re-align | Group only; never shift or reorder anchors |

Machine-readable: `ALIGNMENT_SPECIFIER/alignment_rules.py`  
English authoritative: `ALIGNMENT_SPECIFIER/README.md`

---

## What layer each rule belongs to

| Rule | Authoritative layer | Consumed by |
|------|---------------------|-------------|
| ALIGN-1 … ALIGN-7 | **ALIGNMENT_SPECIFIER** | CALENDAR_INDEXER (target), validation |
| ALIGN-8 | **ALIGNMENT_SPECIFIER** (obligation) | DYNAMIC_CYCLE_INDEXER, CALENDAR_INDEXER |
| ALIGN-9 | **ALIGNMENT_SPECIFIER** (prohibition) | CALENDAR_SYNTHESIZER (read-only obligation) |

Grammar rules (SI-day length, lunar month NM→NM, month panel illumination map) remain in **`specification.py`** / parent README — not duplicated as structure in alignment module.

---

## What layer is prohibited from using/defining alignment

| Layer | Prohibited action |
|-------|-------------------|
| **UI** | Re-index columns; reflow weeks; infer anchors |
| **API** | Recompute day/column mapping; shift overflow for aesthetics |
| **CALENDAR_SYNTHESIZER** | Re-anchor, reorder, or reinterpret day positions (Rule 9) |
| **EVENT_GRAPHS** | Any calendar layout or alignment policy |
| **EVENT_RESOLVER** | Any calendar structure |
| **CYCLES** | Timestamps or alignment |

Flags: `PROHIBITED_ALIGNMENT_MUTATION_LAYERS`, `SYNTHESIZER_MUST_NOT_REALIGN`

---

## Version update

| Axis | Before | After |
|------|--------|-------|
| A — Cosmology | `cosmology_v1` | `cosmology_v1` (unchanged) |
| B — Event graph | `event_graph_v1-0` | `event_graph_v1-0` (unchanged) |
| C — Calendar spec | `calendar_v1-0-0` | **`calendar_v1-0-1`** |

`DEFAULT_SPECIFICATION` → `CALENDAR_V1_0_1`  
`CALENDAR_V1_0_0` retained for revision history.

Legacy `calendar_v1.0` in EVENT_GRAPHS JSON **unchanged**.

---

## Cleanup directive (documented, not executed)

Long-term removal from **DYNAMIC_CYCLE_INDEXER** / legacy path:

| Item | Target home |
|------|-------------|
| `panel_membership` | CALENDAR_SYNTHESIZER |
| `is_overflow_prev` / `is_overflow_next` | CALENDAR_SYNTHESIZER / API DTO |
| Illumination cols 2–8 derivation | CALENDAR_SPECIFIER grammar + Synthesizer |
| 8-column chunking / row construction | CALENDAR_INDEXER |

These are **not alignment rules** — they are structure/layout concerns mis-placed during Phase 8.

---

## What was explicitly NOT changed

| Component | Status |
|-----------|--------|
| `month_grid.py` | Unchanged |
| AstroApp UI | Unchanged |
| `DynamicCycleIndexer.index()` runtime | Unchanged |
| `CalendarProjector` | Unchanged |
| EVENT_GRAPHS JSON | Unchanged |
| EVENT_RESOLVER | Unchanged |
| COSMOLOGY | Unchanged |
| Resolved timestamps | Unchanged |

No new calendar instance types. No alignment validation wired into production pipeline yet.

---

## Deliverables checklist

| # | Deliverable | Path |
|---|-------------|------|
| 1 | ALIGNMENT_SPECIFIER module | `CALENDAR/CALENDAR_SPECIFIER/ALIGNMENT_SPECIFIER/` |
| 2 | Updated specifier docs | `CALENDAR/CALENDAR_SPECIFIER/README.md` |
| 3 | Version bump to v1-0-1 | `CALENDAR/CALENDAR_SPECIFIER/version.py` |
| 4 | This audit | `docs/PHASE9_5_ALIGNMENT_SPECIFIER_AUDIT.md` |
| 5 | Tests | `tests/test_calendar_phase9_5_alignment.py` |

---

## Intent

Hidden structural assumptions (anchor placement, column semantics, no reflow) are extracted from code comments and **frozen into a declarative constraint system** so future work stops:

- row drift
- column drift
- “helpful” re-indexing
- UI-driven calendar mutation

**Next phase (not 9.5):** wire alignment validators into `CALENDAR_INDEXER` migration and remove policy from legacy indexer path.

---

*End of Phase 9.5 audit.*
