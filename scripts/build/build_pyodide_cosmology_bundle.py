#!/usr/bin/env python3
"""Build a Pyodide-mountable COSMOLOGY source bundle (Phase 5F / R-2B1)."""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from buildlib.pyodide_bundle import build_cosmology_bundle


def build_bundle():
    return build_cosmology_bundle()


if __name__ == "__main__":
    build_bundle()
