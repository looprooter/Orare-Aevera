"""Phase 27C — release artifact contract tests."""

from __future__ import annotations

import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


class Phase27CArtifactContractTests(unittest.TestCase):
    def test_validate_minimal_release_tree(self) -> None:
        from release.artifact_contract import validate_release_bundle
        from tests.release.release_tree_fixtures import stage_minimal_release_tree

        base = ROOT / "dist" / "release" / "_test_contract"
        if base.exists():
            import shutil

            shutil.rmtree(base)
        release_root = stage_minimal_release_tree(base)
        result = validate_release_bundle(release_root)
        self.assertTrue(result.ok, msg="\n".join(result.errors))

    def test_forbidden_embedded_python_path(self) -> None:
        from release.artifact_contract import validate_release_bundle
        from tests.release.release_tree_fixtures import stage_minimal_release_tree

        base = ROOT / "dist" / "release" / "_test_forbidden"
        if base.exists():
            import shutil

            shutil.rmtree(base)
        release_root = stage_minimal_release_tree(base)
        bad = release_root / "embedded_python" / "runtime.zip"
        bad.parent.mkdir()
        bad.write_bytes(b"bad")
        result = validate_release_bundle(release_root)
        self.assertFalse(result.ok)
        self.assertTrue(any("embedded_python" in err for err in result.errors))

    def test_publication_metadata_fields(self) -> None:
        from release.artifact_contract import build_publication_metadata
        from release.certification import decide_certification
        from release.gate_stages import (
            run_installer_seal_stage,
            run_offline_seal_stage,
            run_reproducibility_stage,
        )
        from release.certification import VerificationFacts
        from release.offline_seal import SealCheckResult

        offline_result, _ = run_offline_seal_stage()
        installer_result, _ = run_installer_seal_stage()
        repro_result, _ = run_reproducibility_stage()
        facts = VerificationFacts(
            offline=offline_result
            or SealCheckResult(ok=False, errors=["offline seal not evaluated"]),
            installer=installer_result,
            reproducibility=repro_result,
        )
        record = decide_certification(facts, pytest_passed=True, dry_run=True)
        meta = build_publication_metadata(certification_record=record)
        for key in (
            "artifact_version",
            "engine_contract",
            "wasm_engine",
            "calendar_artifact",
            "build_mode",
            "ci_gate_version",
            "certification_hash",
            "publish_status",
        ):
            self.assertIn(key, meta)
        self.assertEqual(meta["publish_status"], "pending_external_auth_setup")
        self.assertTrue(record["dry_run"])
        self.assertTrue(record["certification_hash"].startswith("sha256:"))

    def test_assemble_writes_lock_and_metadata(self) -> None:
        from release.artifact_contract import assemble_publication_artifacts
        from release.certification import collect_verification_facts, decide_certification
        from tests.release.release_tree_fixtures import stage_minimal_release_tree

        base = ROOT / "dist" / "release" / "_test_assemble"
        if base.exists():
            import shutil

            shutil.rmtree(base)
        release_root = stage_minimal_release_tree(base)
        facts = collect_verification_facts()
        record = decide_certification(facts, pytest_passed=True, dry_run=True)
        assemble_publication_artifacts(
            certification_record=record,
            release_root=release_root,
        )
        self.assertTrue((release_root / "reproducibility_lock.json").is_file())
        self.assertTrue((release_root / "metadata" / "release_artifact.json").is_file())
        self.assertTrue((release_root / "release_certification.json").is_file())
        lock = json.loads((release_root / "reproducibility_lock.json").read_text(encoding="utf-8"))
        self.assertEqual(lock["engine_contract"], "v1")


if __name__ == "__main__":
    unittest.main()
