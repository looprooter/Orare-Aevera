"""Phase 25.C7 — installer artifact validation tests."""

from __future__ import annotations

import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


class InstallerConfigC7Tests(unittest.TestCase):
    def test_installer_config_fields(self) -> None:
        from release.installer_config import SUPPORTED_PLATFORMS, load_installer_config

        config = load_installer_config()
        self.assertEqual(config.product_name, "Orae Aevara")
        self.assertEqual(config.engine_contract_version, "v1")
        self.assertEqual(config.calendar_artifact_id, "calendar_v1-1-1")
        self.assertIn("windows", config.supported_platforms)
        self.assertIn("android", SUPPORTED_PLATFORMS)
        self.assertTrue(config.version)

    def test_installer_naming_conventions(self) -> None:
        from release.installer_config import load_installer_config

        config = load_installer_config()
        self.assertTrue(config.windows_setup_name().endswith(".exe"))
        self.assertTrue(config.linux_appimage_name().endswith(".AppImage"))
        self.assertTrue(config.android_apk_name().endswith(".apk"))
        self.assertTrue(config.ios_ipa_name().endswith(".ipa"))


class InstallerAssetsC7Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        wasm = ROOT / "dist" / "wasm" / "engine.wasm"
        if not wasm.is_file():
            raise unittest.SkipTest("WASM engine not built — run build_wasm_engine.py")

    def test_embed_and_verify_staging_assets(self) -> None:
        import tempfile

        from release.installer_assets import embed_installer_assets, verify_embedded_assets

        with tempfile.TemporaryDirectory() as tmp:
            package = Path(tmp)
            embed_installer_assets(package)
            errors = verify_embedded_assets(package)
            self.assertEqual(errors, [])

            release_dir = package / "release"
            self.assertTrue((release_dir / "wasm" / "engine.wasm").is_file())
            self.assertTrue((release_dir / "release_manifest.json").is_file())
            self.assertTrue((release_dir / "signature.txt").is_file())
            self.assertTrue((release_dir / "OFFLINE_ONLY.flag").is_file())


class MobileReleaseConfigC7Tests(unittest.TestCase):
    def test_eas_wasm_only_profiles(self) -> None:
        eas = json.loads((ROOT / "AstroApp" / "eas.json").read_text(encoding="utf-8"))
        for profile in ("preview", "production"):
            env = eas["build"][profile]["env"]
            self.assertEqual(env["EXPO_PUBLIC_RUNTIME_MODE"], "wasm")
            self.assertEqual(env.get("EXPO_NO_DOTENV"), "1")
            prebuild = eas["build"][profile]["prebuildCommand"]
            self.assertIn("stage_mobile_wasm.py", prebuild)

    def test_offline_guard_ios_present(self) -> None:
        path = ROOT / "AstroApp" / "src" / "engine" / "offlineGuardIOS.ts"
        self.assertTrue(path.is_file())
        text = path.read_text(encoding="utf-8")
        self.assertIn("installOfflineFetchGuard", text)
        self.assertIn("isWasmRuntime", text)
        self.assertIn("enforceIOSOfflineRuntime", text)


class DistArtifactsC7Tests(unittest.TestCase):
    def test_release_tree_installer_config_when_staged(self) -> None:
        from release.constants import product_release_version, release_tree_root

        tree = release_tree_root(product_release_version())
        if not tree.is_dir():
            self.skipTest("release tree not staged")
        meta = tree / "installer_config.json"
        self.assertTrue(meta.is_file())
        data = json.loads(meta.read_text(encoding="utf-8"))
        self.assertEqual(data["engine_contract_version"], "v1")

    def test_android_release_metadata_when_present(self) -> None:
        from release.installer_config import android_output_dir

        android_dir = android_output_dir()
        if not android_dir.is_dir():
            self.skipTest("android release not built")
        manifest = android_dir / "release_manifest.json"
        signature = android_dir / "signature.txt"
        wasm = android_dir / "engine.wasm"
        if manifest.is_file():
            self.assertTrue(signature.is_file())
        if wasm.is_file():
            mobile = ROOT / "AstroApp" / "assets" / "wasm" / "engine.wasm"
            if mobile.is_file():
                self.assertEqual(wasm.read_bytes(), mobile.read_bytes())

    def test_windows_staging_embeds_wasm_when_built(self) -> None:
        from release.installer_config import windows_staging_dir
        from release.installer_assets import verify_embedded_assets

        staging = windows_staging_dir()
        if not staging.is_dir():
            self.skipTest("Windows staging not built")
        wasm = staging / "release" / "wasm" / "engine.wasm"
        if not wasm.is_file():
            self.skipTest("Windows staging missing embedded WASM")
        errors = verify_embedded_assets(staging)
        self.assertEqual(errors, [])


if __name__ == "__main__":
    unittest.main()
