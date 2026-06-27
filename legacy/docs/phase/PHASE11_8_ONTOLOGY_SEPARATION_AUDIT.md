# Phase 11.8 — Calendar Ontology Separation Audit

**Indexer:** `calendar_indexer_v6_truth_layer`
**Verdict:** **PARTIAL** — Ontology leakage detected: 2 INDEXER_PRESENTATION_COUPLING hit(s). Astronomy/alignment/indexing core is sound; residual issues are projection concepts in indexer.

## Root Cause Summary

Remaining behavior is primarily ontology leakage (INDEXER ↔ UI/projection concepts), not bad astronomy or alignment. Astronomy: EVENT_GRAPH clean (0 calendar token hits). Alignment: specifier/ALIGN own column cardinality (11 refs). Indexing: phase-anchored weeks with 1 structural max_cols site(s). Synthesizer: CLEAN. Primary leaks: panel_membership in indexer; 8-column chunk splitting in lunar_week_builder.

## Audit Questions

### Q1. Does CALENDAR_INDEXER create visual-presentation objects?

**Answer:** NO presentation-only objects detected by static token scan.

### Q2. Does CALENDAR_INDEXER split/merge structures for UI reasons?

**Answer:** YES — _chunk_span_length uses max_cols (8) to split phase spans.

**Flags:** INDEXER_PRESENTATION_COUPLING

**Evidence:**
- CALENDAR\CALENDAR_INDEXER\lunar_week_builder.py:232 `_chunk_span_length`
- CALENDAR\CALENDAR_INDEXER\lunar_week_builder.py:233 `max_cols`

### Q3. Does CALENDAR_SYNTHESIZER alter indexed truth?

**Answer:** NO — CalendarProjector maps DynamicCycleRegistry → CalendarStructure only.

**Evidence:**
- {'projects_from': 'DynamicCycleRegistry', 'output_type': 'CalendarStructure', 'modifies_calendar_registry': False, 'output_has_calendar_days': False, 'metadata_touches_indexed_fields': False, 'interval_count': 2423, 'lunar_month_count': 457, 'verdict': 'CLEAN'}

### Q4. Can a Lunar Week exist independently of a Month Panel?

**Answer:** YES — lunar week identity is lunar_week_index + SI-day membership only; no month panel is required for existence.

**Evidence:**
- panel_fields_assigned=0/1831
- continuation_chunks=0

### Q5. Can a Zodiac Month exist independently of Lunar Weeks?

**Answer:** YES — zodiac months are SI-day partitions from dynamic zodiac windows.

**Evidence:**
- months_audited=444

### Q6. Where are rows and columns first created?

**Answer:** See provenance trace — lunar_week_day_index originates in CALENDAR_INDEXER instances.

**Evidence:**
- column_index: first in CALENDAR_SPECIFIER at CALENDAR\CALENDAR_SPECIFIER\ALIGNMENT_SPECIFIER\alignment_rules.py:174
- row_index: first in UI_DIAGNOSTICS at AstroApp\calendar_ui_v1_diagnostics\compare_pipeline.py:15
- display_week_index: first in UI at AstroApp\calendar_ui_v1\month_view.py:118
- lunar_week_day_index: first in CALENDAR_SPECIFIER at CALENDAR\CALENDAR_SPECIFIER\ALIGNMENT_SPECIFIER\alignment_rules.py:206
- lunar_week_index: first in CALENDAR_SPECIFIER at CALENDAR\CALENDAR_SPECIFIER\ALIGNMENT_SPECIFIER\enforcement.py:37
- panel_membership: first in CALENDAR_INDEXER at CALENDAR\CALENDAR_INDEXER\instances.py:38
- display_week_index: first in UI at AstroApp\calendar_ui_v1\week_row_view.py:17
- panel_membership: first in CALENDAR_INDEXER at CALENDAR\CALENDAR_INDEXER\validation.py:25

### Q7. Where does the 8-column concept first appear and who owns it?

