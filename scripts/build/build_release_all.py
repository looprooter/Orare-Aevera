#!/usr/bin/env python3
"""Deprecated alias for scripts/build_project.py (Phase CLEAN-16)."""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts" / "build"))

from build_project import build_project, main

__all__ = ["build_project", "build_release_all", "main"]


def build_release_all(**kwargs: object) -> None:
    build_project(**kwargs)


if __name__ == "__main__":
    raise SystemExit(main())
