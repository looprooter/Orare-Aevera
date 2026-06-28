"""Phase 26C P0 — universal WASM runtime conversion verification."""

from __future__ import annotations

import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


class UniversalWasmRuntimeP0Tests(unittest.TestCase):
    def test_runtime_selector_release_routes_wasm(self) -> None:
        import os

        from engine.runtime_selector import get_runtime_engine, get_runtime_mode, reset_runtime_cache

        os.environ["ORAE_PRODUCT_RUNTIME"] = "release"
        self.addCleanup(lambda: os.environ.pop("ORAE_PRODUCT_RUNTIME", None))
        reset_runtime_cache()
        runtime = get_runtime_engine()
        self.assertEqual(get_runtime_mode(), "release")
        self.assertEqual(runtime.transport_path, "wasm")
        self.assertEqual(runtime.mode, "release")

    def test_tauri_main_has_no_python_engine_subprocess(self) -> None:
        text = (ROOT / "tauri" / "src-tauri" / "src" / "main.rs").read_text(encoding="utf-8")
        forbidden = ("engine.query", "Command::new", "python", "Stdio")
        for token in forbidden:
            self.assertNotIn(token, text, f"main.rs must not contain {token!r}")

    def test_tauri_engine_guard_has_no_ipc_execution(self) -> None:
        text = (ROOT / "tauri" / "src-tauri" / "src" / "engine_guard.rs").read_text(
            encoding="utf-8"
        )
        self.assertNotIn("engine_query", text)
        self.assertIn("validate_engine_request", text)

    def test_core_ts_wasm_only_production(self) -> None:
        text = (ROOT / "AstroApp" / "src" / "engine" / "core.ts").read_text(encoding="utf-8")
        self.assertIn("createWasmMobileEngine", text)
        self.assertNotIn("createEmbeddedEngine", text)
        self.assertNotIn("embeddedTransport", text)

    def test_release_package_excludes_api_directory(self) -> None:
        win_pkg = (ROOT / "scripts" / "build_orae_aevara_package.py").read_text(encoding="utf-8")
        linux_pkg = (ROOT / "scripts" / "linux_package_common.py").read_text(encoding="utf-8")
        self.assertNotIn('_copy_tree(ROOT / "api"', win_pkg)
        self.assertNotIn('_copy_tree(ROOT / "api"', linux_pkg)

    def test_packaged_entrypoints_force_release_wasm(self) -> None:
        bat = (ROOT / "packaging" / "launchers" / "OraeAevara.bat").read_text(encoding="utf-8")
        sh = (ROOT / "packaging" / "launchers" / "OraeAevara.sh").read_text(encoding="utf-8")
        win_pkg = (ROOT / "scripts" / "build_orae_aevara_package.py").read_text(encoding="utf-8")
        linux_pkg = (ROOT / "scripts" / "linux_package_common.py").read_text(encoding="utf-8")
        self.assertIn("ORAE_PRODUCT_RUNTIME=release", bat)
        self.assertIn("ORAE_UI_MODE=tauri", bat)
        self.assertIn("ORAE_PRODUCT_RUNTIME=release", sh)
        self.assertIn("ORAE_UI_MODE=tauri", sh)
        self.assertIn("write_sealed_entrypoints", win_pkg)
        self.assertIn("write_sealed_entrypoints", linux_pkg)

    def test_launcher_release_does_not_invoke_engine_query(self) -> None:
        text = (ROOT / "scripts" / "orae_aevara_launcher.py").read_text(encoding="utf-8")
        self.assertNotIn('"-m", "engine.query"', text)
        self.assertIn("_verify_wasm_frontend_assets", text)
        self.assertIn("_launch_embedded_tauri_binary", text)
        release_block = text.split("def cmd_start_release")[1].split("def cmd_start")[0]
        self.assertNotIn("_ensure_tauri_npm_deps", release_block)

    def test_static_frontend_stages_wasm_for_desktop(self) -> None:
        text = (ROOT / "scripts" / "build_static_frontend.py").read_text(encoding="utf-8")
        self.assertIn("_stage_wasm_in_export", text)
        self.assertIn('"assets" / "wasm"', text)
        self.assertIn("engine.wasm", text)

    def test_embedded_transport_removed(self) -> None:
        path = ROOT / "AstroApp" / "src" / "engine" / "embeddedTransport.ts"
        self.assertFalse(path.is_file(), "embeddedTransport.ts must be removed (Phase 26E.2)")
        module_dir = ROOT / "AstroApp" / "modules" / "orae-engine"
        self.assertFalse(module_dir.is_dir(), "orae-engine Expo module must be removed (Phase 26E.2)")


if __name__ == "__main__":
    unittest.main()
