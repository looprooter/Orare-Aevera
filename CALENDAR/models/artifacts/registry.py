"""
Phase 15 — calendar artifact lifecycle registry.

Release artifacts are never overwritten; registry.current selects the active bundle.
"""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

from CALENDAR.models.artifacts.compile import artifacts_root

_RELEASE_SUFFIX = re.compile(r"^(?P<base>calendar_v\d+-\d+-\d+)\((?P<release>\d+)\)$")
_BASE_ID = re.compile(r"^calendar_v\d+-\d+-\d+$")


def strip_release_suffix(artifact_id: str) -> str:
    m = _RELEASE_SUFFIX.match(artifact_id)
    if m:
        return m.group("base")
    return artifact_id


def artifact_registry_path(*, artifacts_base: Path | None = None) -> Path:
    return (artifacts_base if artifacts_base is not None else artifacts_root()) / "registry.json"


def read_calendar_artifact_registry(*, artifacts_base: Path | None = None) -> dict[str, Any]:
    path = artifact_registry_path(artifacts_base=artifacts_base)
    if not path.is_file():
        from CALENDAR.config.calendar_settings import SETTINGS

        lineage = SETTINGS.calendar_lineage_id
        return {"current": lineage, "artifacts": [lineage]}
    return json.loads(path.read_text(encoding="utf-8"))


def write_calendar_artifact_registry(
    payload: dict[str, Any],
    *,
    artifacts_base: Path | None = None,
) -> Path:
    path = artifact_registry_path(artifacts_base=artifacts_base)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".json.tmp")
    tmp.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    tmp.replace(path)
    return path


def resolve_current_artifact_id(*, artifacts_base: Path | None = None) -> str:
    reg = read_calendar_artifact_registry(artifacts_base=artifacts_base)
    return str(reg["current"])


def list_registered_artifacts(*, artifacts_base: Path | None = None) -> tuple[str, ...]:
    reg = read_calendar_artifact_registry(artifacts_base=artifacts_base)
    return tuple(reg.get("artifacts", []))


def _artifact_dir_exists(artifact_id: str, *, artifacts_base: Path | None = None) -> bool:
    root = artifacts_base if artifacts_base is not None else artifacts_root()
    return (root / artifact_id).is_dir()


def register_artifact(
    artifact_id: str,
    *,
    artifacts_base: Path | None = None,
    set_current: bool = False,
) -> dict[str, Any]:
    if not _artifact_dir_exists(artifact_id, artifacts_base=artifacts_base):
        raise ValueError(f"artifact folder not found: {artifact_id!r}")
    reg = read_calendar_artifact_registry(artifacts_base=artifacts_base)
    artifacts = list(reg.get("artifacts", []))
    if artifact_id not in artifacts:
        artifacts.append(artifact_id)
    reg["artifacts"] = artifacts
    if set_current:
        reg["current"] = artifact_id
    write_calendar_artifact_registry(reg, artifacts_base=artifacts_base)
    return reg


def promote_calendar_artifact(
    artifact_id: str,
    *,
    artifacts_base: Path | None = None,
) -> dict[str, Any]:
    """Update registry current pointer only — no artifact modifications."""
    if not _artifact_dir_exists(artifact_id, artifacts_base=artifacts_base):
        raise ValueError(f"artifact folder not found: {artifact_id!r}")
    reg = read_calendar_artifact_registry(artifacts_base=artifacts_base)
    artifacts = list(reg.get("artifacts", []))
    if artifact_id not in artifacts:
        artifacts.append(artifact_id)
    reg["artifacts"] = artifacts
    reg["current"] = artifact_id
    write_calendar_artifact_registry(reg, artifacts_base=artifacts_base)
    return reg


def allocate_next_artifact_id(
    base_artifact_id: str,
    *,
    artifacts_base: Path | None = None,
) -> str:
    """
  Return the next non-colliding artifact id for a base engine identity.

  calendar_v1-1-12 → calendar_v1-1-12(1) when base exists
  calendar_v1-1-12(2) → calendar_v1-1-12(3) when (2) is max
  """
    base = strip_release_suffix(base_artifact_id)
    if not _BASE_ID.match(base):
        raise ValueError(f"invalid base artifact id: {base_artifact_id!r}")
    root = artifacts_base if artifacts_base is not None else artifacts_root()
    release_numbers: list[int] = []
    if (root / base).is_dir():
        release_numbers.append(0)
    suffix_pattern = re.compile(re.escape(base) + r"\((\d+)\)$")
    if root.is_dir():
        for entry in root.iterdir():
            if not entry.is_dir():
                continue
            m = suffix_pattern.match(entry.name)
            if m:
                release_numbers.append(int(m.group(1)))
    if not release_numbers:
        return base
    next_release = max(release_numbers) + 1
    return f"{base}({next_release})"
