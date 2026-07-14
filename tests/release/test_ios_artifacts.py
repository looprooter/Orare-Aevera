"""Phase C — iOS platform artifact contract tests."""

from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from buildlib.hash_utils import sha256_file
from buildlib.platform_mobile import (
    MobilePlatformArtifactError,
    register_ios_application_package,
    validate_ios_metadata,
    verify_nested_artifact_digests,
)
from releng.common.snapshot import (
    load_snapshot,
    resolve_android_application_package,
    resolve_ios_application_package,
)
from releng.mobile.ios import (
    MobilePlatformCapabilityError,
    require_ios_application_package,
)
from releng.snapshot.create import SnapshotterPaths, create_snapshot


def _science_tree(root: Path) -> SnapshotterPaths:
    artifacts = root / "dist" / "artifacts"
    wasm = artifacts / "wasm"
    pyodide = artifacts / "pyodide"
    unified = artifacts / "unified"
    frontend = artifacts / "frontend"
    desktop = artifacts / "desktop" / "tauri"
    rb = root / "dist" / "runtime_bundle"
    cert_dir = root / "dist" / "runtime_certification"
    for d in (wasm, pyodide, unified, frontend, desktop, rb, cert_dir):
        d.mkdir(parents=True, exist_ok=True)
    (wasm / "engine.wasm").write_bytes(b"wasm-engine")
    (pyodide / "cosmology_bundle.zip").write_bytes(b"cosmo-zip")
    (pyodide / ".orae-cosmology-bundle-provenance.json").write_text(
        json.dumps({"schema": "orae-cosmology-bundle-provenance/v1", "lineage": "t"}),
        encoding="utf-8",
    )
    (unified / "uaec_manifest.json").write_text(
        json.dumps({"schema": "uaec/v1"}), encoding="utf-8"
    )
    (rb / "manifest.json").write_text(
        json.dumps({"schema": "orae-runtime-bundle/v1"}), encoding="utf-8"
    )
    (cert_dir / "runtime_certification.json").write_text(
        json.dumps({"status": "PASS", "runtime_version": "1.0"}), encoding="utf-8"
    )
    (frontend / ".orae-frontend-provenance.json").write_text(
        json.dumps({"schema": "orae-frontend-provenance/v1"}), encoding="utf-8"
    )
    pe = desktop / "OraeAevara.exe"
    pe.write_bytes(b"MZ" + b"\x00" * 32)
    (artifacts / "desktop" / "release.lock.json").write_text(
        json.dumps({"release_id": "x"}), encoding="utf-8"
    )
    return SnapshotterPaths(
        root=root,
        wasm_engine=wasm / "engine.wasm",
        cosmology_bundle=pyodide / "cosmology_bundle.zip",
        cosmology_provenance=pyodide / ".orae-cosmology-bundle-provenance.json",
        uaec_manifest=unified / "uaec_manifest.json",
        unified_dir=unified,
        runtime_bundle_manifest=rb / "manifest.json",
        runtime_bundle_dir=rb,
        frontend_dir=frontend,
        frontend_provenance=frontend / ".orae-frontend-provenance.json",
        desktop_dir=artifacts / "desktop",
        desktop_exe=pe,
        release_lock=artifacts / "desktop" / "release.lock.json",
        ter_path=root / "missing-ter.json",
        runtime_certification=cert_dir / "runtime_certification.json",
        snapshots_root=root / "dist" / "release" / "snapshots",
    )


class IosArtifactContractTests(unittest.TestCase):
    def test_role_resolution_and_bundle_manifest(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            paths = _science_tree(root)
            before_rb = sha256_file(paths.runtime_bundle_manifest)
            before_wasm = sha256_file(paths.wasm_engine)

            app = root / "OraeAevara.app"
            (app / "Contents" / "MacOS").mkdir(parents=True)
            (app / "Contents" / "MacOS" / "OraeAevara").write_bytes(
                b"\xcf\xfa\xed\xfe" + b"\x00" * 8
            )
            record = register_ios_application_package(root=root, app_bundle=app)
            validate_ios_metadata(record.to_snapshot_entry())
            self.assertEqual(record.platform, "ios")
            self.assertEqual(record.kind, "application_package")
            self.assertIn("app", record.artifacts)
            self.assertTrue(
                (
                    root
                    / "dist/artifacts/platforms/ios/application_package/bundle_manifest.json"
                ).is_file()
            )

            snap = create_snapshot(
                paths=paths,
                source_commit="deadbeef",
                product_version="1.0.1",
            )
            view = load_snapshot(snap.snapshot_id, manifest_path=snap.manifest_path)
            ref = resolve_ios_application_package(view)
            self.assertIsNotNone(ref)
            require_ios_application_package(view)
            self.assertIsNone(resolve_android_application_package(view))

            self.assertEqual(sha256_file(paths.runtime_bundle_manifest), before_rb)
            self.assertEqual(sha256_file(paths.wasm_engine), before_wasm)

    def test_missing_ios_capability_gate(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            paths = _science_tree(root)
            snap = create_snapshot(
                paths=paths,
                source_commit="deadbeef",
                product_version="1.0.1",
            )
            view = load_snapshot(snap.snapshot_id, manifest_path=snap.manifest_path)
            with self.assertRaises(MobilePlatformCapabilityError):
                require_ios_application_package(view)

    def test_ipa_hash_mismatch_fails(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            ipa = root / "in.ipa"
            ipa.write_bytes(b"IPA-BYTES")
            record = register_ios_application_package(root=root, ipa=ipa)
            entry = record.to_snapshot_entry()
            entry["artifacts"]["ipa"]["sha256"] = "cd" * 32
            with self.assertRaises(MobilePlatformArtifactError):
                verify_nested_artifact_digests(entry, root=root)

    def test_metadata_requires_app_or_ipa(self) -> None:
        with self.assertRaises(MobilePlatformArtifactError):
            validate_ios_metadata(
                {
                    "platform": "ios",
                    "kind": "application_package",
                    "architecture": "arm64",
                    "path": "x/",
                    "manifest_path": "m.json",
                    "manifest_sha256": "aa" * 32,
                    "builder": {"module": "BUILD_GRAPH.platform.ios"},
                    "provenance_ref": "p.json",
                    "artifacts": {},
                }
            )


if __name__ == "__main__":
    unittest.main()
