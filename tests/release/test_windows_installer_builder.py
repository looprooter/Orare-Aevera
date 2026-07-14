"""REL-2B.2 — Windows installer builder tests."""

from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from releng.common.hashing import sha256_file
from releng.common.validation import PackagingGateError
from releng.snapshot.create import SnapshotterPaths, create_snapshot
from releng.windows.installer import (
    WindowsInstallerError,
    build_windows_installer,
    find_iscc,
    package_filename,
    render_inno_script,
)
from releng.windows.portable import tree_fingerprint


def _build_certified_tree(root: Path) -> SnapshotterPaths:
    artifacts = root / "dist" / "artifacts"
    wasm = artifacts / "wasm"
    pyodide = artifacts / "pyodide"
    unified = artifacts / "unified"
    frontend = artifacts / "frontend"
    desktop = artifacts / "desktop"
    tauri = desktop / "tauri"
    rb = root / "dist" / "runtime_bundle"
    cert_dir = root / "dist" / "runtime_certification"

    for d in (wasm, pyodide, unified, frontend, tauri, rb, cert_dir):
        d.mkdir(parents=True, exist_ok=True)

    (wasm / "engine.wasm").write_bytes(b"wasm-engine")
    (pyodide / "cosmology_bundle.zip").write_bytes(b"cosmo-zip")
    (pyodide / ".orae-cosmology-bundle-provenance.json").write_text(
        json.dumps({"schema": "orae-cosmology-bundle-provenance/v1", "lineage": "frozen-test"}),
        encoding="utf-8",
    )
    (unified / "uaec_manifest.json").write_text(
        json.dumps({"schema": "uaec/v1"}),
        encoding="utf-8",
    )
    (rb / "manifest.json").write_text(
        json.dumps({"schema": "orae-runtime-bundle/v1"}),
        encoding="utf-8",
    )
    (cert_dir / "runtime_certification.json").write_text(
        json.dumps({"status": "PASS", "runtime_version": "1.0"}),
        encoding="utf-8",
    )
    (frontend / ".orae-frontend-provenance.json").write_text(
        json.dumps({"schema": "orae-frontend-provenance/v1"}),
        encoding="utf-8",
    )
    (tauri / "OraeAevara.exe").write_bytes(b"exe-bytes")
    (desktop / "release.lock.json").write_text(
        json.dumps({"release_id": "abc"}),
        encoding="utf-8",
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
        desktop_dir=desktop,
        desktop_exe=tauri / "OraeAevara.exe",
        release_lock=desktop / "release.lock.json",
        ter_path=root / "missing-ter.json",
        runtime_certification=cert_dir / "runtime_certification.json",
        snapshots_root=root / "dist" / "release" / "snapshots",
    )


def _fake_compile(script: Path, output: Path) -> None:
    """Test double for ISCC: write a deterministic installer blob."""
    if not script.is_file():
        raise AssertionError(f"missing iss script: {script}")
    text = script.read_text(encoding="utf-8")
    if "[Files]" not in text or "OraeAevara.exe" not in text:
        raise AssertionError("iss script missing expected staging references")
    # Produce the exact path create_installer expects (output path passed by caller
    # is the final exe_path; compiler is responsible for creating it).
    # create_installer passes exe_path as second arg but ISCC uses OutputDir from script.
    # Our fake must write to the path create_installer checks — which is exe_path.
    # The compile_fn signature is (script, exe_path).
    output.write_bytes(b"FAKE-INNO-INSTALLER:" + script.read_bytes()[:64])


