#!/usr/bin/env python3
"""Phase 26D.2 / 27A — CLI façade for release reproducibility (orchestration only).

Implementation authority: release/reproducibility_verify.py
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from release.constants import release_tree_root
from release.reproducibility_verify import verify_release_reproducibility


def _wasmtime_available() -> bool:
    try:
        import wasmtime  # noqa: F401
    except ImportError:
        return False
    return True


def main() -> int:
    parser = argparse.ArgumentParser(description="Verify Orae Aevara release reproducibility")
    parser.add_argument(
        "--release-root",
        type=Path,
        default=None,
        help="Versioned release tree (default: dist/release/v<version>/)",
    )
    parser.add_argument(
        "--include-wasm-parity",
        action="store_true",
        help="Include live WASM parity check (requires wasmtime)",
    )
    args = parser.parse_args()

    include_parity = args.include_wasm_parity
    if include_parity and not _wasmtime_available():
        print("VERIFY_REPRODUCIBILITY: SKIPPED wasm parity (wasmtime unavailable)")
        include_parity = False

    root = args.release_root or release_tree_root()
    result = verify_release_reproducibility(root if root.is_dir() else None, include_wasm_parity=include_parity)

    if result.warnings:
        for warn in result.warnings:
            print(f"  ! {warn}")

    if result.errors:
        print("Reproducibility errors:", file=sys.stderr)
        for err in result.errors:
            print(f"  x {err}", file=sys.stderr)
        print("VERIFY_REPRODUCIBILITY: FAIL", file=sys.stderr)
        return 1

    print("VERIFY_REPRODUCIBILITY: PASS")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
