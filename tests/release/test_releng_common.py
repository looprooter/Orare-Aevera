"""REL-2A — scripts/releng/common consumer foundation tests."""

from __future__ import annotations

import hashlib
import json
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from releng.common.hashing import sha256_file
from releng.common.lifecycle import run_packaging
from releng.common.manifests import PACKAGE_MANIFEST_SCHEMA, write_platform_package_manifest
from releng.common.snapshot import SNAPSHOT_SCHEMA, SnapshotError, load_snapshot
from releng.common.validation import PackagingGateError, postflight, preflight


def _sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


class RelengHashingTests(unittest.TestCase):
    def test_known_file_sha256(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "blob.bin"
            payload = b"orae-releng-hash-fixture"
            path.write_bytes(payload)
            self.assertEqual(sha256_file(path), _sha(payload))


class RelengSnapshotTests(unittest.TestCase):
    def _write_artifact(self, root: Path, name: str, data: bytes) -> tuple[Path, str]:
        path = root / name
        path.write_bytes(data)
        return path, _sha(data)

    def _base_snapshot(
        self,
        artifact: Path,
        digest: str,
        *,
        schema: str = SNAPSHOT_SCHEMA,
        cert_status: str = "PASS",
        snapshot_id: str = "snap-test-001",
    ) -> dict:
        cert = artifact.parent / "runtime_certification.json"
        cert.write_text(json.dumps({"status": cert_status}), encoding="utf-8")
        witness = artifact.parent / "witness.json"
        witness.write_text("{}", encoding="utf-8")
        return {
            "schema": schema,
            "snapshot_id": snapshot_id,
            "product": {"name": "Orae Aevara", "version": "1.0.1"},
            "architecture": {
                "runtime": "1.0",
                "calendar": "1.0",
                "cosmology": "frozen-test-lineage",
            },
            "core_artifacts": {
                "fixture": {
                    "path": artifact.resolve().as_posix(),
                    "sha256": digest,
                }
            },
            "witnesses": {
                "fixture_witness": {"path": witness.resolve().as_posix()}
            },
            "runtime_certification": {
                "path": cert.resolve().as_posix(),
                "status": cert_status,
            },
            "source_commit": "abc123",
            "created_at_utc": "2026-07-12T00:00:00Z",
        }

    def test_valid_snapshot_loads(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            artifact, digest = self._write_artifact(root, "engine.bin", b"wasm-bytes")
            snap = self._base_snapshot(artifact, digest)
            man = root / "snapshot_manifest.json"
            man.write_text(json.dumps(snap), encoding="utf-8")

            view = load_snapshot("snap-test-001", manifest_path=man)
            self.assertEqual(view.snapshot_id, "snap-test-001")
            self.assertEqual(view.product_version, "1.0.1")
            self.assertEqual(view.architecture_runtime, "1.0")
            self.assertIn("fixture", view.artifacts)
            self.assertEqual(view.artifacts["fixture"].sha256, digest)

    def test_invalid_schema_fails(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            artifact, digest = self._write_artifact(root, "engine.bin", b"wasm-bytes")
            snap = self._base_snapshot(artifact, digest, schema="orae.release_snapshot/v0")
            man = root / "snapshot_manifest.json"
            man.write_text(json.dumps(snap), encoding="utf-8")

            with self.assertRaises(SnapshotError) as ctx:
                load_snapshot("snap-test-001", manifest_path=man)
            self.assertIn("Invalid snapshot schema", str(ctx.exception))

    def test_missing_artifact_fails(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            artifact, digest = self._write_artifact(root, "engine.bin", b"wasm-bytes")
            snap = self._base_snapshot(artifact, digest)
            snap["core_artifacts"]["fixture"]["path"] = (root / "missing.bin").resolve().as_posix()
            man = root / "snapshot_manifest.json"
            man.write_text(json.dumps(snap), encoding="utf-8")

            with self.assertRaises(SnapshotError) as ctx:
                load_snapshot("snap-test-001", manifest_path=man)
            self.assertIn("Required artifact missing", str(ctx.exception))

    def test_changed_artifact_hash_fails(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            artifact, digest = self._write_artifact(root, "engine.bin", b"wasm-bytes")
            snap = self._base_snapshot(artifact, digest)
            artifact.write_bytes(b"tampered-bytes")
            man = root / "snapshot_manifest.json"
            man.write_text(json.dumps(snap), encoding="utf-8")

            with self.assertRaises(SnapshotError) as ctx:
                load_snapshot("snap-test-001", manifest_path=man)
            self.assertIn("Digest mismatch", str(ctx.exception))


class RelengManifestTests(unittest.TestCase):
    def test_schema_and_snapshot_id_preserved(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            artifact = root / "a.bin"
            artifact.write_bytes(b"a")
            digest = _sha(b"a")
            cert = root / "cert.json"
            cert.write_text("{}", encoding="utf-8")
            witness = root / "w.json"
            witness.write_text("{}", encoding="utf-8")
            snap_doc = {
                "schema": SNAPSHOT_SCHEMA,
                "snapshot_id": "snap-m-1",
                "product": {"name": "Orae Aevara", "version": "1.0.1"},
                "architecture": {
                    "runtime": "1.0",
                    "calendar": "1.0",
                    "cosmology": "frozen",
                },
                "core_artifacts": {
                    "fixture": {"path": artifact.resolve().as_posix(), "sha256": digest}
                },
                "witnesses": {"w": {"path": witness.resolve().as_posix()}},
                "runtime_certification": {
                    "path": cert.resolve().as_posix(),
                    "status": "PASS",
                },
            }
            snap_path = root / "snapshot_manifest.json"
            snap_path.write_text(json.dumps(snap_doc), encoding="utf-8")
            snapshot = load_snapshot("snap-m-1", manifest_path=snap_path)

            package = root / "pkg.zip"
            package.write_bytes(b"package-bytes")
            package_digest = _sha(b"package-bytes")

            evidence = root / "platforms"
            with mock.patch(
                "releng.common.manifests.platform_manifest_path",
                return_value=evidence / "windows" / "package_manifest.json",
            ):
                out = write_platform_package_manifest(
                    platform="windows",
                    package_path=package,
                    package_sha256=package_digest,
                    snapshot=snapshot,
                    builder_identity={"name": "build_windows_release.py", "module": "releng.windows"},
                    created_at_utc="2026-07-12T12:00:00Z",
                )

            raw = json.loads(out.read_text(encoding="utf-8"))
            self.assertEqual(raw["schema"], PACKAGE_MANIFEST_SCHEMA)
            self.assertEqual(raw["derived_from_snapshot_id"], "snap-m-1")
            self.assertEqual(raw["package_sha256"], package_digest)
            self.assertEqual(raw["product"]["version"], "1.0.1")
            self.assertEqual(raw["architecture"]["runtime"], "1.0")


class RelengValidationTests(unittest.TestCase):
    def test_mismatch_fails_closed(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            artifact = root / "a.bin"
            artifact.write_bytes(b"a")
            digest = _sha(b"a")
            cert = root / "cert.json"
            cert.write_text("{}", encoding="utf-8")
            witness = root / "w.json"
            witness.write_text("{}", encoding="utf-8")
            snap_doc = {
                "schema": SNAPSHOT_SCHEMA,
                "snapshot_id": "snap-v-1",
                "product": {"name": "Orae Aevara", "version": "1.0.1"},
                "architecture": {
                    "runtime": "1.0",
                    "calendar": "1.0",
                    "cosmology": "frozen",
                },
                "core_artifacts": {
                    "fixture": {"path": artifact.resolve().as_posix(), "sha256": digest}
                },
                "witnesses": {"w": {"path": witness.resolve().as_posix()}},
                "runtime_certification": {
                    "path": cert.resolve().as_posix(),
                    "status": "PASS",
                },
            }
            snap_path = root / "snapshot_manifest.json"
            snap_path.write_text(json.dumps(snap_doc), encoding="utf-8")
            snapshot = preflight("snap-v-1", manifest_path=snap_path)

            package = root / "pkg.zip"
            package.write_bytes(b"package-bytes")
            wrong_manifest = root / "package_manifest.json"
            wrong_manifest.write_text(
                json.dumps(
                    {
                        "schema": PACKAGE_MANIFEST_SCHEMA,
                        "platform": "windows",
                        "package_path": package.resolve().as_posix(),
                        "package_sha256": _sha(b"other-bytes"),
                        "derived_from_snapshot_id": "snap-v-1",
                        "product": {"name": "Orae Aevara", "version": "1.0.1"},
                        "architecture": {
                            "runtime": "1.0",
                            "calendar": "1.0",
                            "cosmology": "frozen",
                        },
                        "builder": {"name": "test"},
                        "created_at_utc": "2026-07-12T12:00:00Z",
                    }
                ),
                encoding="utf-8",
            )

            with self.assertRaises(PackagingGateError) as ctx:
                postflight(snapshot, package, wrong_manifest)
            self.assertIn("Package hash mismatch", str(ctx.exception))

    def test_missing_manifest_fails_closed(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            artifact = root / "a.bin"
            artifact.write_bytes(b"a")
            digest = _sha(b"a")
            cert = root / "cert.json"
            cert.write_text("{}", encoding="utf-8")
            witness = root / "w.json"
            witness.write_text("{}", encoding="utf-8")
            snap_doc = {
                "schema": SNAPSHOT_SCHEMA,
                "snapshot_id": "snap-v-2",
                "product": {"name": "Orae Aevara", "version": "1.0.1"},
                "architecture": {
                    "runtime": "1.0",
                    "calendar": "1.0",
                    "cosmology": "frozen",
                },
                "core_artifacts": {
                    "fixture": {"path": artifact.resolve().as_posix(), "sha256": digest}
                },
                "witnesses": {"w": {"path": witness.resolve().as_posix()}},
                "runtime_certification": {
                    "path": cert.resolve().as_posix(),
                    "status": "PASS",
                },
            }
            snap_path = root / "snapshot_manifest.json"
            snap_path.write_text(json.dumps(snap_doc), encoding="utf-8")
            snapshot = preflight("snap-v-2", manifest_path=snap_path)
            package = root / "pkg.zip"
            package.write_bytes(b"package-bytes")

            with self.assertRaises(PackagingGateError) as ctx:
                postflight(snapshot, package, root / "missing_manifest.json")
            self.assertIn("Package manifest missing", str(ctx.exception))


class RelengLifecycleTests(unittest.TestCase):
    def test_run_packaging_happy_path(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            artifact = root / "a.bin"
            artifact.write_bytes(b"a")
            digest = _sha(b"a")
            cert = root / "cert.json"
            cert.write_text("{}", encoding="utf-8")
            witness = root / "w.json"
            witness.write_text("{}", encoding="utf-8")
            snap_doc = {
                "schema": SNAPSHOT_SCHEMA,
                "snapshot_id": "snap-life-1",
                "product": {"name": "Orae Aevara", "version": "1.0.1"},
                "architecture": {
                    "runtime": "1.0",
                    "calendar": "1.0",
                    "cosmology": "frozen",
                },
                "core_artifacts": {
                    "fixture": {"path": artifact.resolve().as_posix(), "sha256": digest}
                },
                "witnesses": {"w": {"path": witness.resolve().as_posix()}},
                "runtime_certification": {
                    "path": cert.resolve().as_posix(),
                    "status": "PASS",
                },
            }
            snap_path = root / "snapshot_manifest.json"
            snap_path.write_text(json.dumps(snap_doc), encoding="utf-8")

            packages = root / "packages" / "windows"
            evidence = root / "platforms" / "windows" / "package_manifest.json"

            def _callback(_snapshot):
                packages.mkdir(parents=True, exist_ok=True)
                out = packages / "OraeAevara-1.0.1-windows-portable.zip"
                out.write_bytes(b"wrapped-desktop")
                return out

            with mock.patch(
                "releng.common.manifests.platform_manifest_path",
                return_value=evidence,
            ), mock.patch(
                "releng.common.lifecycle.platform_manifest_path",
                return_value=evidence,
            ):
                result = run_packaging(
                    "snap-life-1",
                    "windows",
                    _callback,
                    {"name": "build_windows_release.py"},
                    snapshot_manifest_path=snap_path,
                )

            self.assertTrue(result.package_path.is_file())
            self.assertEqual(result.package_sha256, _sha(b"wrapped-desktop"))
            self.assertTrue(result.manifest_path.is_file())
            raw = json.loads(result.manifest_path.read_text(encoding="utf-8"))
            self.assertEqual(raw["derived_from_snapshot_id"], "snap-life-1")


if __name__ == "__main__":
    unittest.main()
