"""Phase 9.5 — embedded frontend certification tests."""

from __future__ import annotations

import json
import shutil
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


class EmbeddedFrontendCertTests(unittest.TestCase):
    def test_collect_fingerprint_tree_and_wasm_match(self) -> None:
        from release.embedded_frontend_cert import collect_embedded_frontend_fingerprint
        from release.frontend_provenance import write_fpr, write_ter

        cert_wasm = ROOT / "dist" / "wasm" / "engine.wasm"
        if not cert_wasm.is_file():
            self.skipTest("dist/wasm/engine.wasm not built")

        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            dist = base / "dist"
            entry_hex = "a" * 32
            entry_bundle = f"entry-{entry_hex}.js"
            js_dir = dist / "_expo" / "static" / "js" / "web"
            wasm_dir = dist / "assets" / "wasm"
            js_dir.mkdir(parents=True)
            wasm_dir.mkdir(parents=True)
            (dist / "index.html").write_text(
                f'<script src="{entry_bundle}"></script>',
                encoding="utf-8",
            )
            (js_dir / entry_bundle).write_bytes(b"payload")
            shutil.copy2(cert_wasm, wasm_dir / "engine.wasm")
            write_fpr(dist, runtime_mode="release")

            exe = base / "OraeAevara.exe"
            exe.write_bytes(f"prefix-{entry_bundle}-suffix".encode("latin-1"))
            cargo_release = base / "target" / "release"
            cargo_release.mkdir(parents=True)
            fpr = json.loads((dist / ".orae-frontend-provenance.json").read_text(encoding="utf-8"))
            write_ter(exe, fpr, cargo_release_dir=cargo_release)

            fp = collect_embedded_frontend_fingerprint(
                dist_dir=dist,
                exe_path=exe,
                ter_file=cargo_release / ".orae-tauri-embed-stamp.json",
            )
            self.assertTrue(fp["tree_match"])
            self.assertTrue(fp["wasm_match"])
            self.assertTrue(fp["match"])
            self.assertEqual(fp["frontend_dist_hash"], fp["embedded_frontend_hash"])

    def test_verify_fails_when_staged_dist_mutated_after_embed(self) -> None:
        from release.embedded_frontend_cert import verify_embedded_frontend_certification
        from release.frontend_provenance import write_fpr, write_ter

        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            dist = base / "frontend" / "dist"
            entry_hex = "b" * 32
            entry_bundle = f"entry-{entry_hex}.js"
            js_dir = dist / "_expo" / "static" / "js" / "web"
            wasm_dir = dist / "assets" / "wasm"
            js_dir.mkdir(parents=True)
            wasm_dir.mkdir(parents=True)
            (dist / "index.html").write_text(
                f'<script src="{entry_bundle}"></script>',
                encoding="utf-8",
            )
            (js_dir / entry_bundle).write_bytes(b"payload")
            (wasm_dir / "engine.wasm").write_bytes(b"certified-wasm")
            write_fpr(dist, runtime_mode="release")

            exe = base / "tauri" / "OraeAevara.exe"
            exe.parent.mkdir(parents=True)
            exe.write_bytes(f"prefix-{entry_bundle}-suffix".encode("latin-1"))
            cargo_release = base / "target" / "release"
            cargo_release.mkdir(parents=True)
            fpr = json.loads((dist / ".orae-frontend-provenance.json").read_text(encoding="utf-8"))
            write_ter(exe, fpr, cargo_release_dir=cargo_release)
            shutil_copy_ter = base / "release" / "tauri_embed_stamp.json"
            shutil_copy_ter.parent.mkdir(parents=True)
            shutil_copy_ter.write_text(
                (cargo_release / ".orae-tauri-embed-stamp.json").read_text(encoding="utf-8"),
                encoding="utf-8",
            )

            # Simulate post-package WASM sync mutating on-disk frontend without rebuilding exe.
            (wasm_dir / "engine.wasm").write_bytes(b"new-certified-wasm-bytes")

            ok, errors, _fp = verify_embedded_frontend_certification(
                dist_dir=dist,
                exe_path=exe,
                ter_file=shutil_copy_ter,
                package_tree=base,
            )
            self.assertFalse(ok)
            self.assertTrue(any("tree hash" in err.lower() or "fpr" in err.lower() for err in errors))

    def test_verify_embedded_frontend_script_exists(self) -> None:
        script = ROOT / "scripts" / "verify_embedded_frontend.py"
        self.assertTrue(script.is_file())
        text = script.read_text(encoding="utf-8")
        self.assertIn("EMBEDDED_FRONTEND_CERTIFICATION_OK", text)


if __name__ == "__main__":
    unittest.main()
