"""Phase 25.C6 — release manifest and signature integrity tests."""

from __future__ import annotations

import json
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

RELEASE_MANIFEST = ROOT / "dist" / "release_manifest.json"
RELEASE_TREE = ROOT / "dist" / "release" / "v1.0.1"
ENGINE_VERSION = ROOT / "engine" / "engine_version.py"


class ReleaseIntegrityC6Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        from release.manifest_builder import build_manifest

        cls.manifest = build_manifest()

    def test_release_frozen_flag(self) -> None:
        text = ENGINE_VERSION.read_text(encoding="utf-8")
        self.assertIn("RELEASE_FROZEN = True", text)
        self.assertIn('PRODUCT_RELEASE_VERSION = "1.0.1"', text)

    def test_manifest_required_fields(self) -> None:
        self.assertEqual(self.manifest["engine_contract_version"], "v1")
        self.assertEqual(self.manifest["calendar_artifact_id"], "calendar_v1-1-1")
        self.assertTrue(self.manifest["release_frozen"])
        hashes = self.manifest["hashes"]
        self.assertIsNotNone(hashes.get("cosmology_tree_sha256"))
        self.assertIsNotNone(hashes.get("calendar_tree_sha256"))
        self.assertIsNotNone(hashes.get("wasm_binary_sha256"))

    def test_manifest_signature_valid(self) -> None:
        from release.artifact_signer import sign_manifest, verify_signature

        signature = sign_manifest(self.manifest)
        self.assertTrue(verify_signature(self.manifest, signature))
        self.assertTrue(signature.startswith("ORAE-AEVARA-SIGNATURE-V1:"))

    def test_wasm_mobile_hash_parity_in_manifest(self) -> None:
        hashes = self.manifest["hashes"]
        wasm = hashes.get("wasm_binary_sha256")
        mobile = hashes.get("mobile_wasm_sha256")
        if wasm and mobile:
            self.assertEqual(wasm, mobile)

    def test_reproducibility_lock_passes(self) -> None:
        from release.reproducibility_lock import run_all_checks

        run_all_checks(include_wasm_parity=True)

    def test_release_tree_when_present(self) -> None:
        if not RELEASE_TREE.is_dir():
            self.skipTest("release tree not staged — run stage_release_tree.py")
        manifest_path = RELEASE_TREE / "manifest.json"
        signature_path = RELEASE_TREE / "signature.txt"
        self.assertTrue(manifest_path.is_file())
        self.assertTrue(signature_path.is_file())
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        signature = signature_path.read_text(encoding="utf-8").strip()
        from release.artifact_signer import verify_signature

        self.assertTrue(verify_signature(manifest, signature))

    def test_no_dev_api_in_release_frontend(self) -> None:
        dist = ROOT / "frontend" / "dist"
        if not dist.is_dir():
            self.skipTest("frontend/dist not built")
        baked_dev_patterns = (
            re.compile(r'"cosmicApiUrl"\s*:\s*"https?://'),
            re.compile(r'"apiUrl"\s*:\s*"https?://'),
            re.compile(r"http://127\.0\.0\.1:8000", re.I),
            re.compile(r"http://10\.0\.2\.2:8000", re.I),
            re.compile(r"http://192\.168\.\d+\.\d+:8000", re.I),
        )
        hits: list[str] = []
        for js in list(dist.rglob("*.js"))[:40]:
            text = js.read_text(encoding="utf-8", errors="ignore")
            for pat in baked_dev_patterns:
                if pat.search(text):
                    hits.append(f"{js.relative_to(ROOT)} ({pat.pattern})")
                    break
        self.assertEqual(hits, [])


if __name__ == "__main__":
    unittest.main()
