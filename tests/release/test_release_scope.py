"""PUB-2.1 — release scope profiles (Windows-only vs all-platforms)."""

from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from releng.common.hashing import sha256_file
from releng.common.release_scope import (
    artifact_role_in_scope,
    parse_release_scope,
    release_scope,
)
from releng.common.snapshot import SnapshotError, load_snapshot
from releng.release_candidate import assemble_release_candidate
from releng.snapshot.create import SnapshotterPaths, create_snapshot


def _science_tree(root: Path) -> SnapshotterPaths:
    artifacts = root / "dist" / "artifacts"
    wasm = artifacts / "wasm"
    pyodide = artifacts / "pyodide"
    unified = artifacts / "unified"
    frontend = artifacts / "frontend"
    desktop = artifacts / "desktop" / "tauri"
    platforms = artifacts / "platforms"
    rb = root / "dist" / "runtime_bundle"
    cert_dir = root / "dist" / "runtime_certification"
    for d in (wasm, pyodide, unified, frontend, desktop, rb, cert_dir):
        d.mkdir(parents=True, exist_ok=True)

    (wasm / "engine.wasm").write_bytes(b"wasm-scope")
    (pyodide / "cosmology_bundle.zip").write_bytes(b"cosmo-scope")
    (pyodide / ".orae-cosmology-bundle-provenance.json").write_text(
        json.dumps({"schema": "orae-cosmology-bundle-provenance/v1", "lineage": "scope"}),
        encoding="utf-8",
    )
    (unified / "uaec_manifest.json").write_text(
        json.dumps({"schema": "uaec/v1"}), encoding="utf-8"
    )
    (rb / "manifest.json").write_text(
        json.dumps({"schema": "orae-runtime-bundle/v1", "phase": "scope"}),
        encoding="utf-8",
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
        json.dumps({"release_id": "scope"}), encoding="utf-8"
    )

    # Windows + Android platform artifacts (optional entries in snapshotter may vary;
    # inject via manifest patch after create).
    win_dir = platforms / "windows" / "desktop_shell"
    win_dir.mkdir(parents=True, exist_ok=True)
    win_exe = win_dir / "OraeAevara.exe"
    win_exe.write_bytes(pe.read_bytes())

    and_dir = platforms / "android" / "application_package"
    and_dir.mkdir(parents=True, exist_ok=True)
    apk = and_dir / "OraeAevara.apk"
    apk.write_bytes(b"APK-SCOPE-V1")
    and_manifest = and_dir / "bundle_manifest.json"
    and_manifest.write_text(
        json.dumps({"schema": "android-bundle/v1", "apk": "OraeAevara.apk"}),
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
        desktop_dir=artifacts / "desktop",
        desktop_exe=pe,
        release_lock=artifacts / "desktop" / "release.lock.json",
        ter_path=root / "missing-ter.json",
        runtime_certification=cert_dir / "runtime_certification.json",
        snapshots_root=root / "dist" / "release" / "snapshots",
    )


def _inject_platform_artifacts(manifest_path: Path, root: Path) -> None:
    raw = json.loads(manifest_path.read_text(encoding="utf-8"))
    win_exe = (
        root
        / "dist"
        / "artifacts"
        / "platforms"
        / "windows"
        / "desktop_shell"
        / "OraeAevara.exe"
    )
    and_dir = (
        root / "dist" / "artifacts" / "platforms" / "android" / "application_package"
    )
    and_manifest = and_dir / "bundle_manifest.json"
    core = raw.setdefault("core_artifacts", {})
    # Absolute paths — temp Snapshotter roots are not under the live repo ROOT.
    core["platform_artifacts"] = {
        "windows": {
            "desktop_shell": {
                "path": win_exe.resolve().as_posix(),
                "sha256": sha256_file(win_exe),
                "optional": True,
                "platform": "windows",
                "kind": "desktop_shell",
            }
        },
        "android": {
            "application_package": {
                "path": and_dir.resolve().as_posix(),
                "manifest_path": and_manifest.resolve().as_posix(),
                "manifest_sha256": sha256_file(and_manifest),
                "optional": True,
                "platform": "android",
                "kind": "application_package",
            }
        },
    }
    manifest_path.write_text(json.dumps(raw, indent=2) + "\n", encoding="utf-8")


class ReleaseScopeUnitTests(unittest.TestCase):
    def test_parse_profiles(self) -> None:
        win = release_scope("windows-only")
        self.assertEqual(win.validated_platforms, ("windows",))
        self.assertIn("android", win.excluded_platforms)
        self.assertEqual(win.packages, ("windows-installer", "windows-portable"))
        self.assertTrue(parse_release_scope(None).is_all)

    def test_artifact_role_scope(self) -> None:
        win = release_scope("windows-only")
        self.assertTrue(artifact_role_in_scope("runtime_bundle", win))
        self.assertTrue(artifact_role_in_scope("calendar_wasm", win))
        self.assertTrue(
            artifact_role_in_scope(
                "windows.desktop_shell", win, explicit_platform="windows"
            )
        )
        self.assertFalse(
            artifact_role_in_scope(
                "android.application_package", win, explicit_platform="android"
            )
        )


