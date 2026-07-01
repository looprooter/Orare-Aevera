"""Update channel governance (Phase 7)."""

from __future__ import annotations

import json
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


class UpdateChannelTests(unittest.TestCase):
    def test_update_channel_exists(self) -> None:
        path = ROOT / "contract" / "update" / "aevaran_update_channel.json"
        self.assertTrue(path.is_file())

    def test_version_registry_exists(self) -> None:
        path = ROOT / "contract" / "update" / "aevaran_version_registry.json"
        self.assertTrue(path.is_file())

    def test_update_channel_immutable_model(self) -> None:
        channel = json.loads(
            (ROOT / "contract" / "update" / "aevaran_update_channel.json").read_text(
                encoding="utf-8"
            )
        )
        self.assertEqual(channel["release_model"], "immutable_artifact_chain")
        self.assertEqual(channel["update_strategy"], "append_only_versions")
        self.assertIn("modify_engine_logic", channel["forbidden_operations"])

    def test_verify_update_channel_integrity(self) -> None:
        proc = subprocess.run(
            [sys.executable, str(ROOT / "scripts" / "verify_update_channel_integrity.py")],
            cwd=ROOT,
            capture_output=True,
            text=True,
        )
        self.assertEqual(proc.returncode, 0, proc.stderr or proc.stdout)

    def test_installer_update_check(self) -> None:
        proc = subprocess.run(
            [
                sys.executable,
                str(ROOT / "scripts" / "aevaran_installer_update_manager.py"),
                "check",
            ],
            cwd=ROOT,
            capture_output=True,
            text=True,
        )
        self.assertEqual(proc.returncode, 0, proc.stderr or proc.stdout)


if __name__ == "__main__":
    unittest.main()
