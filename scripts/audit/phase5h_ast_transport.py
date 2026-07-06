#!/usr/bin/env python3
"""Phase 5H — AST transport parity at fixed t (post epoch sync)."""

from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def main() -> int:
    env = os.environ.copy()
    env["CARGO_TARGET_DIR"] = str(ROOT / "wasm" / "target")
    print("=== Phase 5H AST Transport Audit ===")
    print("Running wasm calendar.ast certified-t unit test...")
    subprocess.run(
        ["cargo", "test", "calendar_ast_resolves_at_certified_t", "--", "--nocapture"],
        cwd=ROOT / "wasm",
        env=env,
        check=True,
    )
    print("PASS: fixed-t AST transport remains deterministic in WASM")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except subprocess.CalledProcessError:
        print("FAIL: Phase 5H AST transport audit", file=sys.stderr)
        raise SystemExit(1)
