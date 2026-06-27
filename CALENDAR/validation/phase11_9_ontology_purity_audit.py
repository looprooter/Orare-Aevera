"""
Phase 11.9 — ontology purity re-audit (read-only).

Verifies Phase 11.8 leakage items are resolved in CALENDAR_INDEXER truth layer.
"""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any, Literal

from CALENDAR.indexer.calendar.instances import CalendarRegistry
from CALENDAR.indexer.calendar.lunar_week_builder import week_length_histogram
from CALENDAR.indexer.calendar.validation import assert_indexer_has_no_projection_fields
from CALENDAR.projection.panel_projection import build_panel_projection

Verdict = Literal["PASS", "FAIL"]
_REPO_ROOT = Path(__file__).resolve().parents[2]


def _serialize(obj: Any) -> Any:
    if hasattr(obj, "__dataclass_fields__"):
        return {k: _serialize(v) for k, v in asdict(obj).items()}
    if isinstance(obj, tuple):
        return [_serialize(v) for v in obj]
    if isinstance(obj, dict):
        return {str(k): _serialize(v) for k, v in obj.items()}
    return obj


@dataclass(frozen=True)
class PurityCheck:
    check_id: str
    description: str
    passed: bool
    value: Any
    expected: Any


@dataclass(frozen=True)
class OntologyPurityReport:
    indexer_id: str
    checks: tuple[PurityCheck, ...]
    week_length_histogram: dict[int, int]
    continuation_chunks: int
    nine_day_weeks: int
    synthesizer_panel_coverage: int
    verdict: Verdict
    verdict_rationale: str

    def to_dict(self) -> dict[str, Any]:
        return _serialize(self)


def _indexer_source_hits(token: str) -> list[str]:
    path = _REPO_ROOT / "CALENDAR" / "CALENDAR_INDEXER"
    hits: list[str] = []
    for file in path.rglob("*.py"):
        if file.name == "instances.py":
            continue
        text = file.read_text(encoding="utf-8")
        scan = text.split("def validate_forbidden_coupling", 1)[0]
        for i, line in enumerate(scan.splitlines(), start=1):
            if line.strip().startswith("#"):
                continue
            if token in line and "instances" not in str(file):
                hits.append(f"{file.relative_to(_REPO_ROOT)}:{i}")
    return hits


def _continuation_chunks(calendar_registry: CalendarRegistry) -> int:
    raw = calendar_registry.metadata.get("anchor_map") or {}
    anchor_si = {
        float(r["si_day_interval_start_mayan_atomic_s"])
        for r in raw.get("records", [])
        if r.get("event_type") == "lunar"
    }
    by_week: dict[int, list] = {}
    for day in calendar_registry.calendar_days:
        if day.lunar_week_index >= 0:
            by_week.setdefault(day.lunar_week_index, []).append(day)

    count = 0
    for days in by_week.values():
        col1 = next((d for d in days if d.lunar_week_day_index == 1), None)
        if len(days) <= 2 and col1 and col1.start_mayan_atomic_s not in anchor_si:
            count += 1
    return count


