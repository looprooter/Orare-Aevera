"""Cross-platform distribution seal (Phase 6)."""

from __future__ import annotations

import json
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


class DistributionSealTests(unittest.TestCase):
    def test_distribution_manifest_exists(self) -> None:
        path = ROOT / "contract" / "distribution" / "aevaran_distribution_manifest.json"
        self.assertTrue(path.is_file(), "aevaran_distribution_manifest.json missing")

    def test_distribution_manifest_schema(self) -> None:
        manifest = json.loads(
            (
                ROOT / "contract" / "distribution" / "aevaran_distribution_manifest.json"
            ).read_text(encoding="utf-8")
        )
        for key in (
            "distribution_version",
            "engine_contract_version",
            "release_version",
            "platforms",
            "certification_seal",
            "engine_attestation",
        ):
            self.assertIn(key, manifest)
        self.assertEqual(manifest["engine_contract_version"], "v1")
        for platform in ("ios", "android", "desktop", "web"):
            self.assertIn(platform, manifest["platforms"])
            self.assertEqual(manifest["platforms"][platform]["engine_mode"], "WASM_TRANSPORT")

    def test_verify_distribution_integrity(self) -> None:
        proc = subprocess.run(
            [sys.executable, str(ROOT / "scripts" / "verify_distribution_integrity.py")],
            cwd=ROOT,
            capture_output=True,
            text=True,
        )
        self.assertEqual(proc.returncode, 0, proc.stderr or proc.stdout)


if __name__ == "__main__":
    unittest.main()
