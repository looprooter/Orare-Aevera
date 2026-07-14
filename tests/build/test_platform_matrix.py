"""Phase E — host capability matrix + packaging capability tests."""

from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from buildlib.hash_utils import sha256_file
from buildlib.platform_artifacts import (
    emit_platform_artifacts,
    emit_windows_desktop_shell,
)
from buildlib.platform_matrix import inspect_host_capabilities, write_capability_matrix
from releng.common.platform_capability import can_package, packaging_capabilities
from releng.common.snapshot import load_snapshot
from releng.linux.capability import PlatformCapabilityError, require_linux_desktop_shell
from releng.mobile.android import (
    MobilePlatformCapabilityError as AndroidCapError,
    require_android_application_package,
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


class PlatformMatrixTests(unittest.TestCase):
    def test_matrix_reports_windows_available(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            _science_tree(root)
            matrix = inspect_host_capabilities(root=root)
            self.assertIn("windows.desktop_shell", matrix.available_roles())
            self.assertIn("linux.desktop_shell", matrix.unavailable_roles())
            path = write_capability_matrix(matrix, root=root)
            self.assertTrue(path.is_file())
            raw = json.loads(path.read_text(encoding="utf-8"))
            self.assertEqual(raw["schema"], "orae.platform_capability_matrix/v1")

    def test_emit_preserves_science_and_writes_index(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            paths = _science_tree(root)
            before_rb = sha256_file(paths.runtime_bundle_manifest)
            before_wasm = sha256_file(paths.wasm_engine)
            before_cosmo = sha256_file(paths.cosmology_bundle)

            linux_src = root / "L"
            linux_src.write_bytes(b"\x7fELF" + b"\x00" * 40)
            apk = root / "a.apk"
            apk.write_bytes(b"APK")

            result = emit_platform_artifacts(
                root=root,
                linux_source=linux_src,
                android_apk=apk,
                require_windows=True,
            )
            self.assertIn("windows.desktop_shell", result.records)
            self.assertIn("linux.desktop_shell", result.records)
            self.assertIn("android.application_package", result.mobile_entries)
            self.assertTrue(result.index_path.is_file())
            self.assertIsNotNone(result.matrix_path)

            self.assertEqual(sha256_file(paths.runtime_bundle_manifest), before_rb)
            self.assertEqual(sha256_file(paths.wasm_engine), before_wasm)
            self.assertEqual(sha256_file(paths.cosmology_bundle), before_cosmo)

            snap = create_snapshot(
                paths=paths,
                source_commit="deadbeef",
                product_version="1.0.1",
            )
            view = load_snapshot(snap.snapshot_id, manifest_path=snap.manifest_path)
            caps = packaging_capabilities(view)
            self.assertTrue(caps["windows"]["available"])
            self.assertTrue(caps["linux"]["available"])
            self.assertTrue(caps["android"]["available"])
            self.assertFalse(caps["macos"]["available"])
            self.assertFalse(caps["ios"]["available"])
            self.assertTrue(can_package(view, "linux"))
            self.assertFalse(can_package(view, "ios"))

            # Platform isolation: Windows-only snapshot cannot satisfy Linux/Android
            emit_windows_desktop_shell(root=root)
            # wipe linux/android dirs from previous emit for isolation check on fresh snap
            # (current view already has linux — create windows-only tree)
            root2 = root / "solo"
            paths2 = _science_tree(root2)
            emit_windows_desktop_shell(root=root2)
            snap2 = create_snapshot(
                paths=paths2,
                source_commit="cafebabe",
                product_version="1.0.1",
            )
            view2 = load_snapshot(snap2.snapshot_id, manifest_path=snap2.manifest_path)
            with self.assertRaises(PlatformCapabilityError):
                require_linux_desktop_shell(view2)
            with self.assertRaises(AndroidCapError):
                require_android_application_package(view2)
            self.assertTrue(can_package(view2, "windows"))


if __name__ == "__main__":
    unittest.main()
