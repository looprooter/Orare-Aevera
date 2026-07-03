"""Phase ARTIFACT-VERIFY-01 — sequential build determinism test."""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
BUILD_SCRIPT = ROOT / "scripts" / "build" / "build_project.py"
SNAPSHOT_PATH = ROOT / "dist" / "ci" / "current" / "artifact_snapshot.json"


def _build_tooling_available() -> bool:
    return bool(shutil.which("cargo")) and bool(shutil.which("npm") or shutil.which("npm.cmd"))


def _run_build() -> None:
    env = os.environ.copy()
    env["ORAE_SKIP_ARTIFACT_VERIFY"] = "1"
    subprocess.run(
        [sys.executable, str(BUILD_SCRIPT)],
        cwd=ROOT,
        check=True,
        env=env,
    )


def _load_comparable_snapshot() -> dict:
    sys.path.insert(0, str(ROOT))
    sys.path.insert(0, str(ROOT / "scripts" / "audit"))
    from artifact_integrity_snapshot import build_snapshot, snapshot_comparable

    if SNAPSHOT_PATH.is_file():
        payload = json.loads(SNAPSHOT_PATH.read_text(encoding="utf-8"))
    else:
        payload = build_snapshot()
    return snapshot_comparable(payload)


@unittest.skipUnless(_build_tooling_available(), "cargo and npm required for full build")
class ArtifactDeterminismTests(unittest.TestCase):
    def test_two_sequential_builds_produce_identical_artifacts(self) -> None:
        """Run build twice; WASM, frontend, and desktop fingerprints must match."""
        sys.path.insert(0, str(ROOT))
        sys.path.insert(0, str(ROOT / "scripts" / "audit"))
        from artifact_integrity_snapshot import compare_snapshots, write_snapshot

        _run_build()
        first = json.loads(SNAPSHOT_PATH.read_text(encoding="utf-8"))
        first_cmp = _load_comparable_snapshot()

        _run_build()
        second = json.loads(SNAPSHOT_PATH.read_text(encoding="utf-8"))
        second_cmp = _load_comparable_snapshot()

        mismatches = compare_snapshots(first, second)
        self.assertEqual(
            mismatches,
            [],
            msg="artifact determinism failure:\n" + "\n".join(mismatches),
        )
        self.assertEqual(first_cmp, second_cmp)

        # Ensure required fields are populated after a successful build.
        self.assertTrue(first["wasm"].get("sha256"), "WASM hash missing after build")
        self.assertTrue(first["frontend"].get("tree_sha256"), "frontend tree hash missing")
        self.assertTrue(first["desktop"].get("tree_sha256"), "desktop tree hash missing")
        self.assertEqual(len(first["frontend"].get("entry_bundles", [])), 1)


if __name__ == "__main__":
    unittest.main()
