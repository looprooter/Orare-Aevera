"""Phase 15 — artifact lifecycle, version governance, release registry."""

from __future__ import annotations

import json
import shutil
from pathlib import Path

import pytest

from CALENDAR.events.graphs.lifecycle import (
    read_event_graph_registry,
    resolve_current_event_graph_id,
)
from CALENDAR.events.graphs.storage import graphs_package_root, read_event_graph
from CALENDAR.models.artifacts.registry import (
    allocate_next_artifact_id,
    promote_calendar_artifact,
    read_calendar_artifact_registry,
    register_artifact,
    resolve_current_artifact_id,
    write_calendar_artifact_registry,
)
from CALENDAR.models.calendar_version import CalendarVersion
from CALENDAR.models.versioning import DEFAULT_ARTIFACT_ID
from CALENDAR.provider import create_calendar_provider
from CALENDAR.provider.artifact_disk import ArtifactDiskBackend


def _copy_artifact(src: Path, dst_root: Path, artifact_id: str) -> Path:
    """Copy a release artifact tree and align manifest artifact_id with folder name."""
    dst = dst_root / artifact_id
    shutil.copytree(src, dst)
    manifest_path = dst / "manifest.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    manifest["artifact_id"] = artifact_id
    manifest_path.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    index_path = dst / "index.json"
    index = json.loads(index_path.read_text(encoding="utf-8"))
    index["artifact_id"] = artifact_id
    index_path.write_text(json.dumps(index, indent=2) + "\n", encoding="utf-8")
    return dst


def test_event_graph_registry_resolves_current():
    reg = read_event_graph_registry()
    assert reg["current"] == "event_graph_v1-1"
    assert resolve_current_event_graph_id() == "event_graph_v1-1"


def test_event_graph_loads_through_registry():
    graph_id = resolve_current_event_graph_id()
    events = read_event_graph("seasonal", event_graph_id=graph_id)
    assert len(events) > 0


def test_calendar_artifact_registry_resolves_current():
    reg = read_calendar_artifact_registry()
    assert reg["current"] == DEFAULT_ARTIFACT_ID
    assert DEFAULT_ARTIFACT_ID in reg["artifacts"]
    assert resolve_current_artifact_id() == DEFAULT_ARTIFACT_ID


def test_calendar_version_supports_release_suffix():
    base = DEFAULT_ARTIFACT_ID
    release_id = f"{base}(2)"
    v = CalendarVersion.from_artifact_id(release_id)
    assert v.release == 2
    assert v.artifact_id == release_id
    assert v.base_artifact_id == base
    assert v.event_graph_id == "event_graph_v1-1"


def test_allocate_next_artifact_id_never_overwrites(tmp_path: Path):
    base = DEFAULT_ARTIFACT_ID
    assert allocate_next_artifact_id(base, artifacts_base=tmp_path) == base
    (tmp_path / base).mkdir()
    assert allocate_next_artifact_id(base, artifacts_base=tmp_path) == f"{base}(1)"
    (tmp_path / f"{base}(1)").mkdir()
    assert allocate_next_artifact_id(base, artifacts_base=tmp_path) == f"{base}(2)"


def test_promotion_updates_registry_current(tmp_path: Path):
    base = DEFAULT_ARTIFACT_ID
    src = Path(__file__).resolve().parents[1] / "CALENDAR" / "models" / "artifacts" / base
    assert src.is_dir()
    _copy_artifact(src, tmp_path, base)
    _copy_artifact(src, tmp_path, f"{base}(1)")

    write_calendar_artifact_registry(
        {"current": base, "artifacts": [base, f"{base}(1)"]},
        artifacts_base=tmp_path,
    )
    reg = promote_calendar_artifact(f"{base}(1)", artifacts_base=tmp_path)
    assert reg["current"] == f"{base}(1)"
    assert resolve_current_artifact_id(artifacts_base=tmp_path) == f"{base}(1)"


def test_provider_loads_registry_current_by_default():
    provider = create_calendar_provider(mode="artifact")
    assert isinstance(provider, ArtifactDiskBackend)
    assert provider.version.artifact_id == resolve_current_artifact_id()


def test_provider_loads_explicit_artifact_id(tmp_path: Path):
    base = DEFAULT_ARTIFACT_ID
    src = Path(__file__).resolve().parents[1] / "CALENDAR" / "models" / "artifacts" / base
    _copy_artifact(src, tmp_path, base)
    _copy_artifact(src, tmp_path, f"{base}(1)")
    write_calendar_artifact_registry(
        {"current": base, "artifacts": [base, f"{base}(1)"]},
        artifacts_base=tmp_path,
    )

    explicit = ArtifactDiskBackend(
        artifact_id=f"{base}(1)",
        artifacts_base=tmp_path,
    )
    assert explicit.version.artifact_id == f"{base}(1)"
    assert explicit.get_month_panel(0)["zodiac_window_index"] == 0

    current = ArtifactDiskBackend(use_current=True, artifacts_base=tmp_path)
    assert current.version.artifact_id == base


def test_provider_loads_promoted_artifact(tmp_path: Path):
    base = DEFAULT_ARTIFACT_ID
    promoted = f"{base}(1)"
    src = Path(__file__).resolve().parents[1] / "CALENDAR" / "models" / "artifacts" / base
    _copy_artifact(src, tmp_path, base)
    _copy_artifact(src, tmp_path, promoted)
    write_calendar_artifact_registry(
        {"current": base, "artifacts": [base]},
        artifacts_base=tmp_path,
    )
    register_artifact(promoted, artifacts_base=tmp_path)
    promote_calendar_artifact(promoted, artifacts_base=tmp_path)

    provider = ArtifactDiskBackend(use_current=True, artifacts_base=tmp_path)
    assert provider.version.artifact_id == promoted


def test_register_artifact_appends_without_promotion(tmp_path: Path):
    base = DEFAULT_ARTIFACT_ID
    src = Path(__file__).resolve().parents[1] / "CALENDAR" / "models" / "artifacts" / base
    _copy_artifact(src, tmp_path, base)
    new_id = f"{base}(1)"
    _copy_artifact(src, tmp_path, new_id)
    write_calendar_artifact_registry(
        {"current": base, "artifacts": [base]},
        artifacts_base=tmp_path,
    )
    reg = register_artifact(new_id, artifacts_base=tmp_path)
    assert new_id in reg["artifacts"]
    assert reg["current"] == base


def test_backward_compat_explicit_default_artifact():
    version = CalendarVersion.from_artifact_id(DEFAULT_ARTIFACT_ID)
    provider = create_calendar_provider(mode="artifact", version=version)
    panel = provider.get_month_panel(42)
    assert panel["zodiac_window_index"] == 42


def test_event_graph_registry_authoritative_over_package_layout():
    root = graphs_package_root()
    reg_path = root / "registry.json"
    assert reg_path.is_file()
    payload = json.loads(reg_path.read_text(encoding="utf-8"))
    assert (root / payload["current"]).is_dir()


def test_promote_missing_artifact_raises(tmp_path: Path):
    write_calendar_artifact_registry(
        {"current": DEFAULT_ARTIFACT_ID, "artifacts": [DEFAULT_ARTIFACT_ID]},
        artifacts_base=tmp_path,
    )
    with pytest.raises(ValueError, match="not found"):
        promote_calendar_artifact("calendar_v9-9-99", artifacts_base=tmp_path)
