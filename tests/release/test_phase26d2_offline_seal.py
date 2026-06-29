"""Phase 26D.2 — offline seal certification tests (release gate context)."""

from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tests" / "release"))
from release_tree_fixtures import stage_minimal_release_tree


class OfflineSealVerifierD2Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        wasm = ROOT / "dist" / "wasm" / "engine.wasm"
        if not wasm.is_file():
            raise unittest.SkipTest("WASM engine not built — run build_wasm_engine.py")

    def test_verifier_catches_missing_engine_wasm(self) -> None:
        from release.offline_seal import verify_platform_assets

        with tempfile.TemporaryDirectory() as tmp:
            root = stage_minimal_release_tree(Path(tmp))
            (root / "wasm" / "engine.wasm").unlink()
            result = verify_platform_assets(root)
            self.assertFalse(result.ok)
            self.assertTrue(any("engine.wasm" in err for err in result.errors))

    def test_verifier_catches_missing_signature(self) -> None:
        from release.manifest_verify import verify_release_tree_integrity

        with tempfile.TemporaryDirectory() as tmp:
            root = stage_minimal_release_tree(Path(tmp))
            (root / "signature.txt").unlink()
            result = verify_release_tree_integrity(root)
            self.assertFalse(result.ok)
            self.assertTrue(any("signature" in err.lower() for err in result.errors))

    def test_verifier_catches_version_mismatch(self) -> None:
        from release.manifest_verify import verify_release_tree_integrity

        with tempfile.TemporaryDirectory() as tmp:
            root = stage_minimal_release_tree(Path(tmp))
            manifest = json.loads((root / "manifest.json").read_text(encoding="utf-8"))
            manifest["product_release_version"] = "9.9.9"
            (root / "manifest.json").write_text(json.dumps(manifest) + "\n", encoding="utf-8")
            result = verify_release_tree_integrity(root)
            self.assertFalse(result.ok)
            self.assertTrue(any("product_release_version" in err for err in result.errors))

    def test_certification_report_generated_correctly(self) -> None:
        from release.certification import (
            VerificationFacts,
            decide_certification,
            write_certification,
        )
        from release.installer_seal import InstallerSealResult
        from release.offline_seal import verify_offline_seal
        from release.reproducibility_verify import verify_release_reproducibility

        with tempfile.TemporaryDirectory() as tmp:
            root = stage_minimal_release_tree(Path(tmp))
            offline = verify_offline_seal(root)
            repro = verify_release_reproducibility(root, include_wasm_parity=False)

            partial = VerificationFacts(
                offline=offline,
                installer=InstallerSealResult(ok=False, checked=False),
                reproducibility=repro,
            )
            record = decide_certification(partial, pytest_passed=True)
            self.assertEqual(record["version"], "1.0.1")
            self.assertEqual(record["engine_contract"], "v1")
            self.assertTrue(record["offline_seal"])
            self.assertTrue(record["manifest_verified"])
            self.assertFalse(record["certified"])

            complete = VerificationFacts(
                offline=offline,
                installer=InstallerSealResult(ok=True, checked=True),
                reproducibility=repro,
            )
            certified = decide_certification(complete, pytest_passed=True)
            self.assertTrue(certified["certified"])

            out = Path(tmp) / "release"
            json_path, md_path = write_certification(certified, output_dir=out)
            self.assertTrue(json_path.is_file())
            self.assertTrue(md_path.is_file())
            loaded = json.loads(json_path.read_text(encoding="utf-8"))
            self.assertTrue(loaded["certified"])
            self.assertIn("Certification checks", md_path.read_text(encoding="utf-8"))

    def test_ci_gate_lists_d2_verifier(self) -> None:
        text = (ROOT / "scripts" / "ci_release_gate.py").read_text(encoding="utf-8")
        self.assertIn("release.certification", text)
        self.assertIn("certify", text)
        self.assertIn("run_scan_artifacts_stage", text)
        self.assertIn("run_reproducibility_stage", text)
        self.assertIn("run_seal_installers_stage", text)
        self.assertIn("--sealed-build", text)
        self.assertIn("tests/runtime/offline_core.py", text)
        self.assertIn("WASM PARITY", text)
        gate_stages = (ROOT / "release" / "gate_stages.py").read_text(encoding="utf-8")
        self.assertIn("SEALED_BUILD_STAGES", gate_stages)
        self.assertIn("scan_artifacts", gate_stages)
        self.assertNotIn("write_certification_stage", gate_stages)

    def test_certification_authority_module(self) -> None:
        cert = (ROOT / "release" / "certification.py").read_text(encoding="utf-8")
        self.assertIn("def decide_certification", cert)
        self.assertIn("def write_certification", cert)
        self.assertIn("def certify", cert)
        report = (ROOT / "release" / "certification_report.py").read_text(encoding="utf-8")
        self.assertIn("release.certification", report)
        self.assertNotIn("certified = (", report)

    def test_reproducibility_manifest_stable(self) -> None:
        from release.reproducibility_verify import verify_manifest_rebuild_stable

        result = verify_manifest_rebuild_stable()
        self.assertTrue(result.ok, result.errors)

    def test_authoritative_verifier_script_exists(self) -> None:
        path = ROOT / "scripts" / "verify_release_offline_seal.py"
        self.assertTrue(path.is_file())
        text = path.read_text(encoding="utf-8")
        self.assertIn("run_offline_seal_for_root", text)
        self.assertIn("release.certification", text)
        self.assertIn("certify", text)
        self.assertNotIn("write_certification_stage", text)


if __name__ == "__main__":
    unittest.main()
