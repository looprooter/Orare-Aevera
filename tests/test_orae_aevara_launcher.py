"""Phase 20.3 — Orae Aevara launcher validation tests."""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_launcher_validate_passes():
    result = subprocess.run(
        [sys.executable, str(ROOT / "scripts" / "orae_aevara_launcher.py"), "validate"],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode == 0, result.stdout + result.stderr
