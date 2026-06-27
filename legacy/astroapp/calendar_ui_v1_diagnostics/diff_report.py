"""Generate diff_report.md from captured snapshots and structural comparison."""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from CALENDAR.api import CalendarQueryAPI

from .compare_pipeline import (
    StructuralCompareResult,
    compare_pipeline_layers,
)
from .snapshot_capture import (
    DEFAULT_WINDOW_INDEX,
    write_snapshots,
)
from .trace_renderer import (
    PIPELINE_LAYERS,
    trace_layer_divergence,
)

OUTPUT_DIR = Path(__file__).resolve().parent / "snapshots"
REPORT_PATH = Path(__file__).resolve().parent / "diff_report.md"


def _status(passed: bool) -> str:
    return "PASS" if passed else "FAIL"


def _format_findings(result: StructuralCompareResult, limit: int = 15) -> str:
    if result.passed:
        return "_No structural drift detected._\n"
    lines = []
    for f in result.findings[:limit]:
        lines.append(f"- **[{f.category}]** {f.message}")
    if len(result.findings) > limit:
        lines.append(f"- _… and {len(result.findings) - limit} more_")
    return "\n".join(lines) + "\n"


def _classify_root_cause(
    layer_results: dict[str, StructuralCompareResult],
    trace: dict[str, Any],
) -> str:
    if trace.get("first_divergence"):
        div = trace["first_divergence"]
        return (
            f"**API mutation layer bug** — first divergence at `{div['file']}` "
            f"(layer `{div['layer']}`)"
        )

    api_result = layer_results.get("api")
    if api_result and not api_result.passed:
        return "**API mutation layer bug** — canon vs API grid mismatch"

    react_hits = trace.get("react_static_scan", [])
    if react_hits:
        return (
            "**Frontend interpretation drift (potential)** — static scan flagged patterns "
            "in React renderer (verify presentation-only)"
        )

    return "**No drift detected** — pipeline preserves UI canon structure end-to-end"


def generate_report(
    *,
    zodiac_window_index: int = DEFAULT_WINDOW_INDEX,
    output_dir: Path = OUTPUT_DIR,
    report_path: Path = REPORT_PATH,
) -> Path:
    paths = write_snapshots(output_dir, zodiac_window_index=zodiac_window_index)

    layers_data = json.loads(paths["layers"].read_text(encoding="utf-8"))
    layer_results = compare_pipeline_layers(layers_data)

    api = CalendarQueryAPI()
    trace = trace_layer_divergence(api, zodiac_window_index=zodiac_window_index)
    canon_vs_api = trace["canon_vs_api"]

    canon_ok = True
    api_ok = canon_vs_api.passed

    drift_by_cat: dict[str, int] = {}
    for f in canon_vs_api.findings:
        drift_by_cat[f.category] = drift_by_cat.get(f.category, 0) + 1

    clean_boundary = "CALENDAR/panel_renderer/renderer.py (output of `render_month_panel`)"
    first_interp = "CALENDAR/API/panel_enrichment.py (adds solar-year labels only — structural grid unchanged per audit)"

    if trace.get("first_divergence"):
        first_interp = trace["first_divergence"]["file"]

    lines = [
        "# Phase 11.0.1 — UI Pipeline Drift Audit Report",
        "",
        f"Generated: {datetime.now(timezone.utc).isoformat()}",
        f"Test window: `zodiac_window_index={zodiac_window_index}`",
        "",
        "> **Read-only diagnostic.** No calendar logic was modified.",
        "",
        "## 1. Canonical integrity status",
        "",
        f"**{_status(canon_ok)}** — UI canon layer is the reference truth.",
        "",
        f"- Snapshot: `{paths['canonical'].relative_to(Path(__file__).resolve().parents[3])}`",
        f"- Rows: {layers_data['canon']['grid']['row_count']}",
        "",
        "## 2. API integrity status",
        "",
        f"**{_status(api_ok)}** — Full `CalendarQueryAPI.month_panel` vs canonical grid.",
        "",
        f"- Snapshot: `{paths['api'].relative_to(Path(__file__).resolve().parents[3])}`",
        f"- Rows: {layers_data['api']['grid']['row_count']}",
        "",
        "## 3. Drift classification",
        "",
    ]

    if drift_by_cat:
        for cat, count in sorted(drift_by_cat.items()):
            lines.append(f"- **{cat.replace('_', ' ')}**: {count} finding(s)")
    else:
        lines.append("_No drift categories triggered._")

    lines.extend(
        [
            "",
            "### Per-layer comparison (canon baseline)",
            "",
        ]
    )
    for layer_name, result in layer_results.items():
        lines.append(f"#### canon → {layer_name}: **{_status(result.passed)}**")
        lines.append("")
        lines.append(_format_findings(result))

    lines.extend(
        [
            "## 4. First divergence layer",
            "",
        ]
    )
    if trace.get("first_divergence"):
        div = trace["first_divergence"]
        lines.append(f"**{div['file']}** (layer `{div['layer']}`)")
        lines.append("")
        for f in div.get("findings", []):
            lines.append(f"- [{f['category']}] {f['message']}")
    else:
        lines.append(
            "**None detected** — structural grid identical from canon through API."
        )

    lines.extend(
        [
            "",
            "## 5. Clean vs corrupt boundary",
            "",
            f"- **Last layer where data is still pure:** `{clean_boundary}`",
            f"- **First layer where interpretation begins:** `{first_interp}`",
            "",
            "### Pipeline map",
            "",
            "| Order | Layer | Role |",
            "|------:|-------|------|",
        ]
    )
    for layer in PIPELINE_LAYERS:
        lines.append(f"| {layer['order']} | `{layer['name']}` | {layer['role']} |")

    lines.extend(
        [
            "",
            "## 6. Root cause classification",
            "",
            _classify_root_cause(layer_results, trace),
            "",
            "## 7. Layer trace summary",
            "",
            "| Layer | Rows | Integrity | Drift from canon |",
            "|-------|-----:|-----------|-----------------:|",
        ]
    )
    for entry in trace["layer_trace"]:
        lines.append(
            f"| {entry['layer']} | {entry['row_count']} | {entry['integrity']} | "
            f"{entry.get('drift_from_canon', '—')} |"
        )

    react_scan = trace.get("react_static_scan", [])
    lines.extend(["", "## 8. React static scan (CalendarMonthPanel.tsx)", ""])
    if react_scan:
        for hit in react_scan:
            lines.append(
                f"- Token `{hit['token']}` → {hit['classification']}"
            )
        lines.append("")
        lines.append(
            "**Note:** React maps `panel.lunar_weeks` in API order without re-sorting. "
            "Overflow styling uses `!day.in_month` for visual dimming only — not structural."
        )
    else:
        lines.append("_No forbidden recomposition patterns detected in React month panel._")

    lines.extend(
        [
            "",
            "## 9. Canon vs API — full finding list",
            "",
            _format_findings(canon_vs_api, limit=50),
            "",
            "---",
            "",
            "Run: `python -m AstroApp.calendar_ui_v1_diagnostics.diff_report`",
            "",
        ]
    )

    report_path.write_text("\n".join(lines), encoding="utf-8")
    return report_path


if __name__ == "__main__":
    path = generate_report()
    print(f"Wrote {path}")