class WindowsInstallerBuilderTests(unittest.TestCase):
    def _package(self, root: Path, paths: SnapshotterPaths, **kwargs):
        snap = create_snapshot(
            paths=paths,
            source_commit="deadbeef",
            product_version="1.0.1",
            created_at_utc="2026-07-12T00:00:00Z",
        )
        packages = root / "packages" / "windows"
        evidence = root / "platforms" / "windows" / "package_manifest.json"
        with mock.patch(
            "releng.common.manifests.platform_manifest_path",
            return_value=evidence,
        ), mock.patch(
            "releng.common.lifecycle.platform_manifest_path",
            return_value=evidence,
        ):
            result = build_windows_installer(
                snap.snapshot_id,
                snapshot_manifest_path=snap.manifest_path,
                output_dir=packages,
                compile_fn=_fake_compile,
                **kwargs,
            )
        return snap, result

    def test_valid_snapshot_produces_installer_and_manifest(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            paths = _build_certified_tree(root)
            before_artifacts = tree_fingerprint(root / "dist" / "artifacts")
            before_rb = tree_fingerprint(root / "dist" / "runtime_bundle")
            before_cert = tree_fingerprint(root / "dist" / "runtime_certification")

            snap, result = self._package(root, paths)

            self.assertEqual(result.package_path.name, package_filename("1.0.1"))
            self.assertTrue(result.package_path.is_file())
            self.assertTrue(result.manifest_path.is_file())

            raw = json.loads(result.manifest_path.read_text(encoding="utf-8"))
            self.assertEqual(raw["schema"], "orae.platform_package_manifest/v1")
            self.assertEqual(raw["platform"], "windows")
            self.assertEqual(raw["derived_from_snapshot_id"], snap.snapshot_id)
            self.assertEqual(raw["package_sha256"], sha256_file(result.package_path))
            self.assertEqual(raw["builder"]["module"], "releng.windows.installer")
            self.assertEqual(raw["builder"]["package_format"], "installer")

            self.assertEqual(before_artifacts, tree_fingerprint(root / "dist" / "artifacts"))
            self.assertEqual(before_rb, tree_fingerprint(root / "dist" / "runtime_bundle"))
            self.assertEqual(
                before_cert,
                tree_fingerprint(root / "dist" / "runtime_certification"),
            )

    def test_does_not_modify_existing_portable_zip(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            paths = _build_certified_tree(root)
            packages = root / "packages" / "windows"
            packages.mkdir(parents=True)
            portable = packages / "OraeAevara-1.0.1-windows-portable.zip"
            portable.write_bytes(b"portable-bytes")
            before = portable.read_bytes()
            self._package(root, paths)
            self.assertEqual(portable.read_bytes(), before)

    def test_output_collision_fails_without_force(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            paths = _build_certified_tree(root)
            self._package(root, paths)
            with self.assertRaises(WindowsInstallerError) as ctx:
                self._package(root, paths)
            self.assertIn("already exists", str(ctx.exception))

    def test_missing_snapshot_fails(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            packages = root / "packages" / "windows"
            evidence = root / "platforms" / "windows" / "package_manifest.json"
            with mock.patch(
                "releng.common.manifests.platform_manifest_path",
                return_value=evidence,
            ), mock.patch(
                "releng.common.lifecycle.platform_manifest_path",
                return_value=evidence,
            ):
                with self.assertRaises(PackagingGateError):
                    build_windows_installer(
                        "missing",
                        snapshot_manifest_path=root / "nope.json",
                        output_dir=packages,
                        compile_fn=_fake_compile,
                    )

    def test_tampered_artifact_fails(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            paths = _build_certified_tree(root)
            snap = create_snapshot(
                paths=paths,
                source_commit="deadbeef",
                product_version="1.0.1",
            )
            paths.wasm_engine.write_bytes(b"tampered")
            packages = root / "packages" / "windows"
            evidence = root / "platforms" / "windows" / "package_manifest.json"
            with mock.patch(
                "releng.common.manifests.platform_manifest_path",
                return_value=evidence,
            ), mock.patch(
                "releng.common.lifecycle.platform_manifest_path",
                return_value=evidence,
            ):
                with self.assertRaises(PackagingGateError):
                    build_windows_installer(
                        snap.snapshot_id,
                        snapshot_manifest_path=snap.manifest_path,
                        output_dir=packages,
                        compile_fn=_fake_compile,
                    )

    def test_render_inno_script_references_staging(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            paths = _build_certified_tree(root)
            snap = create_snapshot(
                paths=paths,
                source_commit="deadbeef",
                product_version="1.0.1",
            )
            from releng.common.snapshot import load_snapshot

            view = load_snapshot(snap.snapshot_id, manifest_path=snap.manifest_path)
            app_root = root / "stage" / "OraeAevara"
            app_root.mkdir(parents=True)
            (app_root / "OraeAevara.exe").write_bytes(b"x")
            text = render_inno_script(
                snapshot=view,
                app_root=app_root,
                output_dir=root / "out",
                output_basename="OraeAevara-1.0.1-windows-installer",
                icon_path=None,
            )
            self.assertIn("[Setup]", text)
            self.assertIn("AppPublisher=Rootlooper", text)
            self.assertIn("VersionInfoProductName=Orae Aevara", text)
            self.assertIn("VersionInfoDescription=Orae Aevara", text)
            self.assertIn(f"VersionInfoVersion={view.product_version}", text)
            self.assertNotIn("VersionInfoCompanyName", text)
            self.assertIn(str(app_root.resolve()).replace("/", "\\"), text)
            self.assertIn(snap.snapshot_id, text)

    def test_find_iscc_or_skip_note(self) -> None:
        try:
            path = find_iscc()
            self.assertTrue(path.is_file())
        except WindowsInstallerError:
            self.skipTest("ISCC not installed on this host")


if __name__ == "__main__":
    unittest.main()
