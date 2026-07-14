"""Phase D — unified native platform artifact + REL packaging matrix."""

from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from buildlib.hash_utils import sha256_file
from buildlib.platform_artifacts import (
    emit_linux_desktop_shell,
    emit_macos_application_bundle,
    emit_platform_artifacts,
    emit_windows_desktop_shell,
    require_runtime_bundle_binding,
    runtime_bundle_digest,
)
from buildlib.platform_mobile import (
    register_android_application_package,
    register_ios_application_package,
)
from buildlib.platform_native import (
    host_require_flags,
    phase_d_status_table,
    produce_native_platform_artifacts,
)
from releng.android.apk import build_android_aab, build_android_apk
from releng.common.artifact_gate import ArtifactCapabilityError
from releng.common.snapshot import (
    SnapshotError,
    get_platform_artifact,
    load_snapshot,
    resolve_android_application_package,
    resolve_ios_application_package,
    resolve_linux_desktop_shell_ref,
    resolve_macos_application_bundle,
    resolve_windows_desktop_shell,
)
from releng.common.validation import PackagingGateError
from releng.ios.ipa import build_ios_ipa
from releng.linux.appimage import build_linux_appimage
from releng.linux.capability import PlatformCapabilityError, require_linux_desktop_shell
from releng.macos.capability import require_macos_application_bundle
from releng.macos.dmg import build_macos_dmg
from releng.mobile.android import require_android_application_package
from releng.mobile.ios import require_ios_application_package
from releng.snapshot.create import SnapshotterPaths, create_snapshot
from releng.windows.portable import build_windows_portable


def _elf() -> bytes:
    return b"\x7fELF" + b"\x00" * 60


def _pe() -> bytes:
    return b"MZ" + b"\x00" * 64


