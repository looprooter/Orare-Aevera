"""Phase F — release candidate, signing, evidence certification tests."""

from __future__ import annotations

import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from releng.common.hashing import sha256_file
from releng.common.snapshot import load_snapshot
from releng.release_candidate import (
    RELEASE_CANDIDATE_SCHEMA,
    ReleaseCandidateError,
    assemble_release_candidate,
    load_release_candidate,
    science_digests_from_snapshot,
    verify_release_candidate_binding,
)
from releng.signing import (
    SigningError,
    SigningPlatform,
    sign_package,
    signature_sidecar_path,
    verify_package,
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
    (wasm / "engine.wasm").write_bytes(b"wasm-phase-f")
    (pyodide / "cosmology_bundle.zip").write_bytes(b"cosmo-phase-f")
    (pyodide / ".orae-cosmology-bundle-provenance.json").write_text(
        json.dumps({"schema": "orae-cosmology-bundle-provenance/v1", "lineage": "f"}),
        encoding="utf-8",
    )
    (unified / "uaec_manifest.json").write_text(
        json.dumps({"schema": "uaec/v1"}), encoding="utf-8"
    )
    (rb / "manifest.json").write_text(
        json.dumps({"schema": "orae-runtime-bundle/v1", "phase": "F"}),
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
        json.dumps({"release_id": "f"}), encoding="utf-8"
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


def _write_package(root: Path, name: str, payload: bytes) -> Path:
    pkg = root / "packages" / name
    pkg.parent.mkdir(parents=True, exist_ok=True)
    pkg.write_bytes(payload)
    return pkg


class PhaseFSigningTests(unittest.TestCase):
    def test_unsigned_by_default(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            pkg = _write_package(Path(tmp), "a.zip", b"PKG")
            env = {k: v for k, v in os.environ.items() if k != "ORAE_SIGN_FIXTURE"}
            with mock.patch.dict(os.environ, env, clear=True):
                os.environ.pop("ORAE_SIGN_FIXTURE", None)
                result = sign_package(
                    "windows",
                    pkg,
                    product_version="1.0.1",
                    snapshot_id="snap",
                )
            self.assertFalse(result.signed)
            self.assertEqual(result.method, "unsigned_development")

    def test_fixture_sign_and_verify(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            pkg = _write_package(Path(tmp), "a.zip", b"PKG-BYTES")
            with mock.patch.dict(os.environ, {"ORAE_SIGN_FIXTURE": "1"}):
                result = sign_package(
                    SigningPlatform.LINUX,
                    pkg,
                    product_version="1.0.1",
                    snapshot_id="snap",
                )
                self.assertTrue(result.signed)
                self.assertTrue(verify_package("linux", pkg, require_signed=True))

    def test_tamper_fails_verify(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            pkg = _write_package(Path(tmp), "a.zip", b"PKG-BYTES")
            with mock.patch.dict(os.environ, {"ORAE_SIGN_FIXTURE": "1"}):
                sign_package(
                    "macos", pkg, product_version="1.0.1", snapshot_id="snap"
                )
                pkg.write_bytes(b"TAMPERED")
                with self.assertRaises(SigningError):
                    verify_package("macos", pkg, require_signed=True)

    def test_signature_removal_fails_require(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            pkg = _write_package(Path(tmp), "a.zip", b"PKG-BYTES")
            with mock.patch.dict(os.environ, {"ORAE_SIGN_FIXTURE": "1"}):
                sign_package(
                    "android", pkg, product_version="1.0.1", snapshot_id="snap"
                )
                signature_sidecar_path(pkg).unlink()
                with self.assertRaises(SigningError):
                    verify_package("android", pkg, require_signed=True)


class PhaseFReleaseCandidateTests(unittest.TestCase):
    def test_assemble_binds_science_and_packages(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            paths = _science_tree(root)
            snap = create_snapshot(
                paths=paths,
                source_commit="phase-f",
                product_version="1.0.1",
            )
            view = load_snapshot(snap.snapshot_id, manifest_path=snap.manifest_path)
            science = science_digests_from_snapshot(view)
            self.assertTrue(science["runtime_bundle_sha256"])

            win = _write_package(root, "OraeAevara-1.0.1-windows.zip", b"WIN-PKG")
            linux = _write_package(root, "OraeAevara-1.0.1.AppImage", b"LNX-PKG")
            mac = _write_package(root, "OraeAevara-1.0.1.dmg", b"MAC-PKG")
            apk = _write_package(root, "OraeAevara-1.0.1.apk", b"APK-PKG")
            ipa = _write_package(root, "OraeAevara-1.0.1.ipa", b"IPA-PKG")

            with mock.patch.dict(os.environ, {"ORAE_SIGN_FIXTURE": "1"}):
                candidate = assemble_release_candidate(
                    snap.snapshot_id,
                    snapshot_manifest_path=snap.manifest_path,
                    package_overrides={
                        "windows": win,
                        "linux": linux,
                        "macos": mac,
                        "android": apk,
                        "ios": ipa,
                    },
                    require_platforms={
                        "windows",
                        "linux",
                        "macos",
                        "android",
                        "ios",
                    },
                    staging_root=root / "candidates",
                    sign=True,
                    created_at_utc="2026-07-13T00:00:00Z",
                )

            self.assertEqual(candidate.product_version, "1.0.1")
            self.assertEqual(
                candidate.runtime_bundle_sha256, science["runtime_bundle_sha256"]
            )
            self.assertEqual(len(candidate.platforms), 5)
            self.assertTrue(all(p.signed for p in candidate.platforms.values()))
            self.assertTrue(candidate.manifest_path.is_file())
            self.assertTrue(candidate.evidence_path and candidate.evidence_path.is_file())

            raw = load_release_candidate(candidate.manifest_path)
            self.assertEqual(raw["schema"], RELEASE_CANDIDATE_SCHEMA)
            verify_release_candidate_binding(
                raw, expected_runtime_sha256=science["runtime_bundle_sha256"]
            )

            evidence = json.loads(
                candidate.evidence_path.read_text(encoding="utf-8")
            )
            self.assertEqual(evidence["schema"], "orae.release_evidence/v1")
            for plat in ("windows", "linux", "macos", "android", "ios"):
                self.assertTrue(evidence["platforms"][plat]["signed"])

    def test_wrong_snapshot_binding_fail_closed(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            paths = _science_tree(root)
            snap = create_snapshot(
                paths=paths, source_commit="a", product_version="1.0.1"
            )
            # Fabricate a package manifest claiming another snapshot.
            man = root / "platforms" / "windows" / "package_manifest.json"
            man.parent.mkdir(parents=True)
            pkg = _write_package(root, "w.zip", b"X")
            man.write_text(
                json.dumps(
                    {
                        "schema": "orae.platform_package_manifest/v1",
                        "platform": "windows",
                        "package_path": str(pkg),
                        "package_sha256": sha256_file(pkg),
                        "derived_from_snapshot_id": "WRONG-SNAPSHOT",
                        "product": {"name": "Orae", "version": "1.0.1"},
                        "architecture": {
                            "runtime": "x",
                            "calendar": "y",
                            "cosmology": "z",
                        },
                        "builder": {"name": "t"},
                        "created_at_utc": "2026-07-13T00:00:00Z",
                    }
                ),
                encoding="utf-8",
            )
            with self.assertRaises(ReleaseCandidateError) as ctx:
                assemble_release_candidate(
                    snap.snapshot_id,
                    snapshot_manifest_path=snap.manifest_path,
                    platforms={"windows"},
                    require_platforms={"windows"},
                    manifest_overrides={"windows": man},
                    staging_root=root / "candidates",
                )
            self.assertIn("Snapshot binding failure", str(ctx.exception))

    def test_runtime_mutation_detected_on_snapshot_load(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            paths = _science_tree(root)
            snap = create_snapshot(
                paths=paths, source_commit="a", product_version="1.0.1"
            )
            paths.runtime_bundle_manifest.write_text(
                json.dumps({"schema": "orae-runtime-bundle/v1", "mutated": True}),
                encoding="utf-8",
            )
            with self.assertRaises(Exception):
                assemble_release_candidate(
                    snap.snapshot_id,
                    snapshot_manifest_path=snap.manifest_path,
                    package_overrides={
                        "windows": _write_package(root, "w.zip", b"W")
                    },
                    staging_root=root / "candidates",
                )

    def test_package_tamper_after_manifest_fail_closed(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            paths = _science_tree(root)
            snap = create_snapshot(
                paths=paths, source_commit="a", product_version="1.0.1"
            )
            pkg = _write_package(root, "w.zip", b"ORIGINAL")
            man = root / "man.json"
            man.write_text(
                json.dumps(
                    {
                        "schema": "orae.platform_package_manifest/v1",
                        "platform": "windows",
                        "package_path": str(pkg),
                        "package_sha256": sha256_file(pkg),
                        "derived_from_snapshot_id": snap.snapshot_id,
                        "product": {"name": "Orae", "version": "1.0.1"},
                        "architecture": {
                            "runtime": "r",
                            "calendar": "c",
                            "cosmology": "o",
                        },
                        "builder": {"name": "t"},
                        "created_at_utc": "2026-07-13T00:00:00Z",
                    }
                ),
                encoding="utf-8",
            )
            pkg.write_bytes(b"TAMPERED")
            with self.assertRaises(ReleaseCandidateError) as ctx:
                assemble_release_candidate(
                    snap.snapshot_id,
                    snapshot_manifest_path=snap.manifest_path,
                    platforms={"windows"},
                    require_platforms={"windows"},
                    manifest_overrides={"windows": man},
                    staging_root=root / "candidates",
                )
            self.assertIn("digest mismatch", str(ctx.exception).lower())


class PhaseFCIMatrixTests(unittest.TestCase):
    def test_matrix_metadata(self) -> None:
        from ci.release_matrix import RELEASE_MATRIX, matrix_as_dict

        self.assertEqual(len(RELEASE_MATRIX), 5)
        raw = matrix_as_dict()
        self.assertEqual(raw["schema"], "orae.ci_release_matrix/v1")
        ids = {j["id"] for j in raw["jobs"]}
        self.assertEqual(ids, {"windows", "linux", "macos", "android", "ios"})


if __name__ == "__main__":
    unittest.main()
