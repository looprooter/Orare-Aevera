"""Phase 25.C3 — WASM parity test framework (structure + reference baseline)."""

from __future__ import annotations

import json
import os
import unittest
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
VECTORS = ROOT / "tests" / "engine_contract" / "v1_vectors.json"

RELEASE_ENV = {
    "ORACLE_CALENDAR_MODE": "artifact",
    "ORAE_PRODUCT_RUNTIME": "release",
    "PYTHONPATH": str(ROOT),
}

WASM_ENV = {
    "ORACLE_CALENDAR_MODE": "artifact",
    "ORAE_PRODUCT_RUNTIME": "wasm",
    "PYTHONPATH": str(ROOT),
}


def _normalize_input(raw: dict) -> dict[str, Any]:
    from engine.contract_v1 import parse_contract_input

    return parse_contract_input(json.dumps(raw))


def _run_python_reference(req: dict[str, Any]) -> dict[str, Any]:
    os.environ.update(RELEASE_ENV)
    from engine.runtime_interface import ReleaseEngineRuntime
    from engine.runtime_selector import reset_runtime_cache

    reset_runtime_cache()
    runtime = ReleaseEngineRuntime()
    return runtime.query(req)


def _run_wasm_stub(req: dict[str, Any]) -> dict[str, Any]:
    os.environ.update(WASM_ENV)
    from engine.runtime_selector import reset_runtime_cache
    from engine.runtime_wasm import WasmEngineRuntime

    reset_runtime_cache()
    runtime = WasmEngineRuntime()
    return runtime.query(req)


class WasmParityC3Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.vectors = json.loads(VECTORS.read_text(encoding="utf-8"))["vectors"]
        cls._saved_runtime = os.environ.get("ORAE_PRODUCT_RUNTIME")

    @classmethod
    def tearDownClass(cls) -> None:
        if cls._saved_runtime is None:
            os.environ.pop("ORAE_PRODUCT_RUNTIME", None)
        else:
            os.environ["ORAE_PRODUCT_RUNTIME"] = cls._saved_runtime
        from engine.runtime_selector import reset_runtime_cache

        reset_runtime_cache()

    def setUp(self) -> None:
        from engine.runtime_selector import reset_runtime_cache

        reset_runtime_cache()

    def test_wasm_entry_contract_loads(self) -> None:
        from engine.runtime_wasm import load_wasm_entry_contract

        contract = load_wasm_entry_contract()
        self.assertEqual(contract["contract_version"], "v1")
        self.assertIn("serialization", contract)
        self.assertIn("forbidden_capabilities", contract)
        self.assertTrue(contract["serialization"]["sort_keys"])

    def test_wasm_bridge_executes_health(self) -> None:
        from engine.wasm_bridge import assert_wasm_artifact_present, reset_wasm_cache, wasm_call_engine

        try:
            assert_wasm_artifact_present()
        except Exception:
            self.skipTest("WASM artifact not built")
        reset_wasm_cache()
        out = wasm_call_engine('{"op":"health","params":{}}')
        body = json.loads(out)
        self.assertEqual(body["status"], "ok")

    def test_parity_vectors_python_reference(self) -> None:
        from engine.runtime_wasm import parity_test_hook, validate_wasm_input

        for vector in self.vectors:
            with self.subTest(vector_id=vector["id"]):
                req = _normalize_input(vector["input"])
                validate_wasm_input(req)
                python_out = _run_python_reference(req)
                report = parity_test_hook(python_output=python_out, wasm_output=None)
                self.assertTrue(report["python_structure_valid"])
                self.assertFalse(report["execution_parity"])
                self.assertEqual(python_out.get("status"), vector["assertions"].get("status", "ok"))

    def test_parity_vectors_wasm_execution(self) -> None:
        from engine.runtime_wasm import validate_wasm_input
        from engine.wasm_bridge import assert_wasm_artifact_present

        try:
            assert_wasm_artifact_present()
        except Exception:
            self.skipTest("WASM artifact not built")

        for vector in self.vectors:
            with self.subTest(vector_id=vector["id"]):
                req = _normalize_input(vector["input"])
                validate_wasm_input(req)
                wasm_out = _run_wasm_stub(req)
                self.assertEqual(wasm_out.get("status"), "ok")

    def test_parity_hook_structure_report(self) -> None:
        from engine.runtime_wasm import parity_test_hook

        req = _normalize_input({"operation": "health"})
        python_out = _run_python_reference(req)
        report = parity_test_hook(python_output=python_out)
        self.assertEqual(report["phase"], "C4")


if __name__ == "__main__":
    unittest.main()
