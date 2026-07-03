#!/usr/bin/env python3
"""Wrapper → scripts/audit/audit_shadow_references.py (CLEAN-17)."""

import runpy
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
target = ROOT / "scripts" / "audit" / "audit_shadow_references.py"
sys.exit(runpy.run_path(str(target), run_name='__main__') or 0)
