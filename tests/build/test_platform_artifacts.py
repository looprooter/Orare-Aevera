"""BUILD_GRAPH Phase B — platform artifact emission + snapshot compatibility."""

from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from buildlib.hash_utils import sha256_file
from buildlib.platform_artifacts import (
    ROLE_LINUX_DESKTOP_SHELL,
    ROLE_MACOS_APPLICATION_BUNDLE,
    ROLE_WINDOWS_DESKTOP_SHELL,
    emit_desktop_platform_artifacts,
    emit_linux_desktop_shell,
    emit_macos_application_bundle,
    emit_windows_desktop_shell,
)
from releng.common.snapshot import (
    SnapshotError,
    get_platform_artifact,
    load_snapshot,
    resolve_linux_desktop_shell_ref,
    resolve_macos_application_bundle,
    resolve_windows_desktop_shell,
)
from releng.linux.capability import PlatformCapabilityError, require_linux_desktop_shell
from releng.snapshot.create import SnapshotterPaths, create_snapshot


def _elf() -> bytes:
    return b"\x7fELF" + b"\x00" * 60


def _pe() -> bytes:
    return b"MZ" + b"\x00" * 64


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
    (artifacts / "desktop" / "release.lock.json").write_text(
        json.dumps({"release_id": "abc"}),
        encoding="utf-8",
    )
    pe = desktop / "OraeAevara.exe"
    pe.write_bytes(_pe())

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


