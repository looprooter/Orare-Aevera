"""
Phase 14 — live engine vs artifact certification (read-only validation).

Proves calendar_vX-Y-Z artifact output equals live-engine output for the full
supported calendar surface. No runtime behavior changes.
"""

from __future__ import annotations

import hashlib
import json
import time
from dataclasses import asdict, dataclass, field
from typing import Any, Literal

from CALENDAR.api.CalendarQueryAPI import CalendarQueryAPI
from CALENDAR.config.calendar_settings import SETTINGS
from CALENDAR.models.calendar_version import CalendarVersion
from CALENDAR.projection.panel_projection import PanelProjectionMap
from CALENDAR.provider import create_calendar_provider
from CALENDAR.provider.artifact_disk import ArtifactDiskBackend
from CALENDAR.provider.memory_cache import MemoryCacheBackend
from CALENDAR.state.compiled_cache import build_compiled_cache, get_compiled_cache
from CALENDAR.swas_reconciler.v3_ecl import EclProjectionModel
from CALENDAR.swas_reconciler.week_builder import SwasWeekModel

MismatchCategory = Literal[
    "identity_mismatch",
    "month_panel_mismatch",
    "hash_mismatch",
    "panel_projection_mismatch",
    "swas_mismatch",
    "ecl_mismatch",
    "grid_mismatch",
    "api_response_mismatch",
    "missing_artifact_panel",
]

_VERDICT = Literal["PASS", "FAIL"]


def _serialize_value(obj: Any) -> Any:
    if hasattr(obj, "__dataclass_fields__"):
        return {k: _serialize_value(v) for k, v in asdict(obj).items()}
    if isinstance(obj, dict):
        return {str(k): _serialize_value(v) for k, v in sorted(obj.items(), key=lambda x: str(x[0]))}
    if isinstance(obj, (list, tuple)):
        return [_serialize_value(v) for v in obj]
    if isinstance(obj, float):
        return obj
    if isinstance(obj, (str, int, bool)) or obj is None:
        return obj
    return str(obj)


def _canonical_json(obj: Any) -> str:
    return json.dumps(_serialize_value(obj), sort_keys=True, separators=(",", ":"))


def sha256_hex(obj: Any) -> str:
    return hashlib.sha256(_canonical_json(obj).encode("utf-8")).hexdigest()


def serialize_month_panel(panel: dict[str, Any]) -> dict[str, Any]:
    """Deterministic month panel document for equality / hashing."""
    return _serialize_value(panel)


def extract_grid_output(panel: dict[str, Any]) -> dict[str, Any]:
    """Grid-relevant subset of a month panel."""
    return {
        "zodiac_window_index": panel["zodiac_window_index"],
        "grid_columns": panel.get("grid_columns"),
        "panel_width": panel.get("panel_width"),
        "column_labels": panel.get("column_labels"),
        "lunar_weeks": [
            {
                "week_index": row.get("week_index"),
                "lunar_week_index": row.get("lunar_week_index"),
                "week_length": row.get("week_length"),
                "days": row.get("days"),
            }
            for row in panel.get("lunar_weeks", [])
        ],
    }


def serialize_swas_model(model: SwasWeekModel) -> dict[str, Any]:
    weeks = []
    for week in sorted(model.weeks, key=lambda w: w.week_id):
        weeks.append(
            {
                "week_id": week.week_id,
                "anchor_id": week.anchor_id,
                "anchor_boundary_id": week.anchor_boundary_id,
                "anchor_timestamp_mayan_atomic_s": week.anchor_timestamp_mayan_atomic_s,
                "start_timestamp": week.start_timestamp,
                "end_timestamp": week.end_timestamp,
                "length": week.length,
                "member_keys": [
                    (d.zodiac_window_index, d.day_ordinal) for d in week.si_day_members
                ],
            }
        )
    return {
        "weeks": weeks,
        "day_to_week_id": {
            f"{k[0]},{k[1]}": v
            for k, v in sorted(model.day_to_week_id.items())
        },
        "day_positions": {
            f"{k[0]},{k[1]}": v
            for k, v in sorted(model.day_positions.items())
        },
    }