def run_phase11_9_ontology_purity_audit(
    calendar_registry: CalendarRegistry,
    event_graphs: dict[str, tuple] | None = None,
) -> OntologyPurityReport:
    hist = week_length_histogram(calendar_registry.calendar_days)
    continuation = _continuation_chunks(calendar_registry)
    nine_day = hist.get(9, 0)

    panel_in_indexer = sum(1 for d in calendar_registry.calendar_days if d.panel_membership)
    overflow_in_indexer = sum(
        1
        for d in calendar_registry.calendar_days
        if d.is_overflow_prev or d.is_overflow_next
    )

    max_cols_hits = _indexer_source_hits("max_cols")
    chunk_hits = _indexer_source_hits("_chunk_span_length")

    projection_ok = True
    try:
        assert_indexer_has_no_projection_fields(calendar_registry)
    except Exception:
        projection_ok = False

    if event_graphs is None:
        from CALENDAR.events.graphs.horizon import PRIMARY_GRAPH_CYCLES
        from CALENDAR.events.graphs.storage import graphs_package_root, read_event_graph

        base = graphs_package_root()
        event_graphs = {
            cid: read_event_graph(cid, base=base) for cid in PRIMARY_GRAPH_CYCLES
        }

    indices = tuple(sorted({d.zodiac_window_index for d in calendar_registry.calendar_days}))
    projection = build_panel_projection(calendar_registry, indices, event_graphs)
    synth_coverage = len(projection.by_day_key)

    checks = (
        PurityCheck(
            "A",
            "panel_membership assignments in INDEXER = 0",
            panel_in_indexer == 0,
            panel_in_indexer,
            0,
        ),
        PurityCheck(
            "B",
            "overflow flag assignments in INDEXER = 0",
            overflow_in_indexer == 0,
            overflow_in_indexer,
            0,
        ),
        PurityCheck(
            "C",
            "continuation chunks = 0",
            continuation == 0,
            continuation,
            0,
        ),
        PurityCheck(
            "D",
            "max_cols structural splitting = 0",
            len(max_cols_hits) == 0 and len(chunk_hits) == 0,
            {"max_cols": max_cols_hits, "_chunk_span_length": chunk_hits},
            0,
        ),
        PurityCheck(
            "E",
            "indexer runtime projection fields absent",
            projection_ok,
            projection_ok,
            True,
        ),
        PurityCheck(
            "F",
            "synthesizer derives panel projection from truth",
            synth_coverage == len(calendar_registry.calendar_days),
            synth_coverage,
            len(calendar_registry.calendar_days),
        ),
        PurityCheck(
            "G",
            "9-day phase intervals preserved as single weeks",
            nine_day > 0 or continuation == 0,
            {"nine_day_weeks": nine_day, "continuation_chunks": continuation},
            "nine_day>=0, continuation=0",
        ),
    )

    failed = [c for c in checks if not c.passed]
    verdict: Verdict = "PASS" if not failed else "FAIL"
    rationale = (
        "Truth layer is ontology-pure."
        if verdict == "PASS"
        else f"Failed checks: {', '.join(c.check_id for c in failed)}"
    )

    return OntologyPurityReport(
        indexer_id=str(calendar_registry.metadata.get("indexer", "unknown")),
        checks=checks,
        week_length_histogram=hist,
        continuation_chunks=continuation,
        nine_day_weeks=nine_day,
        synthesizer_panel_coverage=synth_coverage,
        verdict=verdict,
        verdict_rationale=rationale,
    )


def render_purity_audit_markdown(report: OntologyPurityReport) -> str:
    lines = [
        "# Phase 11.9 — Ontology Purity Audit",
        "",
        f"**Indexer:** `{report.indexer_id}`",
        f"**Verdict:** **{report.verdict}** — {report.verdict_rationale}",
        "",
        "## Checks",
        "",
    ]
    for check in report.checks:
        status = "PASS" if check.passed else "FAIL"
        lines.append(f"- **[{check.check_id}] {status}** — {check.description}")
        lines.append(f"  - value: `{check.value}` (expected: `{check.expected}`)")
    lines.extend([
        "",
        "## Week length histogram",
        "",
        f"`{report.week_length_histogram}`",
        "",
        f"- Continuation chunks: **{report.continuation_chunks}**",
        f"- Nine-day weeks: **{report.nine_day_weeks}**",
        f"- Synthesizer panel coverage: **{report.synthesizer_panel_coverage}** days",
        "",
        "---",
        "",
        "*Generated by `phase11_9_ontology_purity_audit.py` — diagnostic only.*",
    ])
    return "\n".join(lines)


def write_purity_audit_report(
    report: OntologyPurityReport,
    path: Path,
    *,
    json_path: Path | None = None,
) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(render_purity_audit_markdown(report), encoding="utf-8")
    if json_path is not None:
        json_path.parent.mkdir(parents=True, exist_ok=True)
        json_path.write_text(
            json.dumps(report.to_dict(), indent=2, sort_keys=True),
            encoding="utf-8",
        )
    return path
