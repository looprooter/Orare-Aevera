"""Phase 25.C5 — mobile WASM integration verification."""

from __future__ import annotations

import json
import subprocess
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ASTRO = ROOT / "AstroApp"
WASM_ASSET = ASTRO / "assets" / "wasm" / "engine.wasm"
MANIFEST = ASTRO / "assets" / "wasmManifest.json"
FACADE_TS = ASTRO / "src" / "engine" / "facade.ts"
CONTRACT_CLIENT_TS = ASTRO / "src" / "engine" / "runtimeContractClient.ts"
EAS_JSON = ASTRO / "eas.json"


class MobileWasmC5Tests(unittest.TestCase):
    def test_staged_wasm_asset(self) -> None:
        self.assertTrue(
            WASM_ASSET.is_file(),
            "run scripts/stage_mobile_wasm.py to stage AstroApp/assets/wasm/engine.wasm",
        )

    def test_wasm_manifest(self) -> None:
        self.assertTrue(MANIFEST.is_file())
        manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
        self.assertEqual(manifest["contract_version"], "v1")
        self.assertIn("wasm_engine_sha256", manifest)

    def test_facade_routes_contract_client(self) -> None:
        text = FACADE_TS.read_text(encoding="utf-8")
        self.assertIn("getRuntimeContractClient", text)
        self.assertNotIn("queryEngine", text)
        self.assertNotIn("createEmbeddedEngine", text)

    def test_contract_client_has_no_http(self) -> None:
        text = CONTRACT_CLIENT_TS.read_text(encoding="utf-8")
        for token in ("fetch(", "getApiBaseUrl", "DevHttpTransport", "http://"):
            self.assertNotIn(token, text, f"forbidden token {token!r}")

    def test_eas_wasm_profiles(self) -> None:
        data = json.loads(EAS_JSON.read_text(encoding="utf-8"))
        for profile in ("preview", "production"):
            env = data["build"][profile]["env"]
            self.assertEqual(env["EXPO_PUBLIC_RUNTIME_MODE"], "wasm")
            prebuild = data["build"][profile].get("prebuildCommand", "")
            self.assertIn("stage_mobile_wasm.py", prebuild)

    def test_mobile_wasm_parity_script(self) -> None:
        if not WASM_ASSET.is_file():
            self.skipTest("WASM asset not staged")
        proc = subprocess.run(
            ["npm", "run", "test:wasm"],
            cwd=ASTRO,
            capture_output=True,
            text=True,
            shell=True,
            timeout=300,
        )
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        self.assertIn("MOBILE_WASM_PARITY_OK", proc.stdout)


if __name__ == "__main__":
    unittest.main()
