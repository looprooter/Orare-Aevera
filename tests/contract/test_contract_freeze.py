"""Contract freeze + parity enforcement (Phase 3)."""

from __future__ import annotations

import json
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


class ContractFreezeTests(unittest.TestCase):
    def test_freeze_lock_exists(self) -> None:
        lock = ROOT / "contract" / "freeze" / "contract.freeze.lock.json"
        self.assertTrue(lock.is_file(), "contract.freeze.lock.json missing")

    def test_contract_integrity(self) -> None:
        proc = subprocess.run(
            [sys.executable, str(ROOT / "scripts" / "verify_contract_integrity.py")],
            cwd=ROOT,
            capture_output=True,
            text=True,
        )
        self.assertEqual(proc.returncode, 0, proc.stderr or proc.stdout)

    def test_contract_parity(self) -> None:
        proc = subprocess.run(
            [sys.executable, str(ROOT / "scripts" / "verify_contract_parity.py")],
            cwd=ROOT,
            capture_output=True,
            text=True,
        )
        self.assertEqual(proc.returncode, 0, proc.stderr or proc.stdout)

    def test_wasm_transport_lint(self) -> None:
        proc = subprocess.run(
            [sys.executable, str(ROOT / "scripts" / "wasm_transport_lint.py")],
            cwd=ROOT,
            capture_output=True,
            text=True,
        )
        self.assertEqual(proc.returncode, 0, proc.stderr or proc.stdout)

    def test_convenience_drift_scan(self) -> None:
        proc = subprocess.run(
            [sys.executable, str(ROOT / "scripts" / "convenience_drift_scan.py")],
            cwd=ROOT,
            capture_output=True,
            text=True,
        )
        self.assertEqual(proc.returncode, 0, proc.stderr or proc.stdout)

    def test_golden_reproducibility(self) -> None:
        proc = subprocess.run(
            [sys.executable, str(ROOT / "scripts" / "verify_golden_reproducibility.py")],
            cwd=ROOT,
            capture_output=True,
            text=True,
        )
        self.assertEqual(proc.returncode, 0, proc.stderr or proc.stdout)

    def test_freeze_lock_schema(self) -> None:
        lock = json.loads(
            (ROOT / "contract" / "freeze" / "contract.freeze.lock.json").read_text(
                encoding="utf-8"
            )
        )
        for key in (
            "schema",
            "engine_contract_version",
            "contract_operations_sha256",
            "golden_coverage_sha256",
            "wasm_golden_bundle_sha256",
            "certified_at",
        ):
            self.assertIn(key, lock)


if __name__ == "__main__":
    unittest.main()
