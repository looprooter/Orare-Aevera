"""Phase 25.4 — macOS Tauri packaging configuration tests."""

from __future__ import annotations

import json
import plistlib
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


class MacosPackagingConfigTests(unittest.TestCase):
    def test_build_macos_script_exists(self) -> None:
        script = ROOT / "packaging" / "macos" / "build_macos.sh"
        self.assertTrue(script.is_file())
        text = script.read_text(encoding="utf-8")
        self.assertIn("npm run tauri:build", text)
        self.assertIn("ORAE_PRODUCT_RUNTIME=release", text)
        self.assertIn("verify_macos_tauri_build.py", text)

    def test_verify_script_exists(self) -> None:
        self.assertTrue((ROOT / "scripts" / "verify_macos_tauri_build.py").is_file())

    def test_tauri_conf_macos_settings(self) -> None:
        conf = json.loads((ROOT / "tauri" / "src-tauri" / "tauri.conf.json").read_text(encoding="utf-8"))
        self.assertEqual(conf["identifier"], "com.oraeaevara.desktop")
        self.assertEqual(conf["productName"], "Orae Aevara")
        self.assertEqual(conf["build"]["devUrl"], "http://127.0.0.1:8000/")
        self.assertEqual(conf["app"]["windows"][0]["url"], "index.html")
        self.assertEqual(conf["app"]["windows"][0]["width"], 1200)
        self.assertEqual(conf["app"]["windows"][0]["height"], 800)
        self.assertEqual(conf["bundle"]["category"], "Utility")
        self.assertIn("macOS", conf["bundle"])
        icons = conf["bundle"]["icon"]
        self.assertIn("icons/icon.icns", icons)

    def test_generate_icons_has_icns_pipeline(self) -> None:
        text = (ROOT / "scripts" / "generate_tauri_icons.py").read_text(encoding="utf-8")
        self.assertIn("icon.icns", text)
        self.assertIn("iconutil", text)
        self.assertIn("icon.ico", text)


class MacosVerifyScriptTests(unittest.TestCase):
    def test_verify_mock_app_bundle(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            dist = Path(tmp)
            app = dist / "Orae Aevara.app"
            contents = app / "Contents"
            macos = contents / "MacOS"
            resources = contents / "Resources"
            macos.mkdir(parents=True)
            resources.mkdir(parents=True)

            plist = {
                "CFBundleIdentifier": "com.oraeaevara.desktop",
                "CFBundleName": "Orae Aevara",
            }
            (contents / "Info.plist").write_bytes(plistlib.dumps(plist))
            (macos / "orae-aevara").write_text("Orae Aevara WASM shell", encoding="utf-8")
            wasm_dir = resources / "assets" / "wasm"
            wasm_dir.mkdir(parents=True)
            (wasm_dir / "engine.wasm").write_bytes(b"\x00asm\x01\x00\x00\x00")
            (resources / "index.html").write_text("<html></html>", encoding="utf-8")
            (resources / "observatory.html").write_text("<html></html>", encoding="utf-8")

            proc = subprocess.run(
                [sys.executable, str(ROOT / "scripts" / "verify_macos_tauri_build.py"), str(dist)],
                cwd=ROOT,
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
            self.assertIn("MACOS_TAURI_OK", proc.stdout)


if __name__ == "__main__":
    unittest.main()
