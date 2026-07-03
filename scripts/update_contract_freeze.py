#!/usr/bin/env python3
"""Wrapper → scripts/dev/update_contract_freeze.py (CLEAN-17)."""

import runpy
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
target = ROOT / "scripts" / "dev" / "update_contract_freeze.py"
sys.exit(runpy.run_path(str(target), run_name='__main__') or 0)
