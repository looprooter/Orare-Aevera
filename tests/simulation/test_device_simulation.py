"""Device simulation and installer parity (Phase 8)."""

from __future__ import annotations

import json
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


class DeviceSimulationTests(unittest.TestCase):
    def test_installer_runtime_contract_exists(self) -> None:
        path = ROOT / "contract" / "installer" / "installer_runtime_contract.json"
        self.assertTrue(path.is_file())

    def test_device_simulation_harness(self) -> None:
        proc = subprocess.run(
            [sys.executable, str(ROOT / "tests" / "simulation" / "aevaran_device_simulation_harness.py")],
            cwd=ROOT,
            capture_output=True,
            text=True,
        )
        self.assertEqual(proc.returncode, 0, proc.stderr or proc.stdout)

    def test_installer_manifests_exist(self) -> None:
        for platform in ("ios", "android", "desktop", "web"):
            path = ROOT / "dist" / "installer" / platform / "manifest.json"
            if not path.is_file():
                subprocess.run(
                    [sys.executable, str(ROOT / "scripts" / "build_installer_manifests.py")],
                    cwd=ROOT,
                    check=True,
                )
                break
        for platform in ("ios", "android", "desktop", "web"):
            manifest = json.loads(
                (ROOT / "dist" / "installer" / platform / "manifest.json").read_text(encoding="utf-8")
            )
            self.assertEqual(manifest["engine_mode"], "WASM_TRANSPORT")
            self.assertIn("wasm_bundle_hash", manifest)


if __name__ == "__main__":
    unittest.main()