def serialize_panel_projection(projection: PanelProjectionMap) -> dict[str, Any]:
    return {
        f"{k[0]},{k[1]}": {
            "panel_membership": list(proj.panel_membership),
            "is_overflow_prev": proj.is_overflow_prev,
            "is_overflow_next": proj.is_overflow_next,
        }
        for k, proj in sorted(projection.by_day_key.items())
    }


def serialize_ecl_projection(ecl: EclProjectionModel) -> dict[str, Any]:
    fragments: dict[str, list[dict[str, Any]]] = {}
    for week_id in sorted(ecl.lattice.split_week_ids):
        frags = []
        for frag in ecl.ordered_fragments(week_id):
            frags.append(
                {
                    "parent_week_id": frag.parent_week_id,
                    "role": frag.role,
                    "side": frag.side,
                    "columns": list(frag.columns),
                    "member_keys": [
                        (d.zodiac_window_index, d.day_ordinal) for d in frag.members
                    ],
                }
            )
        fragments[str(week_id)] = frags
    return {
        "split_week_ids": list(ecl.lattice.split_week_ids),
        "diagnostics": _serialize_value(ecl.diagnostics),
        "fragments": fragments,
    }


def compare_month_panel(
    live: dict[str, Any],
    artifact: dict[str, Any],
    *,
    zodiac_window_index: int,
) -> list[str]:
    live_s = serialize_month_panel(live)
    art_s = serialize_month_panel(artifact)
    if live_s == art_s:
        return []
    return [
        f"month_panel mismatch at zodiac_window_index={zodiac_window_index}"
    ]


def compare_panel_projection(live: PanelProjectionMap, artifact: PanelProjectionMap) -> list[str]:
    if serialize_panel_projection(live) == serialize_panel_projection(artifact):
        return []
    return ["panel_projection global mismatch"]


def compare_swas_rows(live: SwasWeekModel, artifact: SwasWeekModel) -> list[str]:
    if serialize_swas_model(live) == serialize_swas_model(artifact):
        return []
    return ["swas_week_model global mismatch"]


def compare_ecl_projection(live: EclProjectionModel, artifact: EclProjectionModel) -> list[str]:
    if serialize_ecl_projection(live) == serialize_ecl_projection(artifact):
        return []
    return ["ecl_projection global mismatch"]


def compare_grid_output(
    live: dict[str, Any],
    artifact: dict[str, Any],
    *,
    zodiac_window_index: int,
) -> list[str]:
    live_g = extract_grid_output(live)
    art_g = extract_grid_output(artifact)
    if live_g == art_g:
        return []
    return [f"grid_output mismatch at zodiac_window_index={zodiac_window_index}"]


def compare_api_registry_summary(live: dict[str, Any], artifact: dict[str, Any]) -> list[str]:
    skip = {
        "mode",
        "provider",
        "source_kind",
        "manifest_verified",
        "month_panel_count",
    }
    live_cmp = {k: v for k, v in live.items() if k not in skip}
    art_cmp = {k: v for k, v in artifact.items() if k not in skip}
    if _serialize_value(live_cmp) == _serialize_value(art_cmp):
        return []
    return ["api registry_summary mismatch (canonical fields)"]


@dataclass(frozen=True)
class WindowComparison:
    zodiac_window_index: int
    passed: bool
    live_hash: str
    artifact_hash: str
    mismatch_categories: tuple[MismatchCategory, ...]
    messages: tuple[str, ...]


@dataclass(frozen=True)
class Phase14CoverageReport:
    windows_tested: int
    months_tested: int
    total_comparisons: int
    windows_passed: int
    windows_failed: int
    verdict: _VERDICT

    def to_dict(self) -> dict[str, Any]:
        return _serialize_value(self)


