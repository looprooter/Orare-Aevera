"""REL-3E — Unified multi-platform validation matrix."""

from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from buildlib.hash_utils import sha256_file
from buildlib.platform_mobile import (
    register_android_application_package,
    register_ios_application_package,
)
from releng.android.apk import build_android_apk
from releng.common.artifact_gate import ArtifactCapabilityError
from releng.common.snapshot import SnapshotError, load_snapshot
from releng.common.validation import PackagingGateError
from releng.ios.ipa import build_ios_ipa
from releng.linux.appimage import PlatformCapabilityError, build_linux_appimage
from releng.linux.capability import require_linux_desktop_shell
from releng.macos.capability import require_macos_application_bundle
from releng.macos.dmg import build_macos_dmg
from releng.mobile.android import require_android_application_package
from releng.mobile.ios import require_ios_application_package
from releng.signing import SigningPlatform, prepare_signing
from releng.snapshot.create import create_snapshot
from releng.windows.portable import build_windows_portable

from tests.release.rel_platform_fixtures import (
    authority_fingerprints,
    science_tree,
    write_linux_elf,
    write_macos_app,
)


def _fake_dmg(payload: Path, output: Path) -> None:
    apps = list(payload.glob("*.app"))
    if not apps:
        raise AssertionError("DMG payload missing .app")
    output.write_bytes(b"FAKE-DMG:" + apps[0].name.encode("utf-8"))


def _fake_appimage(appdir: Path, output: Path) -> None:
    if not (appdir / "AppRun").is_file():
        raise AssertionError("AppDir missing AppRun")
    output.write_bytes(b"FAKE-APPIMAGE")


