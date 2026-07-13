"""REL-2A.5 — Release Snapshotter tests."""

from __future__ import annotations

import hashlib
import json
import tempfile
import unittest
from pathlib import Path

from releng.common.snapshot import SnapshotError, load_snapshot
from releng.snapshot.create import (
    SnapshotterError,
    SnapshotterPaths,
    create_snapshot,
    create_snapshot_id,
)


def _sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _build_tree(root: Path) -> SnapshotterPaths:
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
        json.dumps({"schema": "orae-runtime-bundle/v1", "bundle_version": "1.0"}),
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
    (desktop / "OraeAevara.exe").write_bytes(b"exe-bytes")
    (root / "dist" / "artifacts" / "desktop" / "release.lock.json").write_text(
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
        desktop_dir=root / "dist" / "artifacts" / "desktop",
        desktop_exe=desktop / "OraeAevara.exe",
        release_lock=root / "dist" / "artifacts" / "desktop" / "release.lock.json",
        ter_path=root / "missing-ter.json",
        runtime_certification=cert_dir / "runtime_certification.json",
        snapshots_root=root / "dist" / "release" / "snapshots",
    )


class SnapshotIdTests(unittest.TestCase):
    def test_deterministic_id(self) -> None:
        digests = {"a": "aa" * 32, "b": "bb" * 32}
        first = create_snapshot_id("commit1", "1.0.1", digests)
        second = create_snapshot_id("commit1", "1.0.1", digests)
        self.assertEqual(first, second)
        self.assertEqual(len(first), 64)
        self.assertNotEqual(
            first,
            create_snapshot_id("commit2", "1.0.1", digests),
        )


class SnapshotterCreateTests(unittest.TestCase):
    def test_valid_tree_creates_snapshot(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            paths = _build_tree(root)
            result = create_snapshot(
                paths=paths,
                source_commit="deadbeef",
                product_version="1.0.1",
                created_at_utc="2026-07-12T00:00:00Z",
            )
            self.assertTrue(result.manifest_path.is_file())
            self.assertTrue((result.manifest_path.parent / "README.md").is_file())
            raw = json.loads(result.manifest_path.read_text(encoding="utf-8"))
            self.assertEqual(raw["schema"], "orae.release_snapshot/v1")
            self.assertEqual(raw["snapshot_id"], result.snapshot_id)
            self.assertEqual(raw["product"]["version"], "1.0.1")
            self.assertEqual(raw["source_commit"], "deadbeef")
            self.assertIn("calendar_wasm", raw["core_artifacts"])
            self.assertEqual(
                raw["core_artifacts"]["calendar_wasm"]["sha256"],
                _sha(b"wasm-engine"),
            )
            self.assertEqual(raw["runtime_certification"]["status"], "PASS")

            view = load_snapshot(
                result.snapshot_id,
                manifest_path=result.manifest_path,
            )
            self.assertEqual(view.snapshot_id, result.snapshot_id)

    def test_identical_inputs_same_snapshot_id(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            paths = _build_tree(root)
            first = create_snapshot(
                paths=paths,
                source_commit="abc",
                product_version="1.0.1",
                created_at_utc="2026-07-12T00:00:00Z",
            )
            second = create_snapshot(
                paths=paths,
                source_commit="abc",
                product_version="1.0.1",
                created_at_utc="2026-07-12T01:00:00Z",
            )
            self.assertEqual(first.snapshot_id, second.snapshot_id)

    def test_changed_artifact_fails_reader_after_tamper(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            paths = _build_tree(root)
            result = create_snapshot(
                paths=paths,
                source_commit="abc",
                product_version="1.0.1",
            )
            paths.wasm_engine.write_bytes(b"tampered")
            with self.assertRaises(SnapshotError):
                load_snapshot(
                    result.snapshot_id,
                    manifest_path=result.manifest_path,
                )

    def test_missing_artifact_fails(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            paths = _build_tree(root)
            paths.wasm_engine.unlink()
            with self.assertRaises(SnapshotterError) as ctx:
                create_snapshot(
                    paths=paths,
                    source_commit="abc",
                    product_version="1.0.1",
                )
            self.assertIn("Required artifact missing", str(ctx.exception))

    def test_missing_runtime_certification_fails(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            paths = _build_tree(root)
            paths.runtime_certification.unlink()
            with self.assertRaises(SnapshotterError) as ctx:
                create_snapshot(
                    paths=paths,
                    source_commit="abc",
                    product_version="1.0.1",
                )
            self.assertIn("Runtime certification missing", str(ctx.exception))

    def test_failed_certification_fails(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            paths = _build_tree(root)
            paths.runtime_certification.write_text(
                json.dumps({"status": "FAIL"}),
                encoding="utf-8",
            )
            with self.assertRaises(SnapshotterError) as ctx:
                create_snapshot(
                    paths=paths,
                    source_commit="abc",
                    product_version="1.0.1",
                )
            self.assertIn("must be PASS", str(ctx.exception))

    def test_invalid_witness_path_fails(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            paths = _build_tree(root)
            paths.cosmology_provenance.unlink()
            with self.assertRaises(SnapshotterError) as ctx:
                create_snapshot(
                    paths=paths,
                    source_commit="abc",
                    product_version="1.0.1",
                )
            self.assertIn("Required witness missing", str(ctx.exception))


if __name__ == "__main__":
    unittest.main()
