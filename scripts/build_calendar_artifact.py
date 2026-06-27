#!/usr/bin/env python3
"""Build a frozen calendar_vX-Y-Z artifact from the live engine."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from CALENDAR.models.artifacts import (
    artifacts_root,
    compile_calendar_artifact,
    write_calendar_artifact,
)
from CALENDAR.models.artifacts.registry import (
    allocate_next_artifact_id,
    register_artifact,
    strip_release_suffix,
)
from CALENDAR.config.calendar_settings import SETTINGS


def main() -> None:
    parser = argparse.ArgumentParser(description="Compile frozen CALENDAR artifact")
    parser.add_argument(
        "--artifact-id",
        default=SETTINGS.calendar_lineage_id,
        help=(
            f"Base engine artifact identity (default: {SETTINGS.calendar_lineage_id} from SETTINGS). "
            "If that folder already exists, the next release id is allocated "
            "(e.g. calendar_v1-1-12(1))."
        ),
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=None,
        help="Output directory (default: CALENDAR/models/artifacts/<id>/)",
    )
    parser.add_argument(
        "--artifacts-base",
        type=Path,
        default=None,
        help="Artifact registry root (default: CALENDAR/models/artifacts/)",
    )
    args = parser.parse_args()

    base_root = args.artifacts_base or artifacts_root()
    base_id = strip_release_suffix(args.artifact_id)
    target_id = allocate_next_artifact_id(base_id, artifacts_base=base_root)

    print(f"Compiling {target_id} …")
    artifact = compile_calendar_artifact(artifact_id=target_id)
    out = args.output or (base_root / target_id)
    write_calendar_artifact(artifact, output_dir=out)
    register_artifact(target_id, artifacts_base=base_root)
    print(f"Wrote {len(artifact.month_panels)} month panels -> {out}")
    print(f"compiled_cache_key={artifact.manifest['compiled_cache_key']}")
    print(f"Registered {target_id} (use promote_calendar_artifact.py to set current)")


if __name__ == "__main__":
    main()
