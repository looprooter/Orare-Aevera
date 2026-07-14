#!/usr/bin/env python3
"""BUILD_GRAPH — inspect host platform artifact emit capabilities (Phase E)."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from buildlib.platform_matrix import (  # noqa: E402
    inspect_host_capabilities,
    write_capability_matrix,
)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description=(
            "Report which certified platform artifacts this host can emit. "
            "Does not rebuild science or create packages."
        )
    )
    parser.add_argument(
        "--write",
        action="store_true",
        help="Write dist/artifacts/platforms/platform_capability_matrix.json",
    )
    parser.add_argument(
        "--json",
        action="store_true",
        help="Print full JSON matrix",
    )
    args = parser.parse_args(argv)

    matrix = inspect_host_capabilities()
    if args.write:
        path = write_capability_matrix(matrix)
        print(f"matrix_written={path}")

    if args.json:
        print(json.dumps(matrix.to_dict(), indent=2))
        return 0

    print("PLATFORM_CAPABILITY_MATRIX")
    print(f"host_os={matrix.host_os}")
    print(f"host_architecture={matrix.host_architecture}")
    print(f"runtime_bundle_sha256={matrix.runtime_bundle_sha256 or 'unavailable'}")
    print("available:")
    for role in matrix.available_roles():
        print(f"  ✓ {role}")
    print("unavailable:")
    for role in matrix.unavailable_roles():
        cap = matrix.capabilities[role]
        print(f"  ✗ {role} — {cap.reason}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
