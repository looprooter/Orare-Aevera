"""Phase 14 — live vs artifact certification regression gate."""

from __future__ import annotations

from CALENDAR.models.versioning import DEFAULT_ARTIFACT_ID
from CALENDAR.validation.phase14_artifact_certification import (
    CertificationReport,
    compare_ecl_projection,
    compare_grid_output,
    compare_month_panel,
    compare_panel_projection,
    compare_swas_rows,
    run_phase14_artifact_certification,
    serialize_month_panel,
    sha256_hex,
    verify_calendar_identity,
)
from CALENDAR.provider import create_calendar_provider
from CALENDAR.provider.artifact_disk import ArtifactDiskBackend
from CALENDAR.provider.memory_cache import MemoryCacheBackend
from CALENDAR.models.calendar_version import CalendarVersion
from CALENDAR.state.compiled_cache import build_compiled_cache, get_compiled_cache


def test_comparison_functions_exact_equality():
    version = CalendarVersion.from_artifact_id(DEFAULT_ARTIFACT_ID)
    live = create_calendar_provider(mode="live", version=version)
    artifact = create_calendar_provider(mode="artifact", version=version)
    live_panel = live.get_month_panel(0)
    art_panel = artifact.get_month_panel(0)
    assert compare_month_panel(live_panel, art_panel, zodiac_window_index=0) == []
    assert compare_grid_output(live_panel, art_panel, zodiac_window_index=0) == []

    live_compiled = get_compiled_cache(live.cache)  # type: ignore[union-attr]
    art_compiled = build_compiled_cache(
        live.cache.calendar_registry,  # type: ignore[union-attr]
        live.cache.event_graphs,  # type: ignore[union-attr]
    )
    assert compare_swas_rows(live_compiled.swas_model, art_compiled.swas_model) == []
    assert compare_panel_projection(
        live_compiled.panel_projection, art_compiled.panel_projection
    ) == []
    assert compare_ecl_projection(live_compiled.ecl_model, art_compiled.ecl_model) == []
    snap = artifact.frozen_bundle.swas_snapshot
    assert snap is not None
    assert snap["compiled_cache_key"] == live_compiled.cache_key


def test_version_identity_matches_manifest():
    version = CalendarVersion.from_artifact_id(DEFAULT_ARTIFACT_ID)
    live = create_calendar_provider(mode="live", version=version)
    artifact = create_calendar_provider(mode="artifact", version=version)
    assert isinstance(live, MemoryCacheBackend)
    assert isinstance(artifact, ArtifactDiskBackend)
    ok, messages = verify_calendar_identity(version, live, artifact)
    assert ok, messages
    assert version.event_graph_id == "event_graph_v1-1"
    manifest = artifact.frozen_bundle.manifest
    assert version.calendar == str(manifest["calendar_engine_version"])


def test_month_panel_hashes_match_sample():
    version = CalendarVersion.from_artifact_id(DEFAULT_ARTIFACT_ID)
    live = create_calendar_provider(mode="live", version=version)
    artifact = create_calendar_provider(mode="artifact", version=version)
    for zw in (0, 1, 42, 200, 443):
        live_h = sha256_hex(serialize_month_panel(live.get_month_panel(zw)))
        art_h = sha256_hex(serialize_month_panel(artifact.get_month_panel(zw)))
        assert live_h == art_h, f"hash mismatch at window {zw}"


def test_full_phase14_certification_passes():
    report: CertificationReport = run_phase14_artifact_certification()
    assert report.verdict == "PASS", (
        f"certification failed: {report.mismatch_categories} "
        f"{report.global_structure_messages} "
        f"failed windows={[w for w in report.window_comparisons if not w.passed][:5]}"
    )
    assert report.identity_passed
    assert report.global_structure_passed
    assert report.coverage.windows_failed == 0
    assert report.coverage.windows_tested == report.coverage.months_tested
    assert all(w.live_hash == w.artifact_hash for w in report.window_comparisons if w.passed)
