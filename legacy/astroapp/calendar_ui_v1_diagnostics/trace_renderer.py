"""Trace calendar structure through each pipeline layer."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from .compare_pipeline import (
    StructuralCompareResult,
    compare_grids,
)
from .snapshot_capture import capture_pipeline_layers

REPO_ROOT = Path(__file__).resolve().parents[3]

PIPELINE_LAYERS = (
    {
        "order": 1,
        "name": "CALENDAR_INDEXER",
        "path": "CALENDAR/CALENDAR_INDEXER/indexer.py",
        "role": "Structure builder (upstream truth source)",
    },
    {
        "order": 2,
        "name": "calendar_ui_v1.renderer",
        "path": "CALENDAR/panel_renderer/renderer.py",
        "role": "UI canon — deterministic projection (CORRECT BY DEFINITION)",
    },
    {
        "order": 3,
        "name": "panel_enrichment",
        "path": "CALENDAR/API/panel_enrichment.py",
        "role": "API header/cell metadata enrichment",
    },
    {
        "order": 4,
        "name": "month_panel",
        "path": "CALENDAR/API/month_panel.py",
        "role": "Single gate: canon renderer → enrichment",
    },
    {
        "order": 5,
        "name": "FastAPI /calendar/month",
        "path": "api/server.py",
        "role": "HTTP transport — passes through CalendarQueryAPI.month_panel",
    },
    {
        "order": 6,
        "name": "React CalendarMonthPanel",
        "path": "AstroApp/src/components/CalendarMonthPanel.tsx",
        "role": "Presentation — maps panel.lunar_weeks in order",
    },
)

FORBIDDEN_PATTERNS = (
    ("86400", "time arithmetic"),
    (".sort(", "implicit sorting mutation"),
    ("sorted(", "implicit sorting mutation"),
    ("groupby", "recomposition"),
    ("phase_label_at", "phase recomputation"),
    ("illumination_label", "illumination recomputation"),
    ("calendar_solar_year_index_at", "lookup enrichment (allowed in API only)"),
)


def scan_file_for_recomposition(path: Path) -> list[dict[str, str]]:
    if not path.exists() or path.suffix not in {".py", ".tsx", ".ts"}:
        return []
    text = path.read_text(encoding="utf-8")
    hits: list[dict[str, str]] = []
    for token, label in FORBIDDEN_PATTERNS:
        if token in text:
            if path.name == "panel_enrichment.py" and token == "calendar_solar_year_index_at":
                continue
            hits.append({"token": token, "classification": label, "file": str(path)})
    return hits


def trace_layer_divergence(
    api,
    *,
    zodiac_window_index: int = 42,
) -> dict[str, Any]:
    layers = capture_pipeline_layers(api, zodiac_window_index=zodiac_window_index)
    canon_grid = layers["canon"]["grid"]
    trace: list[dict[str, Any]] = [
        {
            "layer": "canon",
            "source": layers["canon"]["source"],
            "row_count": canon_grid["row_count"],
            "integrity": "PASS (baseline)",
            "drift_from_canon": 0,
        }
    ]

    first_divergence: dict[str, Any] | None = None
    prev_grid = canon_grid
    prev_name = "canon"

    for name in ("enriched", "month_panel", "api"):
        grid = layers[name]["grid"]
        cmp = compare_grids(
            prev_grid,
            grid,
            canonical_source=layers[prev_name]["source"],
            compare_source=layers[name]["source"],
            layer_hint=f"{prev_name} → {name}",
        )
        entry = {
            "layer": name,
            "source": layers[name]["source"],
            "row_count": grid["row_count"],
            "integrity": "PASS" if cmp.passed else "FAIL",
            "drift_from_canon": len(
                compare_grids(
                    canon_grid,
                    grid,
                    canonical_source="canon",
                    compare_source=name,
                ).findings
            ),
            "drift_from_previous": len(cmp.findings),
            "findings": [
                {"category": f.category, "message": f.message}
                for f in cmp.findings[:10]
            ],
        }
        trace.append(entry)
        if not cmp.passed and first_divergence is None:
            first_divergence = {
                "layer": name,
                "file": _layer_file(name),
                "findings": entry["findings"],
            }
        prev_grid = grid
        prev_name = name

    react_scan = scan_file_for_recomposition(
        REPO_ROOT / "AstroApp/src/components/CalendarMonthPanel.tsx"
    )

    return {
        "zodiac_window_index": zodiac_window_index,
        "layer_trace": trace,
        "first_divergence": first_divergence,
        "react_static_scan": react_scan,
        "canon_vs_api": compare_grids(
            canon_grid,
            layers["api"]["grid"],
            canonical_source="canon",
            compare_source="api",
            layer_hint="canon vs api (full pipeline)",
        ),
    }


def _layer_file(layer_name: str) -> str:
    mapping = {
        "enriched": "CALENDAR/API/panel_enrichment.py",
        "month_panel": "CALENDAR/API/month_panel.py",
        "api": "CALENDAR/API/CalendarQueryAPI.py",
    }
    return mapping.get(layer_name, layer_name)
