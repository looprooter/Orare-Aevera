#!/usr/bin/env python3
"""Installer Pipeline V1 script — RETIRED (Phase CLEAN-14)."""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from release.v1_retired import retire_script


def main() -> int:
    retire_script("validate_windows_installer_protocol.py")


if __name__ == "__main__":
    raise SystemExit(main())
