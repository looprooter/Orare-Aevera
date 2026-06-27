#!/usr/bin/env python3
"""Promote a calendar artifact to registry current (pointer update only)."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from CALENDAR.models.artifacts.registry import promote_calendar_artifact


def main() -> None:
    parser = argparse.ArgumentParser(description="Promote calendar artifact to current")
    parser.add_argument(
        "artifact_id",
        help="Artifact id to promote (e.g. calendar_v1-1-12(2))",
    )
    parser.add_argument(
        "--artifacts-base",
        type=Path,
        default=None,
        help="Artifact root (default: CALENDAR/models/artifacts/)",
    )
    args = parser.parse_args()

    reg = promote_calendar_artifact(args.artifact_id, artifacts_base=args.artifacts_base)
    print(f"Promoted current -> {reg['current']}")
    print(f"Registered artifacts: {', '.join(reg['artifacts'])}")


if __name__ == "__main__":
    main()
