"""Phase 26D.2 — offline seal and release certification tests."""

from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def _stage_minimal_release_tree(base: Path) -> Path:
    """Create a minimal passing release tree for verifier tests."""
    from release.artifact_signer import sign_manifest
    from release.manifest_builder import build_manifest

    release_root = base / "v1.0.1"
    release_root.mkdir(parents=True)

    manifest = build_manifest()
    (release_root / "manifest.json").write_text(
        json.dumps(manifest, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    signature = sign_manifest(manifest)
    (release_root / "signature.txt").write_text(signature + "\n", encoding="utf-8")
    (release_root / "installer_config.json").write_text(
        json.dumps(
            {
                "version": manifest["product_release_version"],
                "engine_contract_version": manifest["engine_contract_version"],
                "calendar_artifact_id": manifest["calendar_artifact_id"],
            },
            indent=2,
            sort_keys=True,
        )
        + "\n",
        encoding="utf-8",
    )

    wasm_dir = release_root / "wasm"
    wasm_dir.mkdir()
    wasm_src = ROOT / "dist" / "wasm" / "engine.wasm"
    if wasm_src.is_file():
        (wasm_dir / "engine.wasm").write_bytes(wasm_src.read_bytes())
    else:
        (wasm_dir / "engine.wasm").write_bytes(b"\x00asm")

    desktop = release_root / "desktop-tauri"
    (desktop / "tauri").mkdir(parents=True)
    (desktop / "tauri" / "OraeAevara.exe").write_bytes(b"MZ-fake")
    frontend = desktop / "frontend" / "dist"
    wasm_assets = frontend / "assets" / "wasm"
    wasm_assets.mkdir(parents=True)
    (frontend / "index.html").write_text("<html></html>", encoding="utf-8")
    (wasm_assets / "engine.wasm").write_bytes((wasm_dir / "engine.wasm").read_bytes())
    (desktop / "assets").mkdir()
    (desktop / "assets" / "engine.wasm").write_bytes((wasm_dir / "engine.wasm").read_bytes())
    (desktop / "assets" / "wasmManifest.json").write_text("{}", encoding="utf-8")
    release = desktop / "release"
    (release / "wasm").mkdir(parents=True)
    (release / "wasm" / "engine.wasm").write_bytes((wasm_dir / "engine.wasm").read_bytes())
    (release / "release_manifest.json").write_text(
        json.dumps(manifest, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    (release / "signature.txt").write_text(signature + "\n", encoding="utf-8")
    (desktop / "OFFLINE_ONLY.flag").write_text("offline_only=1\n", encoding="utf-8")
    (release / "OFFLINE_ONLY.flag").write_text("offline_only=1\n", encoding="utf-8")

    android = release_root / "android"
    android.mkdir()
    (android / "engine.wasm").write_bytes((wasm_dir / "engine.wasm").read_bytes())
    (android / "wasmManifest.json").write_text("{}", encoding="utf-8")

    return release_root


class OfflineSealVerifierD2Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        wasm = ROOT / "dist" / "wasm" / "engine.wasm"
        if not wasm.is_file():
            raise unittest.SkipTest("WASM engine not built — run build_wasm_engine.py")

    def test_verifier_catches_injected_http_urls(self) -> None:
        from release.artifact_scan import scan_tree

        with tempfile.TemporaryDirectory() as tmp:
            root = _stage_minimal_release_tree(Path(tmp))
            leaked = root / "desktop-tauri" / "frontend" / "dist" / "assets" / "leak.js"
            leaked.write_text('const u = "http://127.0.0.1:8000/api";\n', encoding="utf-8")
            result = scan_tree(root)
            self.assertFalse(result.ok)
            self.assertTrue(any("http_url" in hit or "loopback" in hit for hit in result.forbidden_hits))

    def test_verifier_catches_missing_engine_wasm(self) -> None:
        from release.offline_seal import verify_platform_assets

        with tempfile.TemporaryDirectory() as tmp:
            root = _stage_minimal_release_tree(Path(tmp))
            (root / "wasm" / "engine.wasm").unlink()
            result = verify_platform_assets(root)
            self.assertFalse(result.ok)
            self.assertTrue(any("engine.wasm" in err for err in result.errors))

    def test_verifier_catches_missing_signature(self) -> None:
        from release.manifest_verify import verify_release_tree_integrity

        with tempfile.TemporaryDirectory() as tmp:
            root = _stage_minimal_release_tree(Path(tmp))
            (root / "signature.txt").unlink()
            result = verify_release_tree_integrity(root)
            self.assertFalse(result.ok)
            self.assertTrue(any("signature" in err.lower() for err in result.errors))

    def test_verifier_catches_version_mismatch(self) -> None:
        from release.manifest_verify import verify_release_tree_integrity

        with tempfile.TemporaryDirectory() as tmp:
            root = _stage_minimal_release_tree(Path(tmp))
            manifest = json.loads((root / "manifest.json").read_text(encoding="utf-8"))
            manifest["product_release_version"] = "9.9.9"
            (root / "manifest.json").write_text(json.dumps(manifest) + "\n", encoding="utf-8")
            result = verify_release_tree_integrity(root)
            self.assertFalse(result.ok)
            self.assertTrue(any("product_release_version" in err for err in result.errors))

    def test_verifier_catches_missing_offline_flag(self) -> None:
        from release.offline_seal import verify_platform_assets

        with tempfile.TemporaryDirectory() as tmp:
            root = _stage_minimal_release_tree(Path(tmp))
            (root / "desktop-tauri" / "OFFLINE_ONLY.flag").unlink()
            (root / "desktop-tauri" / "release" / "OFFLINE_ONLY.flag").unlink()
            result = verify_platform_assets(root)
            self.assertFalse(result.ok)
            self.assertTrue(any("OFFLINE_ONLY" in err for err in result.errors))

    def test_minimal_tree_passes_offline_seal(self) -> None:
        from release.offline_seal import verify_offline_seal

        with tempfile.TemporaryDirectory() as tmp:
            root = _stage_minimal_release_tree(Path(tmp))
            result = verify_offline_seal(root)
            self.assertTrue(result.ok, result.errors)

    def test_certification_report_generated_correctly(self) -> None:
        from release.certification_report import build_certification_report, write_certification_artifacts
        from release.offline_seal import verify_offline_seal
        from release.reproducibility_verify import verify_release_reproducibility

        with tempfile.TemporaryDirectory() as tmp:
            root = _stage_minimal_release_tree(Path(tmp))
            offline = verify_offline_seal(root)
            repro = verify_release_reproducibility(root, include_wasm_parity=False)
            report = build_certification_report(offline=offline, reproducibility=repro, runtime_purity_ok=True)
            self.assertEqual(report["release"], "1.0.1")
            self.assertEqual(report["engine_contract"], "v1")
            self.assertTrue(report["offline_seal"])
            self.assertTrue(report["manifest_verified"])
            self.assertTrue(report["signature_verified"])
            self.assertIn("generated_at", report)

            out = Path(tmp) / "release"
            json_path, md_path = write_certification_artifacts(report, output_dir=out)
            self.assertTrue(json_path.is_file())
            self.assertTrue(md_path.is_file())
            loaded = json.loads(json_path.read_text(encoding="utf-8"))
            self.assertEqual(loaded["release"], report["release"])
            self.assertIn("Certification checks", md_path.read_text(encoding="utf-8"))

    def test_ci_gate_lists_d2_verifier(self) -> None:
        text = (ROOT / "scripts" / "ci_release_gate.py").read_text(encoding="utf-8")
        self.assertIn("release.gate_stages", text)
        self.assertIn("run_offline_seal_stage", text)
        self.assertIn("run_reproducibility_stage", text)
        self.assertIn("run_installer_seal_stage", text)
        self.assertIn("OPTIONAL WASM PARITY", text)
        self.assertIn("SKIPPED", text)
        gate_stages = (ROOT / "release" / "gate_stages.py").read_text(encoding="utf-8")
        self.assertIn("OFFLINE SEAL (artifacts)", gate_stages)

    def test_reproducibility_manifest_stable(self) -> None:
        from release.reproducibility_verify import verify_manifest_rebuild_stable

        result = verify_manifest_rebuild_stable()
        self.assertTrue(result.ok, result.errors)

    def test_authoritative_verifier_script_exists(self) -> None:
        path = ROOT / "scripts" / "verify_release_offline_seal.py"
        self.assertTrue(path.is_file())
        text = path.read_text(encoding="utf-8")
        self.assertIn("run_offline_seal_for_root", text)
        self.assertIn("write_certification_stage", text)
        self.assertNotIn("verify_release_reproducibility", text)


if __name__ == "__main__":
    unittest.main()
