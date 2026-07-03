"""Tests for Phase CLEAN-11 canonical install root guards."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


class CanonicalInstallTests(unittest.TestCase):
    def test_canonical_program_files_root(self) -> None:
        from release.canonical_install import (
            CANONICAL_INSTALL_ROOT,
            is_canonical_install_root,
            is_non_canonical_install_root,
        )

        self.assertTrue(is_canonical_install_root(CANONICAL_INSTALL_ROOT))
        self.assertTrue(is_canonical_install_root(r"C:\Program Files\Orae Aevara\\"))
        self.assertFalse(is_canonical_install_root(r"C:\Users\Omar\Code\OraeAevara\dist\test_install_clean"))
        self.assertTrue(
            is_non_canonical_install_root(r"C:\Users\Omar\Code\OraeAevara\dist\test_install_clean")
        )

    def test_write_and_validate_install_manifest(self) -> None:
        from release.frontend_provenance import write_fpr
        from release.install_manifest import (
            materialize_canonical_wasm_copy,
            validate_staged_installation,
            write_install_manifest,
        )

        with tempfile.TemporaryDirectory() as tmp:
            package = Path(tmp) / "pkg"
            dist = package / "frontend" / "dist"
            js_dir = dist / "_expo" / "static" / "js" / "web"
            js_dir.mkdir(parents=True)
            entry = "e" * 32
            entry_bundle = f"entry-{entry}.js"
            (dist / "index.html").write_text(
                f'<script src="{entry_bundle}"></script>',
                encoding="utf-8",
            )
            (js_dir / entry_bundle).write_bytes(b"console.log('ok');")
            write_fpr(dist, runtime_mode="release")
            (package / "OraeAevara.exe").write_bytes(b"launcher")
            (package / "tauri").mkdir()
            (package / "tauri" / "OraeAevara.exe").write_bytes(b"tauri")

            # wasm copy requires certified dist/wasm in repo — skip if missing in minimal env
            try:
                materialize_canonical_wasm_copy(package)
            except FileNotFoundError:
                self.skipTest("certified dist/wasm/engine.wasm not built in this environment")

            write_install_manifest(package)
            errors = validate_staged_installation(package)
            self.assertEqual(errors, [], errors)


if __name__ == "__main__":
    unittest.main()