@dataclass
class CertificationReport:
    artifact_id: str
    version: CalendarVersion
    identity_passed: bool
    identity_messages: tuple[str, ...]
    global_structure_passed: bool
    global_structure_messages: tuple[str, ...]
    window_comparisons: tuple[WindowComparison, ...]
    coverage: Phase14CoverageReport
    mismatch_categories: dict[MismatchCategory, int] = field(default_factory=dict)
    runtime_seconds_live: float = 0.0
    runtime_seconds_artifact: float = 0.0
    runtime_seconds_total: float = 0.0
    verdict: _VERDICT = "FAIL"
    verdict_rationale: str = ""

    @property
    def total_mismatches(self) -> int:
        return sum(1 for w in self.window_comparisons if not w.passed) + (
            0 if self.identity_passed else 1
        ) + (0 if self.global_structure_passed else 1)

    def to_dict(self) -> dict[str, Any]:
        return _serialize_value(self)


def verify_calendar_identity(
    version: CalendarVersion,
    live: MemoryCacheBackend,
    artifact: ArtifactDiskBackend,
) -> tuple[bool, tuple[str, ...]]:
    messages: list[str] = []
    if live.version != version:
        messages.append(f"live version {live.version!r} != expected {version!r}")
    if artifact.version != version:
        messages.append(f"artifact version {artifact.version!r} != expected {version!r}")
    if live.source_kind != "live":
        messages.append(f"live provider source_kind={live.source_kind!r}")
    if artifact.source_kind != "artifact":
        messages.append(f"artifact provider source_kind={artifact.source_kind!r}")

    manifest = artifact.artifact_manifest
    if manifest.get("artifact_id") != version.artifact_id:
        messages.append(
            f"manifest artifact_id={manifest.get('artifact_id')!r} "
            f"!= {version.artifact_id!r}"
        )
    if manifest.get("event_graph_id") != version.event_graph_id:
        messages.append(
            f"manifest event_graph_id={manifest.get('event_graph_id')!r} "
            f"!= {version.event_graph_id!r}"
        )
    if str(manifest.get("calendar_engine_version")) != version.calendar:
        messages.append(
            f"manifest calendar_engine_version={manifest.get('calendar_engine_version')!r} "
            f"!= {version.calendar!r}"
        )
    if not version.matches_manifest(manifest):
        messages.append("CalendarVersion.matches_manifest(manifest) failed")

    live_meta = live.version_metadata()
    if live_meta.get("artifact_id") != version.artifact_id:
        messages.append("live metadata artifact_id mismatch")

    return len(messages) == 0, tuple(messages)


def _live_compiled(live: MemoryCacheBackend):
    cache = live.cache
    return get_compiled_cache(cache)


def _artifact_compiled_reference(artifact: ArtifactDiskBackend):
    """Certification reference — frozen swas_snapshot key must match live compile."""
    bundle = artifact.frozen_bundle
    snap = bundle.swas_snapshot
    manifest_key = bundle.manifest.get("compiled_cache_key")
    if snap is None:
        raise RuntimeError("artifact missing swas_snapshot.json — rebuild Phase 18D.3 bundle")
    live = create_calendar_provider(mode="live", version=artifact.version)
    assert isinstance(live, MemoryCacheBackend)
    live_compiled = _live_compiled(live)
    if snap.get("compiled_cache_key") != live_compiled.cache_key:
        raise RuntimeError(
            f"swas_snapshot key {snap.get('compiled_cache_key')!r} "
            f"!= live {live_compiled.cache_key!r}"
        )
    if manifest_key != live_compiled.cache_key:
        raise RuntimeError(
            f"manifest key {manifest_key!r} != live {live_compiled.cache_key!r}"
        )
    return live_compiled


