#!/usr/bin/env python3
"""Populate EVENT_GRAPHS primary cycles for cosmology_v1."""

from __future__ import annotations

import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

from CALENDAR.events.graphs.generator import generate_primary_graphs
from CALENDAR.events.graphs.horizon import (
    HORIZON_END_MAYAN_ATOMIC_S,
    HORIZON_START_MAYAN_ATOMIC_S,
    PRIMARY_GRAPH_CYCLES,
)
from CALENDAR.events.graphs.validate import GraphValidationError, validate_cycle_graph, validate_registry


def main() -> int:
    print(
        f"Generating EVENT_GRAPHS for horizon "
        f"[{HORIZON_START_MAYAN_ATOMIC_S}, {HORIZON_END_MAYAN_ATOMIC_S}] ..."
    )
    results = generate_primary_graphs()
    for cycle_id in PRIMARY_GRAPH_CYCLES:
        validate_cycle_graph(cycle_id)
        print(f"  {cycle_id}: {len(results[cycle_id])} events — validated OK")
    validate_registry()
    print("Registry validated OK")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except GraphValidationError as exc:
        print(f"Validation failed: {exc}", file=sys.stderr)
        raise SystemExit(1)
