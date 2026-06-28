"""Phase 25.C3 — WASM runtime mode routing and isolation tests."""

from __future__ import annotations

import json
import os
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

WASM_ENV = {
    "ORACLE_CALENDAR_MODE": "artifact",
    "ORAE_PRODUCT_RUNTIME": "wasm",
    "PYTHONPATH": str(ROOT),
}


class RuntimeModeWasmC3Tests(unittest.TestCase):
    def setUp(self) -> None:
        self._saved = os.environ.get("ORAE_PRODUCT_RUNTIME")
        os.environ["ORAE_PRODUCT_RUNTIME"] = "wasm"
        from engine.runtime_selector import reset_runtime_cache

        reset_runtime_cache()

    def tearDown(self) -> None:
        from engine.runtime_selector import reset_runtime_cache

        reset_runtime_cache()
        if self._saved is None:
            os.environ.pop("ORAE_PRODUCT_RUNTIME", None)
        else:
            os.environ["ORAE_PRODUCT_RUNTIME"] = self._saved

    def test_selector_returns_wasm_runtime(self) -> None:
        from engine.runtime_selector import get_runtime_engine, get_runtime_mode
        from engine.runtime_wasm import WasmEngineRuntime

        self.assertEqual(get_runtime_mode(), "wasm")
        engine = get_runtime_engine()
        self.assertIsInstance(engine, WasmEngineRuntime)
        self.assertEqual(engine.mode, "wasm")
        self.assertEqual(engine.transport_path, "wasm")

    def test_no_dev_transport_fallback(self) -> None:
        from engine.runtime_interface import DevEngineRuntime
        from engine.runtime_selector import get_runtime_engine

        engine = get_runtime_engine()
        self.assertNotIsInstance(engine, DevEngineRuntime)
        self.assertNotEqual(engine.transport_path, "fastapi")

    def test_wasm_execution_via_query_cli(self) -> None:
        from engine.wasm_bridge import assert_wasm_artifact_present

        try:
            assert_wasm_artifact_present()
        except Exception:
            self.skipTest("WASM artifact not built")

        proc = subprocess.run(
            [sys.executable, "-m", "engine.query"],
            cwd=ROOT,
            env={**os.environ, **WASM_ENV},
            input=json.dumps({"operation": "health"}),
            capture_output=True,
            text=True,
            timeout=120,
        )
        self.assertEqual(proc.returncode, 0, proc.stderr or proc.stdout)
        body = json.loads(proc.stdout)
        self.assertEqual(body["status"], "ok")
        self.assertTrue(body.get("ok"))

    def test_wasm_mode_blocks_ctypes_escape_module(self) -> None:
        code = """
import sys
sys.path.insert(0, r'{root}')
from engine.entrypoint_guard import assert_wasm_engine_purity
sys.modules['ctypes'] = object()
try:
    assert_wasm_engine_purity()
    raise SystemExit(0)
except RuntimeError as exc:
    if str(exc) == "WASM runtime violation: invalid engine access":
        raise SystemExit(42)
    raise
""".format(root=ROOT)
        proc = subprocess.run(
            [sys.executable, "-c", code],
            env={**os.environ, **WASM_ENV},
            capture_output=True,
            text=True,
        )
        self.assertEqual(proc.returncode, 42, proc.stdout + proc.stderr)

    def test_wasm_mode_blocks_fastapi_module(self) -> None:
        code = """
import sys
sys.path.insert(0, r'{root}')
sys.modules['fastapi'] = object()
from engine.entrypoint_guard import assert_wasm_engine_purity
try:
    assert_wasm_engine_purity()
    raise SystemExit(0)
except RuntimeError as exc:
    if str(exc) == "WASM runtime violation: invalid engine access":
        raise SystemExit(42)
    raise
""".format(root=ROOT)
        proc = subprocess.run(
            [sys.executable, "-c", code],
            env={**os.environ, **WASM_ENV},
            capture_output=True,
            text=True,
        )
        self.assertEqual(proc.returncode, 42, proc.stdout + proc.stderr)

    def test_wasm_runtime_query_executes(self) -> None:
        from engine.runtime_wasm import WasmEngineRuntime
        from engine.wasm_bridge import assert_wasm_artifact_present

        try:
            assert_wasm_artifact_present()
        except Exception:
            self.skipTest("WASM artifact not built")

        runtime = WasmEngineRuntime()
        body = runtime.query({"op": "health", "params": {}})
        self.assertEqual(body["status"], "ok")
        self.assertTrue(body.get("ok"))


if __name__ == "__main__":
    unittest.main()
