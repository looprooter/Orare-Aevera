"""REL-2B.1 — Windows portable ZIP builder tests."""

from __future__ import annotations

import json
import tempfile
import unittest
import zipfile
from pathlib import Path
from unittest import mock

from releng.common.hashing import sha256_file
from releng.common.validation import PackagingGateError
from releng.snapshot.create import SnapshotterPaths, create_snapshot
from releng.windows.portable import (
    WindowsPortableError,
    build_windows_portable,
    package_filename,
    tree_fingerprint,
)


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
    (unified / "extra.txt").write_text("uaec-extra", encoding="utf-8")
    (rb / "manifest.json").write_text(
        json.dumps({"schema": "orae-runtime-bundle/v1"}),
        encoding="utf-8",
    )
    (rb / "payload.bin").write_bytes(b"rb-payload")
    (cert_dir / "runtime_certification.json").write_text(
        json.dumps({"status": "PASS", "runtime_version": "1.0"}),
        encoding="utf-8",
    )
    (frontend / ".orae-frontend-provenance.json").write_text(
        json.dumps({"schema": "orae-frontend-provenance/v1"}),
        encoding="utf-8",
    )
    (tauri / "OraeAevara.exe").write_bytes(b"exe-bytes")
    (tauri / "sidecar.dll").write_bytes(b"dll-bytes")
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


class WindowsPortableBuilderTests(unittest.TestCase):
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
            result = build_windows_portable(
                snap.snapshot_id,
                snapshot_manifest_path=snap.manifest_path,
                output_dir=packages,
                **kwargs,
            )
        return snap, result

    def test_valid_snapshot_produces_zip_and_manifest(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            paths = _build_certified_tree(root)
            before_artifacts = tree_fingerprint(root / "dist" / "artifacts")
            before_rb = tree_fingerprint(root / "dist" / "runtime_bundle")
            before_cert = tree_fingerprint(root / "dist" / "runtime_certification")

            snap, result = self._package(root, paths)

            expected_name = package_filename("1.0.1")
            self.assertEqual(result.package_path.name, expected_name)
            self.assertTrue(result.package_path.is_file())
            self.assertTrue(result.manifest_path.is_file())

            with zipfile.ZipFile(result.package_path, "r") as zf:
                names = set(zf.namelist())
            self.assertIn("OraeAevara/OraeAevara.exe", names)
            self.assertIn("OraeAevara/sidecar.dll", names)
            self.assertIn("OraeAevara/calendar/engine.wasm", names)
            self.assertIn("OraeAevara/cosmology/cosmology_bundle.zip", names)
            self.assertIn("OraeAevara/runtime/manifest.json", names)
            self.assertIn("OraeAevara/release.lock.json", names)
            self.assertIn("OraeAevara/SNAPSHOT.txt", names)

            raw = json.loads(result.manifest_path.read_text(encoding="utf-8"))
            self.assertEqual(raw["schema"], "orae.platform_package_manifest/v1")
            self.assertEqual(raw["platform"], "windows")
            self.assertEqual(raw["derived_from_snapshot_id"], snap.snapshot_id)
            self.assertEqual(raw["package_sha256"], sha256_file(result.package_path))
            self.assertEqual(raw["package_sha256"], result.package_sha256)
            self.assertEqual(raw["builder"]["name"], "build_windows_release.py")

            self.assertEqual(before_artifacts, tree_fingerprint(root / "dist" / "artifacts"))
            self.assertEqual(before_rb, tree_fingerprint(root / "dist" / "runtime_bundle"))
            self.assertEqual(
                before_cert,
                tree_fingerprint(root / "dist" / "runtime_certification"),
            )

    def test_output_collision_fails_without_force(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            paths = _build_certified_tree(root)
            self._package(root, paths)
            with self.assertRaises(WindowsPortableError) as ctx:
                self._package(root, paths)
            self.assertIn("already exists", str(ctx.exception))

    def test_force_overwrites(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            paths = _build_certified_tree(root)
            _, first = self._package(root, paths)
            _, second = self._package(root, paths, force=True)
            self.assertEqual(first.package_path, second.package_path)
            self.assertTrue(second.package_path.is_file())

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
                    build_windows_portable(
                        "does-not-exist",
                        snapshot_manifest_path=root / "missing.json",
                        output_dir=packages,
                    )

    def test_modified_artifact_before_packaging_fails(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            paths = _build_certified_tree(root)
            snap = create_snapshot(
                paths=paths,
                source_commit="deadbeef",
                product_version="1.0.1",
            )
            paths.wasm_engine.write_bytes(b"tampered-wasm")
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
                    build_windows_portable(
                        snap.snapshot_id,
                        snapshot_manifest_path=snap.manifest_path,
                        output_dir=packages,
                    )

    def test_failed_runtime_certification_fails(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            paths = _build_certified_tree(root)
            paths.runtime_certification.write_text(
                json.dumps({"status": "FAIL"}),
                encoding="utf-8",
            )
            with self.assertRaises(Exception):
                create_snapshot(
                    paths=paths,
                    source_commit="deadbeef",
                    product_version="1.0.1",
                )

    def test_missing_desktop_shell_fails_at_package(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            paths = _build_certified_tree(root)
            paths.desktop_exe.unlink()
            # Snapshotter treats desktop as optional — create snapshot without it
            snap = create_snapshot(
                paths=paths,
                source_commit="deadbeef",
                product_version="1.0.1",
            )
            self.assertNotIn("desktop_shell", snap.manifest["core_artifacts"])
            packages = root / "packages" / "windows"
            evidence = root / "platforms" / "windows" / "package_manifest.json"
            with mock.patch(
                "releng.common.manifests.platform_manifest_path",
                return_value=evidence,
            ), mock.patch(
                "releng.common.lifecycle.platform_manifest_path",
                return_value=evidence,
            ):
                with self.assertRaises(WindowsPortableError) as ctx:
                    build_windows_portable(
                        snap.snapshot_id,
                        snapshot_manifest_path=snap.manifest_path,
                        output_dir=packages,
                    )
            self.assertIn("desktop_shell", str(ctx.exception))


if __name__ == "__main__":
    unittest.main()
