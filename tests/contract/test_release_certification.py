"""Release certification gate (Phase 5)."""

from __future__ import annotations

import json
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


class ReleaseCertificationTests(unittest.TestCase):
    def test_certificate_exists(self) -> None:
        path = ROOT / "contract" / "release" / "aevaran_release_certificate.json"
        self.assertTrue(path.is_file(), "aevaran_release_certificate.json missing")

    def test_distribution_lock_exists(self) -> None:
        path = ROOT / "contract" / "release" / "distribution.lock.json"
        self.assertTrue(path.is_file(), "distribution.lock.json missing")

    def test_certificate_schema(self) -> None:
        cert = json.loads(
            (ROOT / "contract" / "release" / "aevaran_release_certificate.json").read_text(
                encoding="utf-8"
            )
        )
        for key in (
            "release_version",
            "engine_contract_version",
            "contract_frozen",
            "freeze_lock_hash",
            "golden_coverage_hash",
            "wasm_bundle_hash",
            "ci_verified",
            "parity_verified",
            "strict_contract_null_policy",
        ):
            self.assertIn(key, cert)
        self.assertEqual(cert["engine_contract_version"], "v1")
        self.assertEqual(cert["release_version"], "1.0.0")
        self.assertTrue(cert["contract_frozen"])

    def test_verify_release_certification(self) -> None:
        proc = subprocess.run(
            [
                sys.executable,
                str(ROOT / "scripts" / "verify_release_certification.py"),
                "--skip-gate-subprocess",
            ],
            cwd=ROOT,
            capture_output=True,
            text=True,
        )
        self.assertEqual(proc.returncode, 0, proc.stderr or proc.stdout)


if __name__ == "__main__":
    unittest.main()