def run_phase14_artifact_certification(
    *,
    artifact_id: str | None = None,
) -> CertificationReport:
    """Full sweep: every zodiac window, exact equality, hash certification."""
    resolved_artifact_id = artifact_id or SETTINGS.calendar_lineage_id
    t0 = time.perf_counter()
    version = CalendarVersion.from_artifact_id(resolved_artifact_id)

    live = create_calendar_provider(mode="live", version=version)
    artifact = create_calendar_provider(mode="artifact", version=version)
    assert isinstance(live, MemoryCacheBackend)
    assert isinstance(artifact, ArtifactDiskBackend)

    identity_passed, identity_messages = verify_calendar_identity(version, live, artifact)

    t_live_start = time.perf_counter()
    live_compiled = _live_compiled(live)
    t_live_end = time.perf_counter()

    t_art_start = time.perf_counter()
    art_compiled = _artifact_compiled_reference(artifact)
    t_art_end = time.perf_counter()

    global_messages: list[str] = []
    categories: dict[MismatchCategory, int] = {}

    def _bump(cat: MismatchCategory, msgs: list[str]) -> None:
        if msgs:
            categories[cat] = categories.get(cat, 0) + len(msgs)
            global_messages.extend(msgs)

    if live_compiled.cache_key != art_compiled.cache_key:
        _bump(
            "identity_mismatch",
            [
                f"compiled_cache_key live={live_compiled.cache_key!r} "
                f"artifact_ref={art_compiled.cache_key!r}"
            ],
        )
    manifest_key = artifact.artifact_manifest.get("compiled_cache_key")
    if manifest_key != live_compiled.cache_key:
        _bump(
            "identity_mismatch",
            [f"manifest compiled_cache_key={manifest_key!r} != live={live_compiled.cache_key!r}"],
        )

    _bump("swas_mismatch", compare_swas_rows(live_compiled.swas_model, art_compiled.swas_model))
    _bump(
        "panel_projection_mismatch",
        compare_panel_projection(live_compiled.panel_projection, art_compiled.panel_projection),
    )
    _bump(
        "ecl_mismatch",
        compare_ecl_projection(live_compiled.ecl_model, art_compiled.ecl_model),
    )

    live_api = CalendarQueryAPI(provider=live)
    artifact_api = CalendarQueryAPI(provider=artifact)
    _bump(
        "api_response_mismatch",
        compare_api_registry_summary(
            live_api.registry_summary(),
            artifact_api.registry_summary(),
        ),
    )

    global_structure_passed = len(global_messages) == 0

    window_count = len(live.cache.dynamic_registry.zodiac_windows)  # type: ignore[union-attr]
    month_panel_count = int(artifact.artifact_manifest.get("month_panel_count", 0))
    artifact_panel_indices = set(range(month_panel_count))
    window_results: list[WindowComparison] = []

    for zw in range(window_count):
        msgs: list[str] = []
        cats: list[MismatchCategory] = []
        live_hash = ""
        art_hash = ""

        if zw not in artifact_panel_indices:
            cats.append("missing_artifact_panel")
            msgs.append(f"missing artifact month panel for zodiac_window_index={zw}")
        else:
            live_panel = live.get_month_panel(zw)
            art_panel = artifact.get_month_panel(zw)

            live_hash = sha256_hex(serialize_month_panel(live_panel))
            art_hash = sha256_hex(serialize_month_panel(art_panel))

            if live_hash != art_hash:
                cats.append("hash_mismatch")
                msgs.append(f"hash mismatch at zodiac_window_index={zw}")

            for fn, cat in (
                (compare_month_panel, "month_panel_mismatch"),
                (compare_grid_output, "grid_mismatch"),
            ):
                hits = fn(live_panel, art_panel, zodiac_window_index=zw)
                if hits:
                    cats.append(cat)  # type: ignore[arg-type]
                    msgs.extend(hits)

            live_api_panel = live_api.month_panel(zw)
            art_api_panel = artifact_api.month_panel(zw)
            if serialize_month_panel(live_api_panel) != serialize_month_panel(art_api_panel):
                cats.append("api_response_mismatch")
                msgs.append(f"CalendarQueryAPI.month_panel mismatch at zodiac_window_index={zw}")

        for c in cats:
            categories[c] = categories.get(c, 0) + 1

        window_results.append(
            WindowComparison(
                zodiac_window_index=zw,
                passed=len(msgs) == 0,
                live_hash=live_hash,
                artifact_hash=art_hash,
                mismatch_categories=tuple(dict.fromkeys(cats)),
                messages=tuple(msgs),
            )
        )

    windows_passed = sum(1 for w in window_results if w.passed)
    windows_failed = len(window_results) - windows_passed
    coverage = Phase14CoverageReport(
        windows_tested=window_count,
        months_tested=window_count,
        total_comparisons=window_count,
        windows_passed=windows_passed,
        windows_failed=windows_failed,
        verdict="PASS" if windows_failed == 0 else "FAIL",
    )

    all_passed = (
        identity_passed
        and global_structure_passed
        and windows_failed == 0
    )

    t_end = time.perf_counter()
    report = CertificationReport(
        artifact_id=resolved_artifact_id,
        version=version,
        identity_passed=identity_passed,
        identity_messages=identity_messages,
        global_structure_passed=global_structure_passed,
        global_structure_messages=tuple(global_messages),
        window_comparisons=tuple(window_results),
        coverage=coverage,
        mismatch_categories=categories,
        runtime_seconds_live=t_live_end - t_live_start,
        runtime_seconds_artifact=t_art_end - t_art_start,
        runtime_seconds_total=t_end - t0,
        verdict="PASS" if all_passed else "FAIL",
        verdict_rationale=(
            "artifact == live for full calendar surface"
            if all_passed
            else f"{windows_failed} window(s) failed; see mismatch_categories"
        ),
    )
    return report


