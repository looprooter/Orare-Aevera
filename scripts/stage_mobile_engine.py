#!/usr/bin/env python3
"""
DEPRECATED (Phase 26B): mobile Python engine staging removed.

Production mobile builds use bundled WASM only::

    poetry run python scripts/stage_mobile_wasm.py
"""

from __future__ import annotations

import sys


def main() -> int:
    print(
        "stage_mobile_engine.py is deprecated (Phase 26B).\n"
        "Mobile release uses WASM only — run scripts/stage_mobile_wasm.py instead.",
        file=sys.stderr,
    )
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
