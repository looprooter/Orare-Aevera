"""Phase 9 real device validation gate tests."""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]


@pytest.mark.skipif(
    not (ROOT / "dist" / "wasm" / "engine.wasm").is_file(),
    reason="WASM artifact required",
)
def test_real_device_validation_harness() -> None:
    proc = subprocess.run(
        [sys.executable, "scripts/run_real_device_gate.py"],
        cwd=ROOT,
        capture_output=True,
        text=True,
    )
    assert proc.returncode == 0, proc.stderr or proc.stdout
    assert "REAL_DEVICE_GATE_OK" in proc.stdout


def test_device_fingerprint_registry_append_only_schema() -> None:
    path = ROOT / "contract" / "device" / "aevaran_device_fingerprint_registry.json"
    assert path.is_file()
    doc = json.loads(path.read_text(encoding="utf-8"))
    assert doc.get("registry_version") == "1.0.0"
    assert "entries" in doc
    assert isinstance(doc["entries"], list)
