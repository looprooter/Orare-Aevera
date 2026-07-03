#!/usr/bin/env python3
"""Installer Pipeline V1 script — RETIRED (Phase CLEAN-14)."""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from buildlib.v1_retired import retire_script


def main() -> int:
    retire_script("run_phase_clean_12_cleanup.py")


if __name__ == "__main__":
    raise SystemExit(main())