def _macho() -> bytes:
    return b"\xcf\xfa\xed\xfe" + b"\x00" * 32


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
    (wasm / "engine.wasm").write_bytes(b"wasm-engine-phase-d")
    (pyodide / "cosmology_bundle.zip").write_bytes(b"cosmo-phase-d")
    (pyodide / ".orae-cosmology-bundle-provenance.json").write_text(
        json.dumps({"schema": "orae-cosmology-bundle-provenance/v1", "lineage": "d"}),
        encoding="utf-8",
    )
    (unified / "uaec_manifest.json").write_text(
        json.dumps({"schema": "uaec/v1", "phase": "D"}), encoding="utf-8"
    )
    (rb / "manifest.json").write_text(
        json.dumps({"schema": "orae-runtime-bundle/v1", "phase": "D"}),
        encoding="utf-8",
    )
    (cert_dir / "runtime_certification.json").write_text(
        json.dumps({"status": "PASS", "runtime_version": "1.0"}), encoding="utf-8"
    )
    (frontend / ".orae-frontend-provenance.json").write_text(
        json.dumps({"schema": "orae-frontend-provenance/v1"}), encoding="utf-8"
    )
    pe = desktop / "OraeAevara.exe"
    pe.write_bytes(_pe())
    (artifacts / "desktop" / "release.lock.json").write_text(
        json.dumps({"release_id": "phase-d"}), encoding="utf-8"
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


def _emit_all_five(root: Path) -> dict[str, str]:
    """Emit all five platform roles from synthetic native fixtures (offline Phase D)."""
    before = {
        "runtime": runtime_bundle_digest(root=root),
        "calendar": sha256_file(root / "dist/artifacts/wasm/engine.wasm"),
        "cosmology": sha256_file(root / "dist/artifacts/pyodide/cosmology_bundle.zip"),
        "uaec": sha256_file(root / "dist/artifacts/unified/uaec_manifest.json"),
    }

    emit_windows_desktop_shell(root=root)
    linux_src = root / "fixture-linux"
    linux_src.write_bytes(_elf())
    emit_linux_desktop_shell(root=root, source=linux_src, require=True)
    mac_bin = root / "fixture-macos"
    mac_bin.write_bytes(_macho())
    emit_macos_application_bundle(root=root, source=mac_bin, require=True)

    apk = root / "fixture.apk"
    apk.write_bytes(b"PK\x03\x04FAKE-APK-PHASE-D")
    aab = root / "fixture.aab"
    aab.write_bytes(b"PK\x03\x04FAKE-AAB-PHASE-D")
    register_android_application_package(root=root, apk=apk, aab=aab)

    app = root / "fixture.app"
    (app / "Contents" / "MacOS").mkdir(parents=True)
    (app / "Contents" / "MacOS" / "OraeAevara").write_bytes(_macho())
    (app / "Contents" / "Info.plist").write_text("<plist/>", encoding="utf-8")
    ipa = root / "fixture.ipa"
    ipa.write_bytes(b"PK\x03\x04FAKE-IPA-PHASE-D")
    register_ios_application_package(root=root, app_bundle=app, ipa=ipa)

    ios_pkg = (
        root
        / "dist"
        / "artifacts"
        / "platforms"
        / "ios"
        / "application_package"
    )
    emit_platform_artifacts(
        root=root,
        linux_source=linux_src,
        macos_source=mac_bin,
        android_apk=apk,
        android_aab=aab,
        ios_app=ios_pkg / "OraeAevara.app",
        ios_ipa=ios_pkg / "OraeAevara.ipa",
        require_windows=True,
        require_linux=True,
        require_macos=True,
        require_android=True,
        require_ios=True,
    )

    after = {
        "runtime": runtime_bundle_digest(root=root),
        "calendar": sha256_file(root / "dist/artifacts/wasm/engine.wasm"),
        "cosmology": sha256_file(root / "dist/artifacts/pyodide/cosmology_bundle.zip"),
        "uaec": sha256_file(root / "dist/artifacts/unified/uaec_manifest.json"),
    }
    assert before == after, f"science mutated during emit: {before} vs {after}"
    return before


def _fake_appimage(appdir: Path, output: Path) -> None:
    output.write_bytes(b"FAKE-APPIMAGE")


def _fake_dmg(payload: Path, output: Path) -> None:
    output.write_bytes(b"FAKE-DMG")


def _patch_evidence(evidence: Path):
    return (
        mock.patch(
            "releng.common.manifests.platform_manifest_path",
            return_value=evidence,
        ),
        mock.patch(
            "releng.common.lifecycle.platform_manifest_path",
            return_value=evidence,
        ),
    )


class PhaseDHostGatingTests(unittest.TestCase):
    def test_host_require_flags_are_exclusive(self) -> None:
        flags = host_require_flags()
        requires = [flags.require_windows, flags.require_linux, flags.require_macos]
        self.assertEqual(sum(1 for x in requires if x), 1)


class PhaseDArtifactExistenceTests(unittest.TestCase):
    def test_all_five_roles_resolve_and_bind_runtime(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            paths = _science_tree(root)
            science = _emit_all_five(root)
            status = phase_d_status_table(root=root)
            present = {row["platform"]: row["present"] for row in status}
            self.assertTrue(all(present.values()), present)

            snap = create_snapshot(
                paths=paths,
                source_commit="phase-d",
                product_version="1.0.1",
            )
            view = load_snapshot(snap.snapshot_id, manifest_path=snap.manifest_path)

            win = resolve_windows_desktop_shell(view)
            linux = resolve_linux_desktop_shell_ref(view)
            mac = resolve_macos_application_bundle(view)
            android = resolve_android_application_package(view)
            ios = resolve_ios_application_package(view)
            self.assertIsNotNone(win)
            self.assertIsNotNone(linux)
            self.assertIsNotNone(mac)
            self.assertIsNotNone(android)
            self.assertIsNotNone(ios)

            # Binding recorded on emitted / registered entries
            index = json.loads(
                (
                    root / "dist/artifacts/platforms/platform_artifact_index.json"
                ).read_text(encoding="utf-8")
            )
            for role, entry in index["artifacts"].items():
                self.assertEqual(
                    str(entry.get("runtime_bundle_sha256") or "").lower(),
                    science["runtime"].lower(),
                    msg=f"RB binding mismatch for {role}",
                )
                require_runtime_bundle_binding(entry, root=root)

            # Same science identity everywhere
            self.assertEqual(science["runtime"], runtime_bundle_digest(root=root))
            self.assertEqual(
                science["calendar"], sha256_file(paths.wasm_engine)
            )
            self.assertEqual(
                science["cosmology"], sha256_file(paths.cosmology_bundle)
            )
            self.assertEqual(science["uaec"], sha256_file(paths.uaec_manifest))


class PhaseDMismatchTests(unittest.TestCase):
    def test_platform_mismatch_fail_closed(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            paths = _science_tree(root)
            # Windows only — no Linux ELF
            emit_windows_desktop_shell(root=root)
            snap = create_snapshot(
                paths=paths, source_commit="x", product_version="1.0.1"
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

    def test_digest_tamper_fail_closed(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            paths = _science_tree(root)
            _emit_all_five(root)
            snap = create_snapshot(
                paths=paths, source_commit="x", product_version="1.0.1"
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
            elf.write_bytes(_elf() + b"TAMPER")
            with self.assertRaises((SnapshotError, PackagingGateError)):
                load_snapshot(snap.snapshot_id, manifest_path=snap.manifest_path)


class PhaseDPackagingCertificationTests(unittest.TestCase):
    def test_rel_packages_all_five_without_science_mutation(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            paths = _science_tree(root)
            before = _emit_all_five(root)
            snap = create_snapshot(
                paths=paths, source_commit="phase-d", product_version="1.0.1"
            )
            packages = root / "packages"
            evidence = root / "platforms"

            # Windows
            ev = evidence / "windows" / "package_manifest.json"
            with _patch_evidence(ev)[0], _patch_evidence(ev)[1]:
                build_windows_portable(
                    snap.snapshot_id,
                    snapshot_manifest_path=snap.manifest_path,
                    output_dir=packages / "windows",
                    force=True,
                )

            # Linux
            ev = evidence / "linux" / "package_manifest.json"
            with _patch_evidence(ev)[0], _patch_evidence(ev)[1]:
                build_linux_appimage(
                    snap.snapshot_id,
                    snapshot_manifest_path=snap.manifest_path,
                    output_dir=packages / "linux",
                    build_fn=_fake_appimage,
                    force=True,
                )

            # macOS
            ev = evidence / "macos" / "package_manifest.json"
            with _patch_evidence(ev)[0], _patch_evidence(ev)[1]:
                build_macos_dmg(
                    snap.snapshot_id,
                    snapshot_manifest_path=snap.manifest_path,
                    output_dir=packages / "macos",
                    build_fn=_fake_dmg,
                    force=True,
                )

            # Android APK + AAB
            ev = evidence / "android" / "package_manifest.json"
            with _patch_evidence(ev)[0], _patch_evidence(ev)[1]:
                build_android_apk(
                    snap.snapshot_id,
                    snapshot_manifest_path=snap.manifest_path,
                    output_dir=packages / "android",
                    force=True,
                )
            with _patch_evidence(ev)[0], _patch_evidence(ev)[1]:
                build_android_aab(
                    snap.snapshot_id,
                    snapshot_manifest_path=snap.manifest_path,
                    output_dir=packages / "android",
                    force=True,
                )

            # iOS
            ev = evidence / "ios" / "package_manifest.json"
            with _patch_evidence(ev)[0], _patch_evidence(ev)[1]:
                build_ios_ipa(
                    snap.snapshot_id,
                    snapshot_manifest_path=snap.manifest_path,
                    output_dir=packages / "ios",
                    force=True,
                )

            after = {
                "runtime": runtime_bundle_digest(root=root),
                "calendar": sha256_file(paths.wasm_engine),
                "cosmology": sha256_file(paths.cosmology_bundle),
                "uaec": sha256_file(paths.uaec_manifest),
            }
            self.assertEqual(before, after)

            # Snapshot still pins platform_artifacts
            view = load_snapshot(snap.snapshot_id, manifest_path=snap.manifest_path)
            self.assertIsNotNone(get_platform_artifact(view, "windows", "desktop_shell"))
            self.assertIsNotNone(get_platform_artifact(view, "linux", "desktop_shell"))
            self.assertIsNotNone(
                get_platform_artifact(view, "macos", "application_bundle")
            )
            self.assertIsNotNone(
                get_platform_artifact(view, "android", "application_package")
            )
            self.assertIsNotNone(
                get_platform_artifact(view, "ios", "application_package")
            )


class PhaseDProduceWithoutCompileTests(unittest.TestCase):
    def test_produce_from_injected_sources_preserves_rb(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            paths = _science_tree(root)
            before = runtime_bundle_digest(root=root)
            linux_src = root / "L"
            linux_src.write_bytes(_elf())
            mac_src = root / "M"
            mac_src.write_bytes(_macho())
            apk = root / "a.apk"
            apk.write_bytes(b"APK")

            # Non-live root: compile skipped; emit from injected sources.
            # Host may require windows — PE exists in science tree.
            result = produce_native_platform_artifacts(
                root=root,
                compile_host_desktop=False,
                linux_source=linux_src,
                macos_source=mac_src,
                android_apk=apk,
            )
            self.assertEqual(result.runtime_bundle_sha256, before)
            self.assertEqual(sha256_file(paths.runtime_bundle_manifest), before)
            self.assertIn("windows.desktop_shell", result.roles)
            self.assertIn("linux.desktop_shell", result.roles)


if __name__ == "__main__":
    unittest.main()