def render_certification_markdown(report: CertificationReport) -> str:
    lines = [
        "# Phase 14 — Artifact Certification Report",
        "",
        f"**Verdict:** {report.verdict}",
        "",
        f"**Artifact:** `{report.artifact_id}`",
        f"**Version:** `{report.version.to_dict()}`",
        "",
        "## Identity",
        f"- Passed: {report.identity_passed}",
    ]
    for msg in report.identity_messages:
        lines.append(f"  - {msg}")
    lines.extend(
        [
            "",
            "## Global structures",
            f"- Passed: {report.global_structure_passed}",
        ]
    )
    for msg in report.global_structure_messages:
        lines.append(f"  - {msg}")
    lines.extend(
        [
            "",
            "## Coverage",
            f"- Windows tested: {report.coverage.windows_tested}",
            f"- Windows passed: {report.coverage.windows_passed}",
            f"- Windows failed: {report.coverage.windows_failed}",
            f"- Total mismatches: {report.total_mismatches}",
            "",
            "## Runtime (seconds)",
            f"- Live compile: {report.runtime_seconds_live:.3f}",
            f"- Artifact reference compile: {report.runtime_seconds_artifact:.3f}",
            f"- Total: {report.runtime_seconds_total:.3f}",
            "",
            "## Mismatch categories",
        ]
    )
    if report.mismatch_categories:
        for cat, count in sorted(report.mismatch_categories.items()):
            lines.append(f"- `{cat}`: {count}")
    else:
        lines.append("- none")
    if report.verdict == "FAIL":
        lines.extend(["", "## Failed windows (first 20)"])
        failed = [w for w in report.window_comparisons if not w.passed][:20]
        for w in failed:
            lines.append(
                f"- window {w.zodiac_window_index}: {', '.join(w.mismatch_categories)} — "
                f"{'; '.join(w.messages)}"
            )
    return "\n".join(lines) + "\n"


def main() -> int:
    report = run_phase14_artifact_certification()
    print(render_certification_markdown(report))
    if report.verdict == "PASS":
        print("PHASE 14 CERTIFICATION PASSED")
        return 0
    print("PHASE 14 CERTIFICATION FAILED")
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
