#!/usr/bin/env python3
"""Wrapper → scripts/dev/orae_aevara_launcher.py (CLEAN-17)."""

import runpy
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
target = ROOT / "scripts" / "dev" / "orae_aevara_launcher.py"
sys.exit(runpy.run_path(str(target), run_name='__main__') or 0)
