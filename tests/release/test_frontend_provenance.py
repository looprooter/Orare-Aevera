"""Tests for frontend ↔ Tauri embed provenance (FPR + TER)."""

from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


class FrontendProvenanceTests(unittest.TestCase):
    def test_write_fpr_and_tree_hash(self) -> None:
        from buildlib.release_provenance import read_fpr, sha256_dist_tree, write_fpr

        with tempfile.TemporaryDirectory() as tmp:
            dist = Path(tmp)
            entry = "c" * 32
            entry_bundle = f"entry-{entry}.js"
            js_dir = dist / "_expo" / "static" / "js" / "web"
            js_dir.mkdir(parents=True)
            (dist / "index.html").write_text(
                f'<script src="{entry_bundle}"></script>',
                encoding="utf-8",
            )
            (js_dir / entry_bundle).write_bytes(b"payload")
            write_fpr(dist, runtime_mode="release")
            fpr = read_fpr(dist_dir=dist)
            self.assertEqual(fpr["entry_bundle"], entry_bundle)
            self.assertEqual(fpr["dist_tree_sha256"], sha256_dist_tree(dist))

    def test_verify_embed_parity_passes(self) -> None:
        from buildlib.release_provenance import (
            assert_embed_parity,
            write_fpr,
            write_ter,
        )

        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            dist = base / "dist"
            entry_hex = "d" * 32
            entry_bundle = f"entry-{entry_hex}.js"
            js_dir = dist / "_expo" / "static" / "js" / "web"
            js_dir.mkdir(parents=True)
            (dist / "index.html").write_text(
                f'<script src="{entry_bundle}"></script>',
                encoding="utf-8",
            )
            (js_dir / entry_bundle).write_bytes(b"payload")
            write_fpr(dist, runtime_mode="release")
            exe = base / "orae-aevara.exe"
            exe.write_bytes(f"prefix-{entry_bundle}-suffix".encode("latin-1"))
            cargo_release = base / "target" / "release"
            cargo_release.mkdir(parents=True)
            fpr = json.loads((dist / ".orae-frontend-provenance.json").read_text(encoding="utf-8"))
            write_ter(exe, fpr, cargo_release_dir=cargo_release)
            assert_embed_parity(
                dist_dir=dist,
                exe_path=exe,
                ter_file=cargo_release / ".orae-tauri-embed-stamp.json",
            )

    def test_needs_tauri_rebuild_when_fpr_changes(self) -> None:
        from buildlib.release_provenance import needs_tauri_rebuild, write_fpr

        with tempfile.TemporaryDirectory() as tmp:
            dist = Path(tmp) / "dist"
            entry_hex = "e" * 32
            entry_bundle = f"entry-{entry_hex}.js"
            js_dir = dist / "_expo" / "static" / "js" / "web"
            js_dir.mkdir(parents=True)
            (dist / "index.html").write_text(
                f'<script src="{entry_bundle}"></script>',
                encoding="utf-8",
            )
            (js_dir / entry_bundle).write_bytes(b"x")
            write_fpr(dist, runtime_mode="release")
            fpr = json.loads((dist / ".orae-frontend-provenance.json").read_text(encoding="utf-8"))
            ter = {
                "embedded_entry_bundle": "entry-" + ("f" * 32) + ".js",
                "frontend_provenance_dist_tree_sha256": "deadbeef",
                "cargo_binary_sha256": "00",
            }
            self.assertTrue(needs_tauri_rebuild(fpr, ter, Path(tmp) / "missing.exe"))

    def test_needs_tauri_rebuild_false_after_clean_build(self) -> None:
        from buildlib.hash_utils import sha256_file
        from buildlib.release_provenance import needs_tauri_rebuild, write_fpr, write_ter

        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            dist = base / "dist"
            entry_hex = "a" * 32
            entry_bundle = f"entry-{entry_hex}.js"
            js_dir = dist / "_expo" / "static" / "js" / "web"
            js_dir.mkdir(parents=True)
            (dist / "index.html").write_text(
                f'<script src="{entry_bundle}"></script>',
                encoding="utf-8",
            )
            (js_dir / entry_bundle).write_bytes(b"payload")
            write_fpr(dist, runtime_mode="release")
            exe = base / "orae-aevara.exe"
            exe.write_bytes(f"prefix-{entry_bundle}-suffix".encode("latin-1"))
            cargo_release = base / "target" / "release"
            cargo_release.mkdir(parents=True)
            fpr = json.loads((dist / ".orae-frontend-provenance.json").read_text(encoding="utf-8"))
            write_ter(exe, fpr, cargo_release_dir=cargo_release)
            ter = json.loads(
                (cargo_release / ".orae-tauri-embed-stamp.json").read_text(encoding="utf-8")
            )
            self.assertFalse(needs_tauri_rebuild(fpr, ter, exe))
            self.assertEqual(ter["cargo_binary_sha256"], sha256_file(exe))

    def test_build_scripts_reference_provenance(self) -> None:
        static = (ROOT / "scripts" / "build" / "build_static_frontend.py").read_text(encoding="utf-8")
        tauri = (ROOT / "scripts" / "build" / "tauri_bundle.py").read_text(encoding="utf-8")
        self.assertIn("write_fpr", static)
        self.assertIn("needs_tauri_rebuild", tauri)
        self.assertIn("assert_embed_parity", tauri)
        self.assertIn("write_ter", tauri)


if __name__ == "__main__":
    unittest.main()