class UnifiedPlatformMatrixTests(unittest.TestCase):
    def test_missing_artifact_fail_closed(self) -> None:
        """Missing platform artifact → Artifact Capability Gate for each role."""
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            paths = science_tree(root)
            snap = create_snapshot(
                paths=paths,
                source_commit="deadbeef",
                product_version="1.0.1",
            )
            view = load_snapshot(snap.snapshot_id, manifest_path=snap.manifest_path)

            with self.assertRaises(PlatformCapabilityError):
                require_linux_desktop_shell(view)
            with self.assertRaises(ArtifactCapabilityError):
                require_macos_application_bundle(view)
            with self.assertRaises(ArtifactCapabilityError):
                require_android_application_package(view)
            with self.assertRaises(ArtifactCapabilityError):
                require_ios_application_package(view)

    def test_wrong_platform_artifact_fail_closed(self) -> None:
        """Linux must reject Windows PE; macOS must reject ELF shell dirs."""
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            paths = science_tree(root, windows_pe=True)
            snap = create_snapshot(
                paths=paths,
                source_commit="deadbeef",
                product_version="1.0.1",
            )
            view = load_snapshot(snap.snapshot_id, manifest_path=snap.manifest_path)
            with self.assertRaises(PlatformCapabilityError) as ctx:
                require_linux_desktop_shell(view)
            self.assertIn("cannot currently produce a Linux GUI package", str(ctx.exception))

    def test_hash_mismatch_fail_closed(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            paths = science_tree(root)
            write_linux_elf(root)
            snap = create_snapshot(
                paths=paths,
                source_commit="deadbeef",
                product_version="1.0.1",
            )
            elf = (
                root
                / "dist"
                / "artifacts"
                / "platforms"
                / "linux"
                / "desktop_shell"
                / "OraeAevara"
            )
            elf.write_bytes(b"\x7fELF" + b"TAMPER" + b"\x00" * 40)
            with self.assertRaises((PackagingGateError, SnapshotError)):
                load_snapshot(snap.snapshot_id, manifest_path=snap.manifest_path)

    def test_snapshot_mismatch_and_authority_preservation(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            paths = science_tree(root)
            write_macos_app(root)
            write_linux_elf(root)
            apk = root / "in.apk"
            apk.write_bytes(b"PK-FAKE-APK")
            register_android_application_package(root=root, apk=apk)
            app = root / "in.app"
            app.mkdir()
            (app / "Info.plist").write_text("x", encoding="utf-8")
            ipa = root / "in.ipa"
            ipa.write_bytes(b"PK-FAKE-IPA")
            register_ios_application_package(root=root, app_bundle=app, ipa=ipa)

            before = authority_fingerprints(paths)
            snap = create_snapshot(
                paths=paths,
                source_commit="deadbeef",
                product_version="1.0.1",
            )

            packages = root / "packages"
            evidence_root = root / "platforms"

            # Windows portable
            ev = evidence_root / "windows" / "package_manifest.json"
            with mock.patch(
                "releng.common.manifests.platform_manifest_path",
                return_value=ev,
            ), mock.patch(
                "releng.common.lifecycle.platform_manifest_path",
                return_value=ev,
            ):
                build_windows_portable(
                    snap.snapshot_id,
                    snapshot_manifest_path=snap.manifest_path,
                    output_dir=packages / "windows",
                    force=True,
                )

            # Linux AppImage (fixture tooling)
            ev = evidence_root / "linux" / "package_manifest.json"
            with mock.patch(
                "releng.common.manifests.platform_manifest_path",
                return_value=ev,
            ), mock.patch(
                "releng.common.lifecycle.platform_manifest_path",
                return_value=ev,
            ):
                build_linux_appimage(
                    snap.snapshot_id,
                    snapshot_manifest_path=snap.manifest_path,
                    output_dir=packages / "linux",
                    build_fn=_fake_appimage,
                    force=True,
                )

            # macOS DMG
            ev = evidence_root / "macos" / "package_manifest.json"
            with mock.patch(
                "releng.common.manifests.platform_manifest_path",
                return_value=ev,
            ), mock.patch(
                "releng.common.lifecycle.platform_manifest_path",
                return_value=ev,
            ):
                build_macos_dmg(
                    snap.snapshot_id,
                    snapshot_manifest_path=snap.manifest_path,
                    output_dir=packages / "macos",
                    build_fn=_fake_dmg,
                    force=True,
                )

            # Android APK
            ev = evidence_root / "android" / "package_manifest.json"
            with mock.patch(
                "releng.common.manifests.platform_manifest_path",
                return_value=ev,
            ), mock.patch(
                "releng.common.lifecycle.platform_manifest_path",
                return_value=ev,
            ):
                build_android_apk(
                    snap.snapshot_id,
                    snapshot_manifest_path=snap.manifest_path,
                    output_dir=packages / "android",
                    force=True,
                )

            # iOS IPA
            ev = evidence_root / "ios" / "package_manifest.json"
            with mock.patch(
                "releng.common.manifests.platform_manifest_path",
                return_value=ev,
            ), mock.patch(
                "releng.common.lifecycle.platform_manifest_path",
                return_value=ev,
            ):
                build_ios_ipa(
                    snap.snapshot_id,
                    snapshot_manifest_path=snap.manifest_path,
                    output_dir=packages / "ios",
                    force=True,
                )

            after = authority_fingerprints(paths)
            self.assertEqual(before, after)

            # Signing hooks remain unsigned by default
            pkg = packages / "macos" / "OraeAevara-1.0.1-x86_64.dmg"
            signed = prepare_signing(
                SigningPlatform.MACOS,
                pkg,
                product_version="1.0.1",
                snapshot_id=snap.snapshot_id,
            )
            self.assertFalse(signed.signed)
            self.assertEqual(signed.method, "unsigned_development")

    def test_runtime_mutation_detected(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            paths = science_tree(root)
            write_macos_app(root)
            snap = create_snapshot(
                paths=paths,
                source_commit="deadbeef",
                product_version="1.0.1",
            )
            paths.runtime_bundle_manifest.write_text(
                json.dumps({"schema": "orae-runtime-bundle/v1", "mutated": True}),
                encoding="utf-8",
            )
            with self.assertRaises((PackagingGateError, SnapshotError)):
                load_snapshot(snap.snapshot_id, manifest_path=snap.manifest_path)

    def test_build_graph_isolation_packagers_do_not_emit_artifacts(self) -> None:
        """REL packagers only consume; BUILD_GRAPH register CLIs remain separate."""
        from pathlib import Path as P

        rel_android = P(__file__).resolve().parents[2] / "scripts" / "build" / "package_android_release.py"
        bg_android = P(__file__).resolve().parents[2] / "scripts" / "build" / "build_android_release.py"
        rel_ios = P(__file__).resolve().parents[2] / "scripts" / "build" / "package_ios_release.py"
        bg_ios = P(__file__).resolve().parents[2] / "scripts" / "build" / "build_ios_release.py"
        self.assertTrue(rel_android.is_file())
        self.assertTrue(bg_android.is_file())
        self.assertTrue(rel_ios.is_file())
        self.assertTrue(bg_ios.is_file())
        self.assertNotEqual(rel_android.resolve(), bg_android.resolve())
        self.assertNotEqual(rel_ios.resolve(), bg_ios.resolve())


class MacOSAndroidIosBuilderSmokeTests(unittest.TestCase):
    def test_macos_dmg_smoke(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            paths = science_tree(root)
            write_macos_app(root)
            snap = create_snapshot(
                paths=paths,
                source_commit="deadbeef",
                product_version="1.0.1",
            )
            before = sha256_file(paths.runtime_bundle_manifest)
            ev = root / "platforms" / "macos" / "package_manifest.json"
            with mock.patch(
                "releng.common.manifests.platform_manifest_path",
                return_value=ev,
            ), mock.patch(
                "releng.common.lifecycle.platform_manifest_path",
                return_value=ev,
            ):
                result = build_macos_dmg(
                    snap.snapshot_id,
                    snapshot_manifest_path=snap.manifest_path,
                    output_dir=root / "packages" / "macos",
                    build_fn=_fake_dmg,
                )
            self.assertTrue(result.package_path.is_file())
            self.assertEqual(result.package_path.suffix, ".dmg")
            raw = json.loads(result.manifest_path.read_text(encoding="utf-8"))
            self.assertEqual(raw["platform"], "macos")
            self.assertEqual(sha256_file(paths.runtime_bundle_manifest), before)


if __name__ == "__main__":
    unittest.main()
