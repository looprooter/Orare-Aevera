"""Phase 27D — sealed build and publish readiness tests."""

from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


class Phase27DSealedBuildTests(unittest.TestCase):
    def test_wasmtime_guard_raises_when_missing(self) -> None:
        from release.wasmtime_guard import wasmtime_available

        if wasmtime_available():
            self.skipTest("wasmtime installed")
        from release.wasmtime_guard import require_wasmtime

        with self.assertRaises(RuntimeError):
            require_wasmtime(context="test")

    def test_sealed_installer_json_written_for_complete_tree(self) -> None:
        from release.installer_seal import seal_installers
        from tests.release.release_tree_fixtures import stage_minimal_release_tree

        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            release_root = stage_minimal_release_tree(base)
            (release_root / "windows").mkdir()
            (release_root / "windows" / "OraeAevara_Setup.exe").write_bytes(b"fake-setup")
            (release_root / "linux").mkdir()
            (release_root / "linux" / "OraeAevara.AppImage").write_bytes(b"fake-appimage")

            result = seal_installers(release_root=release_root)
            self.assertTrue(result.ok, msg="\n".join(result.errors))
            self.assertTrue(result.sealed)
            seal_path = release_root / "installers" / "installer_seal.json"
            self.assertTrue(seal_path.is_file())
            record = json.loads(seal_path.read_text(encoding="utf-8"))
            self.assertTrue(record["sealed"])
            self.assertEqual(sorted(record["platforms"]), ["linux", "tauri", "windows"])
            self.assertEqual(record["engine_contract"], "v1")
            self.assertTrue(str(record["hash"]).startswith("sha256:"))

    def test_sealed_certification_rejects_dry_run(self) -> None:
        from release.certification import VerificationFacts, decide_certification
        from release.installer_seal import InstallerSealResult
        from release.offline_seal import SealCheckResult
        from release.reproducibility_verify import ReproducibilityResult

        facts = VerificationFacts(
            offline=SealCheckResult(ok=True, manifest_verified=True, signature_verified=True),
            installer=InstallerSealResult(ok=True, checked=True, sealed=True),
            reproducibility=ReproducibilityResult(ok=True),
        )
        with self.assertRaises(ValueError):
            decide_certification(facts, sealed_build=True, dry_run=True)

    def test_sealed_certification_sets_publish_ready(self) -> None:
        from release.certification import VerificationFacts, decide_certification
        from release.installer_seal import InstallerSealResult
        from release.offline_seal import SealCheckResult
        from release.reproducibility_verify import ReproducibilityResult

        facts = VerificationFacts(
            offline=SealCheckResult(ok=True, manifest_verified=True, signature_verified=True),
            installer=InstallerSealResult(ok=True, checked=True, sealed=True),
            reproducibility=ReproducibilityResult(ok=True),
        )
        record = decide_certification(facts, sealed_build=True)
        self.assertTrue(record["certified"])
        self.assertEqual(record["publish_status"], "ready_for_github_push")
        self.assertTrue(record["sealed_build"])

    def test_github_publish_validate_only(self) -> None:
        import sys

        sys.path.insert(0, str(ROOT / "scripts"))
        from github_release_publish import validate_publish_readiness

        verdict = validate_publish_readiness(sealed=True)
        if verdict.ready_for_github_push:
            self.skipTest("already certified sealed tree present")
        self.assertFalse(verdict.ready_for_github_push)
        self.assertTrue(verdict.blockers)

    def test_gate_stages_constants(self) -> None:
        from release.gate_stages import SEALED_BUILD_STAGES

        self.assertEqual(
            SEALED_BUILD_STAGES,
            (
                "build_wasm",
                "build_frontend",
                "seal_installers",
                "run_reproducibility",
                "scan_artifacts",
                "final_certification",
            ),
        )


if __name__ == "__main__":
    unittest.main()