**Answer:** Specifier/ALIGN define ontology+alignment; indexer applies max_cols for structural chunking; UI mirrors 8-column render lattice.

**Flags:** INDEXER_PRESENTATION_COUPLING

**Evidence:**
- CALENDAR\CALENDAR_INDEXER\lunar_week_builder.py:233 [indexer_structural] Indexer reads column cap for week construction

## Dependency Graph

- `EVENT_GRAPH`
- `DYNAMIC_CYCLE_INDEXER`
- `CALENDAR_SPECIFIER`
- `CALENDAR_INDEXER`
- `CALENDAR_SYNTHESIZER`
- `UI`

### Detected cross-layer leaks
- **INDEXER_PRESENTATION_COUPLING** `CALENDAR_INDEXER` → `UI`: lunar_week_builder._chunk_span_length uses spec.lunar_week_max_columns
- **INDEXER_UI_LEAKAGE** `CALENDAR_INDEXER` → `CALENDAR_SYNTHESIZER`: Documented owner of panel_membership is SYNTHESIZER; runtime assigns in INDEXER

## Static hits (sample)

- [INDEXER_PRESENTATION_COUPLING] `CALENDAR\CALENDAR_INDEXER\lunar_week_builder.py:232` `_chunk_span_length` — Splits phase spans to fit column lattice
- [INDEXER_PRESENTATION_COUPLING] `CALENDAR\CALENDAR_INDEXER\lunar_week_builder.py:233` `max_cols` — Grid width cap driving week split/merge
- [SPECIFIER_INSTANCE_LEAKAGE] `CALENDAR\CALENDAR_SPECIFIER\structure_rules.py:24` `lunar_week_index` — Indexed membership in specifier module

## Provenance trace (first creation per symbol)

- **column_index** — first in `CALENDAR_SPECIFIER` at `CALENDAR\CALENDAR_SPECIFIER\ALIGNMENT_SPECIFIER\alignment_rules.py:174`: def day_position_matches_column(day_position: int, column_index: int) -> bool:
- **row_index** — first in `UI_DIAGNOSTICS` at `AstroApp\calendar_ui_v1_diagnostics\compare_pipeline.py:15`: row_index: int | None = None
- **display_week_index** — first in `UI` at `AstroApp\calendar_ui_v1\month_view.py:118`: display_week_index=display_index,
- **lunar_week_day_index** — first in `CALENDAR_SPECIFIER` at `CALENDAR\CALENDAR_SPECIFIER\ALIGNMENT_SPECIFIER\alignment_rules.py:206`: lunar_week_day_index: int,
- **lunar_week_index** — first in `CALENDAR_SPECIFIER` at `CALENDAR\CALENDAR_SPECIFIER\ALIGNMENT_SPECIFIER\enforcement.py:37`: if day.lunar_week_index < 0:
- **panel_membership** — first in `CALENDAR_INDEXER` at `CALENDAR\CALENDAR_INDEXER\instances.py:38`: panel_membership: tuple[tuple[int, str], ...] = ()
- **display_week_index** — first in `UI` at `AstroApp\calendar_ui_v1\week_row_view.py:17`: display_week_index: int,
- **panel_membership** — first in `CALENDAR_INDEXER` at `CALENDAR\CALENDAR_INDEXER\validation.py:25`: {"panel_membership", "is_overflow_prev", "is_overflow_next"}

## Eight-column reference trace (indexer structural)

- `CALENDAR\CALENDAR_INDEXER\lunar_week_builder.py:233` — Indexer reads column cap for week construction

- Total max_cols/8 references traced: **79** (indexer_structural: **1**)

## Runtime checks

- Synthesizer truth: **CLEAN**
- Lunar week panel field assignment in indexer: **0** / 1831 weeks
- Continuation chunks (2-day lattice splits): **0**
- Zodiac month construction depends on weeks: **False**

---

*Generated by `phase11_8_ontology_separation_audit.py` — diagnostic only.*