"""
Phase 15 — event graph lifecycle registry (package-level current pointer).

Downstream systems resolve the active graph bundle through this registry,
not filesystem scanning or hardcoded ids.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from CALENDAR.events.graphs.storage import graphs_package_root


def event_graph_registry_path(*, base: Path | None = None) -> Path:
    return (base if base is not None else graphs_package_root()) / "registry.json"


def read_event_graph_registry(*, base: Path | None = None) -> dict[str, Any]:
    path = event_graph_registry_path(base=base)
    if not path.is_file():
        from CALENDAR.config.calendar_settings import SETTINGS

        return {"current": SETTINGS.event_graph_lineage_id}
    return json.loads(path.read_text(encoding="utf-8"))


def write_event_graph_registry(
    payload: dict[str, Any],
    *,
    base: Path | None = None,
) -> Path:
    path = event_graph_registry_path(base=base)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".json.tmp")
    tmp.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    tmp.replace(path)
    return path


def resolve_current_event_graph_id(*, base: Path | None = None) -> str:
    reg = read_event_graph_registry(base=base)
    current = reg.get("current")
    if not current:
        from CALENDAR.config.calendar_settings import SETTINGS

        return SETTINGS.event_graph_lineage_id
    return str(current)


def promote_event_graph(event_graph_id: str, *, base: Path | None = None) -> dict[str, Any]:
    root = base if base is not None else graphs_package_root()
    bundle = root / event_graph_id
    if not bundle.is_dir():
        raise ValueError(f"event graph bundle not found: {bundle}")
    payload = {"current": event_graph_id}
    write_event_graph_registry(payload, base=base)
    return payload
