"""REL-2C.2 — Linux AppImage builder tests."""

from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from releng.common.hashing import sha256_file
from releng.common.validation import PackagingGateError
from releng.linux.appimage import (
    LinuxAppImageError,
    PlatformCapabilityError,
    build_linux_appimage,
    is_linux_runnable_binary,
    package_filename,
    require_linux_desktop_shell,
)
from releng.snapshot.create import SnapshotterPaths, create_snapshot
from releng.windows.portable import tree_fingerprint


def _elf_bytes() -> bytes:
    # Minimal ELF magic; not a real executable, sufficient for capability checks.
    return b"\x7fELF" + b"\x00" * 60


def _build_tree(root: Path, *, linux_shell: bool) -> SnapshotterPaths:
    artifacts = root / "dist" / "artifacts"
    wasm = artifacts / "wasm"
    pyodide = artifacts / "pyodide"
    unified = artifacts / "unified"
    frontend = artifacts / "frontend"
    desktop = artifacts / "desktop"
    shell_dir = desktop / "linux" if linux_shell else desktop / "tauri"
    rb = root / "dist" / "runtime_bundle"
    cert_dir = root / "dist" / "runtime_certification"

    for d in (wasm, pyodide, unified, frontend, shell_dir, rb, cert_dir):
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
    (desktop / "release.lock.json").write_text(
        json.dumps({"release_id": "abc"}),
        encoding="utf-8",
    )

    if linux_shell:
        shell = shell_dir / "OraeAevara"
        shell.write_bytes(_elf_bytes())
    else:
        shell = shell_dir / "OraeAevara.exe"
        shell.write_bytes(b"MZ" + b"\x00" * 64)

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
        desktop_exe=shell,
        release_lock=desktop / "release.lock.json",
        ter_path=root / "missing-ter.json",
        runtime_certification=cert_dir / "runtime_certification.json",
        snapshots_root=root / "dist" / "release" / "snapshots",
    )


def _fake_appimage_build(appdir: Path, output: Path) -> None:
    if not (appdir / "AppRun").is_file():
        raise AssertionError("AppDir missing AppRun")
    if not (appdir / "OraeAevara.desktop").is_file():
        raise AssertionError("AppDir missing desktop entry")
    staged = appdir / "OraeAevara"
    if not staged.is_dir():
        raise AssertionError("AppDir missing staged OraeAevara tree")
    output.write_bytes(b"FAKE-APPIMAGE:" + appdir.name.encode("utf-8"))


class LinuxRunnableDetectionTests(unittest.TestCase):
    def test_elf_accepted_exe_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            elf = root / "OraeAevara"
            elf.write_bytes(_elf_bytes())
            exe = root / "OraeAevara.exe"
            exe.write_bytes(b"MZ" + b"\x00" * 8)
            self.assertTrue(is_linux_runnable_binary(elf))
            self.assertFalse(is_linux_runnable_binary(exe))


