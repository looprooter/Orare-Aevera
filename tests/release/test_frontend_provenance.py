"""Tests for frontend ↔ Tauri embed provenance (FPR + TER)."""

from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


class FrontendProvenanceTests(unittest.TestCase):
    def test_write_fpr_and_tree_hash(self) -> None:
        from release.frontend_provenance import read_fpr, sha256_dist_tree, write_fpr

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
        from release.frontend_provenance import (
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
        from release.frontend_provenance import needs_tauri_rebuild, write_fpr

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

    def test_build_scripts_reference_provenance(self) -> None:
        static = (ROOT / "scripts" / "build_static_frontend.py").read_text(encoding="utf-8")
        installer = (ROOT / "scripts" / "build_windows_installer.py").read_text(encoding="utf-8")
        tauri = (ROOT / "scripts" / "build_tauri_release.py").read_text(encoding="utf-8")
        seal = (ROOT / "release" / "installer_seal.py").read_text(encoding="utf-8")
        self.assertIn("certify_frontend_export", static)
        self.assertIn("assert_build_provenance_gate", installer)
        self.assertIn("--stage-only", tauri)
        self.assertNotIn("--skip-build", tauri)
        self.assertIn("verify_tree_embed_parity", seal)

    def test_rebake_patches_stale_entry_in_compiled_js(self) -> None:
        from release.frontend_bake_sync import (
            assert_baked_identity_in_entry,
            finalize_entry_identity_bake,
            rebake_runtime_identity_in_entry,
        )
        from release.frontend_provenance import write_fpr
        from release.runtime_identity import write_runtime_identity

        with tempfile.TemporaryDirectory() as tmp:
            dist = Path(tmp)
            certified = "a" * 32
            stale = "b" * 32
            stale_sha = "d" * 64
            certified_bundle = f"entry-{certified}.js"
            js_dir = dist / "_expo" / "static" / "js" / "web"
            js_dir.mkdir(parents=True)
            (dist / "index.html").write_text(
                f'<script src="{certified_bundle}"></script>',
                encoding="utf-8",
            )
            (js_dir / certified_bundle).write_text(
                f'entry-{stale}.js {stale_sha}',
                encoding="utf-8",
            )
            write_fpr(dist, runtime_mode="release")
            write_runtime_identity(dist_dir=dist)
            changed = rebake_runtime_identity_in_entry(dist)
            self.assertTrue(changed)
            text = (js_dir / certified_bundle).read_text(encoding="utf-8")
            self.assertIn(certified_bundle, text)
            self.assertNotIn(f"entry-{stale}.js", text)
            finalize_entry_identity_bake(dist)
            assert_baked_identity_in_entry(dist)

    def test_build_provenance_gate_passes_minimal_tree(self) -> None:
        from release.build_provenance_gate import assert_build_provenance_gate
        from release.frontend_bake_sync import finalize_entry_identity_bake
        from release.frontend_provenance import write_fpr
        from release.runtime_identity import write_runtime_identity

        with tempfile.TemporaryDirectory() as tmp:
            dist = Path(tmp)
            entry = "c" * 32
            entry_bundle = f"entry-{entry}.js"
            js_dir = dist / "_expo" / "static" / "js" / "web"
            js_dir.mkdir(parents=True)
            for html in ("index.html", "calendar.html", "observatory.html"):
                (dist / html).write_text(
                    f'<script src="{entry_bundle}"></script>',
                    encoding="utf-8",
                )
            entry_path = js_dir / entry_bundle
            entry_path.write_text(
                (
                    f"{entry_bundle} {'e' * 64} "
                    "fetchAstCalendarAt calendar.ast isTodayCellByOrdinal"
                ),
                encoding="utf-8",
            )
            write_fpr(dist, runtime_mode="release")
            write_runtime_identity(dist_dir=dist)
            finalize_entry_identity_bake(dist)
            report = assert_build_provenance_gate(dist_dir=dist)
            self.assertTrue(report.ok)


if __name__ == "__main__":
    unittest.main()
