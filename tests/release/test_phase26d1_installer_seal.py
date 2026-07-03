"""Phase 26D.1 — installer self-contained hard seal verification tests."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


class InstallerSealD1Tests(unittest.TestCase):
    def test_build_scripts_use_sealed_desktop_tree(self) -> None:
        win_pkg = (ROOT / "scripts" / "build_orae_aevara_package.py").read_text(encoding="utf-8")
        linux_pkg = (ROOT / "scripts" / "linux_package_common.py").read_text(encoding="utf-8")
        for text in (win_pkg, linux_pkg):
            self.assertIn("copy_desktop_tree_into", text)
            self.assertIn("verify_installer_seal", text)
            self.assertNotIn('_copy_tree(ROOT / "api"', text)
            self.assertNotIn("runtime/venv", text)

    def test_windows_launcher_cs_uses_embedded_tauri(self) -> None:
        cs = (ROOT / "packaging" / "windows" / "OraeAevaraLauncher.cs").read_text(encoding="utf-8")
        self.assertIn("tauri", cs)
        self.assertIn("OraeAevara.exe", cs)
        self.assertIn("ORAE_PRODUCT_RUNTIME", cs)
        self.assertNotIn("python.exe", cs)
        self.assertNotIn("orae_aevara_launcher.py", cs)

    def test_release_launcher_uses_embedded_binary_not_npm(self) -> None:
        launcher = (ROOT / "scripts" / "orae_aevara_launcher.py").read_text(encoding="utf-8")
        release_block = launcher.split("def cmd_start_release")[1].split("def cmd_start")[0]
        self.assertIn("_launch_embedded_tauri_binary", release_block)
        self.assertNotIn("_ensure_tauri_npm_deps", release_block)
        self.assertNotIn("_launch_tauri_shell", release_block)

    def test_packaged_bat_launches_tauri_binary(self) -> None:
        bat = (ROOT / "packaging" / "launchers" / "OraeAevara.bat").read_text(encoding="utf-8")
        win_pkg = (ROOT / "scripts" / "build_orae_aevara_package.py").read_text(encoding="utf-8")
        self.assertIn("ORAE_PRODUCT_RUNTIME=release", bat)
        self.assertIn("ORAE_UI_MODE=tauri", bat)
        self.assertIn("WINDOWS_EXE_NAME", bat)
        self.assertIn('tauri\\{WINDOWS_EXE_NAME}', bat)
        self.assertIn("write_sealed_entrypoints", win_pkg)

    def test_inno_installer_cleans_stale_expo_bundles_on_upgrade(self) -> None:
        iss = (ROOT / "packaging" / "windows" / "OraeAevara.iss").read_text(encoding="utf-8")
        self.assertIn("[InstallDelete]", iss)
        self.assertIn("frontend\\dist\\_expo\\static\\js\\web", iss)
        self.assertIn("filesandordirs", iss)

    def test_verify_installer_seal_accepts_minimal_tree(self) -> None:
        import sys

        from release.frontend_provenance import (
            copy_provenance_into_release,
            write_fpr,
            write_ter,
        )
        from release.installer_assets import embed_installer_assets

        sys.path.insert(0, str(ROOT / "scripts"))
        from tauri_bundle import UNIX_BIN_NAME, WINDOWS_EXE_NAME, verify_installer_seal

        bin_name = WINDOWS_EXE_NAME if __import__("sys").platform == "win32" else UNIX_BIN_NAME
        entry_hex = "a" * 32
        entry_bundle = f"entry-{entry_hex}.js"
        with tempfile.TemporaryDirectory() as tmp:
            tree = Path(tmp)
            (tree / "tauri").mkdir()
            exe = tree / "tauri" / bin_name
            exe.write_bytes(f"shell-{entry_bundle}".encode("latin-1"))
            frontend = tree / "frontend" / "dist"
            wasm = frontend / "assets" / "wasm"
            js_dir = frontend / "_expo" / "static" / "js" / "web"
            js_dir.mkdir(parents=True)
            wasm.mkdir(parents=True)
            (frontend / "index.html").write_text(
                f'<html><script src="{entry_bundle}"></script></html>',
                encoding="utf-8",
            )
            (js_dir / entry_bundle).write_bytes(b"\x00js")
            (wasm / "engine.wasm").write_bytes(b"\x00asm")
            write_fpr(frontend, runtime_mode="release")
            cargo_release = tree / "cargo_release"
            cargo_release.mkdir()
            fpr = __import__("json").loads(
                (frontend / ".orae-frontend-provenance.json").read_text(encoding="utf-8")
            )
            write_ter(exe, fpr, cargo_release_dir=cargo_release)
            (tree / "assets").mkdir()
            (tree / "assets" / "engine.wasm").write_bytes(b"\x00asm")
            embed_installer_assets(tree)
            copy_provenance_into_release(tree, dist_dir=frontend, cargo_release_dir=cargo_release)
            (tree / "OFFLINE_ONLY.flag").write_text("offline_only=1\n", encoding="utf-8")

            errors = verify_installer_seal(tree)
            self.assertEqual(errors, [], errors)

    def test_verify_installer_seal_rejects_api_leak(self) -> None:
        import sys

        sys.path.insert(0, str(ROOT / "scripts"))
        from tauri_bundle import verify_installer_seal

        with tempfile.TemporaryDirectory() as tmp:
            tree = Path(tmp)
            api = tree / "runtime" / "api"
            api.mkdir(parents=True)
            (api / "server.py").write_text("# leak", encoding="utf-8")
            errors = verify_installer_seal(tree)
            self.assertTrue(any("runtime/api" in err or "api" in err for err in errors))

    def test_stage_release_tree_includes_desktop_tauri(self) -> None:
        text = (ROOT / "scripts" / "stage_release_tree.py").read_text(encoding="utf-8")
        self.assertIn("desktop-tauri", text)
        self.assertIn('"desktop-tauri"', text)

    def test_ci_gate_includes_d1_tests(self) -> None:
        text = (ROOT / "scripts" / "ci_release_gate.py").read_text(encoding="utf-8")
        self.assertIn("test_phase26d1_installer_seal.py", text)
        self.assertIn("FRONTEND PROVENANCE", text)

    def test_build_release_all_stages_tauri(self) -> None:
        text = (ROOT / "scripts" / "build_release_all.py").read_text(encoding="utf-8")
        self.assertIn("build_tauri_release.py", text)


if __name__ == "__main__":
    unittest.main()