class LinuxAppImageBuilderTests(unittest.TestCase):
    def _package(self, root: Path, paths: SnapshotterPaths, **kwargs):
        snap = create_snapshot(
            paths=paths,
            source_commit="deadbeef",
            product_version="1.0.1",
            created_at_utc="2026-07-12T00:00:00Z",
        )
        packages = root / "packages" / "linux"
        evidence = root / "platforms" / "linux" / "package_manifest.json"
        with mock.patch(
            "releng.common.manifests.platform_manifest_path",
            return_value=evidence,
        ), mock.patch(
            "releng.common.lifecycle.platform_manifest_path",
            return_value=evidence,
        ):
            result = build_linux_appimage(
                snap.snapshot_id,
                snapshot_manifest_path=snap.manifest_path,
                output_dir=packages,
                build_fn=_fake_appimage_build,
                **kwargs,
            )
        return snap, result

    def test_successful_appimage_creation(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            paths = _build_tree(root, linux_shell=True)
            before_artifacts = tree_fingerprint(root / "dist" / "artifacts")
            before_rb = tree_fingerprint(root / "dist" / "runtime_bundle")
            before_cert = tree_fingerprint(root / "dist" / "runtime_certification")

            snap, result = self._package(root, paths)

            self.assertEqual(result.package_path.name, package_filename("1.0.1"))
            self.assertTrue(result.package_path.is_file())
            self.assertTrue(result.manifest_path.is_file())

            raw = json.loads(result.manifest_path.read_text(encoding="utf-8"))
            self.assertEqual(raw["schema"], "orae.platform_package_manifest/v1")
            self.assertEqual(raw["platform"], "linux")
            self.assertEqual(raw["derived_from_snapshot_id"], snap.snapshot_id)
            self.assertEqual(raw["package_sha256"], sha256_file(result.package_path))
            self.assertEqual(raw["builder"]["module"], "releng.linux.appimage")

            self.assertEqual(before_artifacts, tree_fingerprint(root / "dist" / "artifacts"))
            self.assertEqual(before_rb, tree_fingerprint(root / "dist" / "runtime_bundle"))
            self.assertEqual(
                before_cert,
                tree_fingerprint(root / "dist" / "runtime_certification"),
            )

    def test_windows_shell_hits_platform_capability_gate(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            paths = _build_tree(root, linux_shell=False)
            snap = create_snapshot(
                paths=paths,
                source_commit="deadbeef",
                product_version="1.0.1",
            )
            # Snapshot itself is valid (certified artifacts + PASS cert).
            from releng.common.snapshot import load_snapshot

            view = load_snapshot(snap.snapshot_id, manifest_path=snap.manifest_path)
            with self.assertRaises(PlatformCapabilityError) as gate:
                require_linux_desktop_shell(view)
            self.assertIn("cannot currently produce a Linux GUI package", str(gate.exception))

            packages = root / "packages" / "linux"
            evidence = root / "platforms" / "linux" / "package_manifest.json"
            with mock.patch(
                "releng.common.manifests.platform_manifest_path",
                return_value=evidence,
            ), mock.patch(
                "releng.common.lifecycle.platform_manifest_path",
                return_value=evidence,
            ):
                with self.assertRaises(PlatformCapabilityError):
                    build_linux_appimage(
                        snap.snapshot_id,
                        snapshot_manifest_path=snap.manifest_path,
                        output_dir=packages,
                        build_fn=_fake_appimage_build,
                    )

    def test_missing_desktop_shell_capability_gate(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            paths = _build_tree(root, linux_shell=True)
            paths.desktop_exe.unlink()
            snap = create_snapshot(
                paths=paths,
                source_commit="deadbeef",
                product_version="1.0.1",
            )
            self.assertNotIn("desktop_shell", snap.manifest["core_artifacts"])
            packages = root / "packages" / "linux"
            evidence = root / "platforms" / "linux" / "package_manifest.json"
            with mock.patch(
                "releng.common.manifests.platform_manifest_path",
                return_value=evidence,
            ), mock.patch(
                "releng.common.lifecycle.platform_manifest_path",
                return_value=evidence,
            ):
                with self.assertRaises(PlatformCapabilityError) as ctx:
                    build_linux_appimage(
                        snap.snapshot_id,
                        snapshot_manifest_path=snap.manifest_path,
                        output_dir=packages,
                        build_fn=_fake_appimage_build,
                    )
            self.assertIn("Missing platform_artifacts.linux.desktop_shell", str(ctx.exception))

    def test_tampered_artifact_fails_packaging_gate(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            paths = _build_tree(root, linux_shell=True)
            snap = create_snapshot(
                paths=paths,
                source_commit="deadbeef",
                product_version="1.0.1",
            )
            paths.wasm_engine.write_bytes(b"tampered")
            packages = root / "packages" / "linux"
            evidence = root / "platforms" / "linux" / "package_manifest.json"
            with mock.patch(
                "releng.common.manifests.platform_manifest_path",
                return_value=evidence,
            ), mock.patch(
                "releng.common.lifecycle.platform_manifest_path",
                return_value=evidence,
            ):
                with self.assertRaises(PackagingGateError):
                    build_linux_appimage(
                        snap.snapshot_id,
                        snapshot_manifest_path=snap.manifest_path,
                        output_dir=packages,
                        build_fn=_fake_appimage_build,
                    )

    def test_invalid_snapshot_fails(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            packages = root / "packages" / "linux"
            evidence = root / "platforms" / "linux" / "package_manifest.json"
            with mock.patch(
                "releng.common.manifests.platform_manifest_path",
                return_value=evidence,
            ), mock.patch(
                "releng.common.lifecycle.platform_manifest_path",
                return_value=evidence,
            ):
                with self.assertRaises(PackagingGateError):
                    build_linux_appimage(
                        "missing",
                        snapshot_manifest_path=root / "nope.json",
                        output_dir=packages,
                        build_fn=_fake_appimage_build,
                    )

    def test_output_collision_fails_without_force(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            paths = _build_tree(root, linux_shell=True)
            self._package(root, paths)
            with self.assertRaises(LinuxAppImageError) as ctx:
                self._package(root, paths)
            self.assertIn("already exists", str(ctx.exception))


if __name__ == "__main__":
    unittest.main()