class PlatformArtifactEmissionTests(unittest.TestCase):
    def test_windows_migration_preserves_hash(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            paths = _science_tree(root)
            before = sha256_file(paths.desktop_exe)
            before_rb = sha256_file(paths.runtime_bundle_manifest)
            before_wasm = sha256_file(paths.wasm_engine)

            record = emit_windows_desktop_shell(root=root)
            self.assertIsNotNone(record)
            assert record is not None
            self.assertEqual(record.role, ROLE_WINDOWS_DESKTOP_SHELL)
            self.assertEqual(record.sha256, before)
            self.assertEqual(sha256_file(paths.desktop_exe), before)
            platform_exe = (
                root
                / "dist"
                / "artifacts"
                / "platforms"
                / "windows"
                / "desktop_shell"
                / "OraeAevara.exe"
            )
            self.assertTrue(platform_exe.is_file())
            self.assertEqual(sha256_file(platform_exe), before)
            self.assertEqual(sha256_file(paths.runtime_bundle_manifest), before_rb)
            self.assertEqual(sha256_file(paths.wasm_engine), before_wasm)

    def test_linux_and_macos_emission(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            _science_tree(root)
            linux_src = root / "linux-src"
            linux_src.write_bytes(_elf())
            mac_src = root / "mac-src"
            mac_src.write_bytes(b"\xcf\xfa\xed\xfe" + b"\x00" * 32)

            linux = emit_linux_desktop_shell(root=root, source=linux_src)
            macos = emit_macos_application_bundle(root=root, source=mac_src)
            self.assertIsNotNone(linux)
            self.assertIsNotNone(macos)
            assert linux is not None and macos is not None
            self.assertEqual(linux.role, ROLE_LINUX_DESKTOP_SHELL)
            self.assertEqual(macos.role, ROLE_MACOS_APPLICATION_BUNDLE)
            self.assertTrue(
                (root / "dist/artifacts/platforms/linux/desktop_shell/OraeAevara").is_file()
            )
            self.assertTrue(
                (
                    root
                    / "dist/artifacts/platforms/macos/application_bundle/OraeAevara.app"
                    / "Contents"
                    / "MacOS"
                    / "OraeAevara"
                ).is_file()
            )
            self.assertTrue(
                (
                    root
                    / "dist/artifacts/platforms/macos/application_bundle/bundle_manifest.json"
                ).is_file()
            )

    def test_emit_all_three(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            _science_tree(root)
            result = emit_desktop_platform_artifacts(
                root=root,
                linux_source=root / "noop",  # missing → skip
            )
            # Create sources then emit
            linux_src = root / "L"
            linux_src.write_bytes(_elf())
            mac_src = root / "M"
            mac_src.write_bytes(b"\xcf\xfa\xed\xfe" + b"\x00" * 8)
            result = emit_desktop_platform_artifacts(
                root=root,
                linux_source=linux_src,
                macos_source=mac_src,
                require_windows=True,
            )
            self.assertIn(ROLE_WINDOWS_DESKTOP_SHELL, result.records)
            self.assertIn(ROLE_LINUX_DESKTOP_SHELL, result.records)
            self.assertIn(ROLE_MACOS_APPLICATION_BUNDLE, result.records)
            self.assertTrue(result.index_path.is_file())


class SnapshotPlatformArtifactTests(unittest.TestCase):
    def test_snapshot_contains_all_three_platforms(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            paths = _science_tree(root)
            linux_src = root / "L"
            linux_src.write_bytes(_elf())
            mac_src = root / "M"
            mac_src.write_bytes(b"\xcf\xfa\xed\xfe" + b"\x00" * 8)
            emit_desktop_platform_artifacts(
                root=root,
                linux_source=linux_src,
                macos_source=mac_src,
                require_windows=True,
            )

            snap = create_snapshot(
                paths=paths,
                source_commit="deadbeef",
                product_version="1.0.1",
                created_at_utc="2026-07-13T00:00:00Z",
            )
            view = load_snapshot(
                snap.snapshot_id,
                manifest_path=snap.manifest_path,
            )
            self.assertIn("windows", view.platform_artifacts)
            self.assertIn("linux", view.platform_artifacts)
            self.assertIn("macos", view.platform_artifacts)
            self.assertIsNotNone(resolve_windows_desktop_shell(view))
            self.assertIsNotNone(resolve_linux_desktop_shell_ref(view))
            self.assertIsNotNone(resolve_macos_application_bundle(view))
            linux_ref = get_platform_artifact(view, "linux", "desktop_shell")
            self.assertIsNotNone(linux_ref)
            assert linux_ref is not None
            self.assertEqual(linux_ref.platform, "linux")

    def test_legacy_desktop_shell_maps_to_windows(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            paths = _science_tree(root)
            snap = create_snapshot(
                paths=paths,
                source_commit="deadbeef",
                product_version="1.0.1",
            )
            # Even without platforms/ tree emission, legacy exe is windows.
            view = load_snapshot(snap.snapshot_id, manifest_path=snap.manifest_path)
            win = resolve_windows_desktop_shell(view)
            self.assertIsNotNone(win)
            self.assertIsNone(resolve_linux_desktop_shell_ref(view))
            with self.assertRaises(PlatformCapabilityError):
                require_linux_desktop_shell(view)

    def test_conflict_flat_vs_nested_fails_closed(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            paths = _science_tree(root)
            emit_windows_desktop_shell(root=root)
            snap = create_snapshot(
                paths=paths,
                source_commit="deadbeef",
                product_version="1.0.1",
            )
            raw = json.loads(snap.manifest_path.read_text(encoding="utf-8"))
            raw["core_artifacts"]["desktop_shell"]["sha256"] = "ab" * 32
            snap.manifest_path.write_text(
                json.dumps(raw, indent=2) + "\n", encoding="utf-8"
            )
            with self.assertRaises(SnapshotError) as ctx:
                load_snapshot(snap.snapshot_id, manifest_path=snap.manifest_path)
            self.assertIn("disagree", str(ctx.exception))

    def test_windows_cannot_satisfy_linux_gate(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            paths = _science_tree(root)
            emit_windows_desktop_shell(root=root)
            snap = create_snapshot(
                paths=paths,
                source_commit="deadbeef",
                product_version="1.0.1",
            )
            view = load_snapshot(snap.snapshot_id, manifest_path=snap.manifest_path)
            with self.assertRaises(PlatformCapabilityError) as ctx:
                require_linux_desktop_shell(view)
            self.assertIn("linux.desktop_shell", str(ctx.exception))


if __name__ == "__main__":
    unittest.main()
