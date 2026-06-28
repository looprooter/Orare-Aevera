"""Phase 25.C4 — Python ↔ WASM cross-runtime parity enforcement."""

from __future__ import annotations

import json
import os
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
VECTORS = ROOT / "tests" / "engine_contract" / "v1_vectors.json"

RELEASE_ENV = {
    "ORACLE_CALENDAR_MODE": "artifact",
    "ORAE_PRODUCT_RUNTIME": "release",
    "PYTHONPATH": str(ROOT),
}


def _normalize_input(raw: dict) -> dict:
    from engine.contract_v1 import parse_contract_input

    return parse_contract_input(json.dumps(raw))


def _python_reference(req: dict) -> tuple[str, dict]:
    from engine.json_serializer import canonicalize_json
    from engine.runtime_interface import ReleaseEngineRuntime

    os.environ.update(RELEASE_ENV)
    resp = ReleaseEngineRuntime().query(req)
    canonical = canonicalize_json(resp)
    return canonical, resp


def _wasm_execution(req: dict) -> tuple[str, dict]:
    from engine.json_serializer import canonicalize_json
    from engine.runtime_wasm import validate_wasm_input
    from engine.wasm_bridge import reset_wasm_cache, wasm_call_engine

    os.environ["ORAE_PRODUCT_RUNTIME"] = "wasm"
    reset_wasm_cache()
    validated = validate_wasm_input(req)
    canonical_in = canonicalize_json(validated)
    canonical_out = wasm_call_engine(canonical_in)
    return canonical_out, json.loads(canonical_out)


class WasmParityC4Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.vectors = json.loads(VECTORS.read_text(encoding="utf-8"))["vectors"]
        from engine.wasm_bridge import assert_wasm_artifact_present

        assert_wasm_artifact_present()

    def test_parity_all_contract_vectors(self) -> None:
        from engine.runtime_wasm import parity_test_hook

        for vector in self.vectors:
            with self.subTest(vector_id=vector["id"]):
                req = _normalize_input(vector["input"])
                py_canonical, py_body = _python_reference(req)
                wasm_canonical, wasm_body = _wasm_execution(req)

                self.assertEqual(wasm_canonical, py_canonical)
                self.assertEqual(wasm_body.get("status"), py_body.get("status"))
                self.assertEqual(wasm_body.get("metadata"), py_body.get("metadata"))

                report = parity_test_hook(python_output=py_body, wasm_output=wasm_body)
                self.assertTrue(report["execution_parity"], vector["id"])


if __name__ == "__main__":
    unittest.main()
