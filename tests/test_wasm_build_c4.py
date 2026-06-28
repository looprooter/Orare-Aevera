"""Phase 25.C4 — WASM build artifact validation."""

from __future__ import annotations

import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
WASM_PATH = ROOT / "dist" / "wasm" / "engine.wasm"


class WasmBuildC4Tests(unittest.TestCase):
    def test_wasm_artifact_exists(self) -> None:
        self.assertTrue(
            WASM_PATH.is_file(),
            f"missing {WASM_PATH} — run: poetry run python scripts/build_wasm_engine.py",
        )

    def test_wasm_engine_version_registered(self) -> None:
        from engine.engine_version import WASM_ENGINE_SHA256, WASM_ENGINE_VERSION

        self.assertEqual(WASM_ENGINE_VERSION, "1.0.0")
        self.assertIsNotNone(WASM_ENGINE_SHA256)
        assert WASM_ENGINE_SHA256 is not None
        self.assertEqual(len(WASM_ENGINE_SHA256), 64)

    def test_wasm_exports_engine_query(self) -> None:
        try:
            import wasmtime
        except ImportError:
            self.skipTest("wasmtime not installed — poetry install --with wasm")

        from engine.engine_version import WASM_ENGINE_SHA256
        import hashlib

        engine = wasmtime.Engine()
        module = wasmtime.Module.from_file(engine, str(WASM_PATH))
        if WASM_ENGINE_SHA256:
            digest = hashlib.sha256(WASM_PATH.read_bytes()).hexdigest()
            self.assertEqual(digest, WASM_ENGINE_SHA256)

        exports = module.exports
        export_names = {e.name for e in exports}
        self.assertIn("engine_query", export_names)
        self.assertIn("engine_query_output_ptr", export_names)
        self.assertIn("memory", export_names)

    def test_wasm_loadable_via_wasmtime(self) -> None:
        try:
            import wasmtime
        except ImportError:
            self.skipTest("wasmtime not installed — poetry install --with wasm")

        from engine.wasm_bridge import reset_wasm_cache, wasm_call_engine

        reset_wasm_cache()
        out = wasm_call_engine('{"op":"health","params":{}}')
        body = __import__("json").loads(out)
        self.assertEqual(body["status"], "ok")
        self.assertTrue(body.get("ok"))


if __name__ == "__main__":
    unittest.main()
