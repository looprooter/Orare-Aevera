"""Structural diff engine — compares grid topology only, not styling."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass
class DriftFinding:
    category: str
    severity: str
    message: str
    layer_hint: str = ""
    row_index: int | None = None
    column_index: int | None = None


@dataclass
class StructuralCompareResult:
    canonical_source: str
    compare_source: str
    findings: list[DriftFinding] = field(default_factory=list)

    @property
    def passed(self) -> bool:
        return len(self.findings) == 0

    def by_category(self) -> dict[str, list[DriftFinding]]:
        grouped: dict[str, list[DriftFinding]] = {}
        for f in self.findings:
            grouped.setdefault(f.category, []).append(f)
        return grouped


def _row_lunar_indices(row: dict[str, Any]) -> set[int | None]:
    indices: set[int | None] = set()
    for cell in row.get("cells", []):
        if cell.get("is_padding"):
            continue
        indices.add(cell.get("lunar_week_index"))
    return indices


def compare_grids(
    canonical: dict[str, Any],
    other: dict[str, Any],
    *,
    canonical_source: str = "canon",
    compare_source: str = "api",
    layer_hint: str = "",
) -> StructuralCompareResult:
    result = StructuralCompareResult(
        canonical_source=canonical_source,
        compare_source=compare_source,
    )
    c_rows = canonical.get("rows", [])
    o_rows = other.get("rows", [])

    if len(c_rows) != len(o_rows):
        result.findings.append(
            DriftFinding(
                category="structural_inflation_deflation",
                severity="critical",
                message=(
                    f"row count mismatch: canonical={len(c_rows)} "
                    f"vs {compare_source}={len(o_rows)}"
                ),
                layer_hint=layer_hint,
            )
        )

    for row_idx, (c_row, o_row) in enumerate(zip(c_rows, o_rows)):
        _compare_row(result, c_row, o_row, row_idx, layer_hint=layer_hint)

    if len(o_rows) > len(c_rows):
        for row_idx in range(len(c_rows), len(o_rows)):
            result.findings.append(
                DriftFinding(
                    category="structural_inflation_deflation",
                    severity="critical",
                    message=f"extra row at index {row_idx} in {compare_source}",
                    layer_hint=layer_hint,
                    row_index=row_idx,
                )
            )

    _check_ordering(result, c_rows, o_rows, layer_hint=layer_hint)
    _check_ordinal_continuity(result, canonical, compare_source, layer_hint=layer_hint)
    return result


def _compare_row(
    result: StructuralCompareResult,
    c_row: dict[str, Any],
    o_row: dict[str, Any],
    row_idx: int,
    *,
    layer_hint: str,
) -> None:
    c_cells = c_row.get("cells", [])
    o_cells = o_row.get("cells", [])

    if len(c_cells) != len(o_cells):
        result.findings.append(
            DriftFinding(
                category="row_expansion_contraction",
                severity="critical",
                message=(
                    f"row {row_idx}: cell count canonical={len(c_cells)} "
                    f"vs compare={len(o_cells)}"
                ),
                layer_hint=layer_hint,
                row_index=row_idx,
            )
        )

    c_lunar = c_row.get("lunar_week_index")
    o_lunar = o_row.get("lunar_week_index")
    if c_lunar != o_lunar:
        result.findings.append(
            DriftFinding(
                category="row_drift",
                severity="critical",
                message=f"row {row_idx}: lunar_week_index {c_lunar!r} vs {o_lunar!r}",
                layer_hint=layer_hint,
                row_index=row_idx,
            )
        )

    c_indices = _row_lunar_indices(c_row)
    o_indices = _row_lunar_indices(o_row)
    # SWAS rows may legitimately span multiple indexer lunar_week_index values;
    # only flag when canon and compare disagree on the cell index set.
    if c_indices != o_indices:
        result.findings.append(
            DriftFinding(
                category="row_drift",
                severity="critical",
                message=(
                    f"row {row_idx}: lunar_week_index set mismatch: "
                    f"canonical={c_indices} compare={o_indices}"
                ),
                layer_hint=layer_hint,
                row_index=row_idx,
            )
        )

    for col_idx, (c_cell, o_cell) in enumerate(zip(c_cells, o_cells), start=1):
        visual_col = col_idx
        c_col = c_cell.get("lunar_week_day_index")
        o_col = o_cell.get("lunar_week_day_index")

        if c_col != visual_col or o_col != visual_col:
            result.findings.append(
                DriftFinding(
                    category="column_drift",
                    severity="critical",
                    message=(
                        f"row {row_idx} visual col {visual_col}: "
                        f"canonical lunar_week_day_index={c_col} "
                        f"compare={o_col}"
                    ),
                    layer_hint=layer_hint,
                    row_index=row_idx,
                    column_index=visual_col,
                )
            )

        for key in (
            "day_ordinal",
            "lunar_week_index",
            "is_padding",
            "is_overflow",
            "is_overflow_prev",
            "is_overflow_next",
            "lunar_phase_label",
            "in_month",
        ):
            if c_cell.get(key) != o_cell.get(key):
                result.findings.append(
                    DriftFinding(
                        category="cell_field_drift",
                        severity="critical",
                        message=(
                            f"row {row_idx} col {visual_col}: {key} "
                            f"canonical={c_cell.get(key)!r} compare={o_cell.get(key)!r}"
                        ),
                        layer_hint=layer_hint,
                        row_index=row_idx,
                        column_index=visual_col,
                    )
                )


def _check_ordering(
    result: StructuralCompareResult,
    c_rows: list[dict[str, Any]],
    o_rows: list[dict[str, Any]],
    *,
    layer_hint: str,
) -> None:
    c_order = [r.get("lunar_week_index") for r in c_rows]
    o_order = [r.get("lunar_week_index") for r in o_rows]
    if c_order != o_order:
        result.findings.append(
            DriftFinding(
                category="ordering_drift",
                severity="critical",
                message=(
                    f"lunar_week_index row order mismatch: "
                    f"canonical={c_order} compare={o_order}"
                ),
                layer_hint=layer_hint,
            )
        )


def _check_ordinal_continuity(
    result: StructuralCompareResult,
    canonical: dict[str, Any],
    compare_source: str,
    *,
    layer_hint: str,
) -> None:
    in_month_ordinals: list[int] = []
    for row in canonical.get("rows", []):
        for cell in row.get("cells", []):
            if cell.get("is_padding"):
                continue
            if cell.get("in_month") and cell.get("day_ordinal") is not None:
                in_month_ordinals.append(cell["day_ordinal"])

    if not in_month_ordinals:
        return

    sorted_ordinals = sorted(in_month_ordinals)
    expected = list(range(1, len(sorted_ordinals) + 1))
    if sorted_ordinals != expected:
        result.findings.append(
            DriftFinding(
                category="ordinal_continuity",
                severity="warning",
                message=(
                    f"in-month day_ordinal not contiguous 1..N in canonical: "
                    f"{sorted_ordinals[:8]}…"
                ),
                layer_hint="calendar_ui_v1 (canonical baseline)",
            )
        )


def compare_pipeline_layers(
    layers: dict[str, dict[str, Any]],
) -> dict[str, StructuralCompareResult]:
    canon_grid = layers["canon"]["grid"]
    results: dict[str, StructuralCompareResult] = {}
    for name in ("enriched", "month_panel", "api"):
        if name not in layers:
            continue
        results[name] = compare_grids(
            canon_grid,
            layers[name]["grid"],
            canonical_source=layers["canon"]["source"],
            compare_source=layers[name]["source"],
            layer_hint=f"canon vs {name}",
        )
    return results
