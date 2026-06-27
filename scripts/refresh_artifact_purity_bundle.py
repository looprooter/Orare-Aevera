#!/usr/bin/env python3
"""Refresh purity bundle files for an existing artifact id (in-place)."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from CALENDAR.config.calendar_settings import SETTINGS
from CALENDAR.models.artifacts import compile_calendar_artifact, write_calendar_artifact


def main() -> None:
    parser = argparse.ArgumentParser(description="Rebuild artifact purity bundle in place")
    parser.add_argument(
        "--artifact-id",
        default=SETTINGS.calendar_lineage_id,
        help="Artifact folder to refresh (default: SETTINGS.calendar_lineage_id)",
    )
    args = parser.parse_args()
    print(f"Compiling purity bundle for {args.artifact_id} …")
    artifact = compile_calendar_artifact(artifact_id=args.artifact_id)
    out = write_calendar_artifact(artifact)
    print(f"Wrote purity bundle -> {out}")
    print(f"registry.json, temporal_index.json, swas_snapshot.json + {len(artifact.month_panels)} panels")


if __name__ == "__main__":
    main()
