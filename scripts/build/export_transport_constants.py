#!/usr/bin/env python3
"""Export COSMOLOGY scientific constants for WASM transport (Phase 5J)."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from buildlib.transport_constants_sync import (  # noqa: E402
    MANIFEST_PATH,
    RUST_PATH,
    export_transport_constants,
)


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Synchronize COSMOLOGY constants into WASM transport artifacts",
    )
    parser.add_argument(
        "--verify",
        action="store_true",
        help="Fail if generated artifacts are stale relative to COSMOLOGY",
    )
    args = parser.parse_args()

    try:
        manifest = export_transport_constants(verify_only=args.verify)
    except (FileNotFoundError, RuntimeError, ValueError, KeyError) as exc:
        print(str(exc), file=sys.stderr)
        return 1

    if args.verify:
        print("TRANSPORT_CONSTANTS_SYNC_OK")
        return 0

    print(f"Wrote {RUST_PATH}")
    print(f"Wrote {MANIFEST_PATH}")
    print(json.dumps(manifest["constants"], indent=2))
    print("TRANSPORT_CONSTANTS_EXPORT_OK")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