class ReleaseScopeGateTests(unittest.TestCase):
    def test_windows_only_ignores_android_drift(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            paths = _science_tree(root)
            snap = create_snapshot(
                paths=paths,
                source_commit="scope",
                product_version="1.0.1",
            )
            _inject_platform_artifacts(snap.manifest_path, root)

            # Tamper Android after snapshot.
            apk = (
                root
                / "dist"
                / "artifacts"
                / "platforms"
                / "android"
                / "application_package"
                / "OraeAevara.apk"
            )
            apk.write_bytes(b"APK-SCOPE-TAMPERED")
            and_manifest = apk.parent / "bundle_manifest.json"
            and_manifest.write_text(
                json.dumps({"schema": "android-bundle/v1", "apk": "tampered"}),
                encoding="utf-8",
            )

            with self.assertRaises(SnapshotError):
                load_snapshot(
                    snap.snapshot_id,
                    manifest_path=snap.manifest_path,
                    release_scope="all-platforms",
                )

            view = load_snapshot(
                snap.snapshot_id,
                manifest_path=snap.manifest_path,
                release_scope="windows-only",
            )
            self.assertEqual(view.release_scope.name, "windows-only")
            self.assertIn("android", view.release_scope.excluded_platforms)

    def test_windows_tamper_fails_windows_only(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            paths = _science_tree(root)
            snap = create_snapshot(
                paths=paths, source_commit="scope", product_version="1.0.1"
            )
            _inject_platform_artifacts(snap.manifest_path, root)
            win_exe = (
                root
                / "dist"
                / "artifacts"
                / "platforms"
                / "windows"
                / "desktop_shell"
                / "OraeAevara.exe"
            )
            win_exe.write_bytes(b"MZ-TAMPERED")
            with self.assertRaises(SnapshotError):
                load_snapshot(
                    snap.snapshot_id,
                    manifest_path=snap.manifest_path,
                    release_scope="windows-only",
                )

    def test_runtime_bundle_tamper_fails_windows_only(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            paths = _science_tree(root)
            snap = create_snapshot(
                paths=paths, source_commit="scope", product_version="1.0.1"
            )
            _inject_platform_artifacts(snap.manifest_path, root)
            (root / "dist" / "runtime_bundle" / "manifest.json").write_text(
                json.dumps({"schema": "orae-runtime-bundle/v1", "phase": "TAMPER"}),
                encoding="utf-8",
            )
            with self.assertRaises(SnapshotError):
                load_snapshot(
                    snap.snapshot_id,
                    manifest_path=snap.manifest_path,
                    release_scope="windows-only",
                )

    def test_cosmology_tamper_fails_windows_only(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            paths = _science_tree(root)
            snap = create_snapshot(
                paths=paths, source_commit="scope", product_version="1.0.1"
            )
            _inject_platform_artifacts(snap.manifest_path, root)
            (
                root / "dist" / "artifacts" / "pyodide" / "cosmology_bundle.zip"
            ).write_bytes(b"cosmo-TAMPER")
            with self.assertRaises(SnapshotError):
                load_snapshot(
                    snap.snapshot_id,
                    manifest_path=snap.manifest_path,
                    release_scope="windows-only",
                )

    def test_evidence_records_scope(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            paths = _science_tree(root)
            snap = create_snapshot(
                paths=paths, source_commit="scope", product_version="1.0.1"
            )
            _inject_platform_artifacts(snap.manifest_path, root)
            pkg = root / "OraeAevara-1.0.1-windows-installer.exe"
            pkg.write_bytes(b"MZINSTALLER")

            # Tamper android — must not block windows-only RC.
            (
                root
                / "dist"
                / "artifacts"
                / "platforms"
                / "android"
                / "application_package"
                / "bundle_manifest.json"
            ).write_text("{}", encoding="utf-8")

            candidate = assemble_release_candidate(
                snap.snapshot_id,
                snapshot_manifest_path=snap.manifest_path,
                package_overrides={"windows": pkg},
                require_platforms={"windows"},
                platforms={"windows"},
                staging_root=root / "candidates",
                release_scope="windows-only",
                created_at_utc="2026-07-14T00:00:00Z",
            )
            self.assertIsNotNone(candidate.release_scope)
            assert candidate.release_scope is not None
            self.assertEqual(candidate.release_scope.name, "windows-only")
            raw = json.loads(candidate.manifest_path.read_text(encoding="utf-8"))
            self.assertEqual(raw["release_scope"]["name"], "windows-only")
            self.assertEqual(raw["release_scope"]["validated_platforms"], ["windows"])
            self.assertIn("android", raw["release_scope"]["excluded_platforms"])
            evidence = json.loads(candidate.evidence_path.read_text(encoding="utf-8"))
            self.assertEqual(evidence["release_scope"], "windows-only")
            self.assertEqual(evidence["validated_platforms"], ["windows"])
            self.assertIn("android", evidence["excluded_platforms"])


if __name__ == "__main__":
    unittest.main()
