"""Phase 25.C3 — WASM contract vector schema and serialization stability."""

from __future__ import annotations

import json
import os
import subprocess
import sys
import unittest
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
VECTORS = ROOT / "tests" / "engine_contract" / "v1_vectors.json"
WASM_CONTRACT = ROOT / "engine" / "wasm_entry_contract.json"

RELEASE_ENV = {
    "ORACLE_CALENDAR_MODE": "artifact",
    "ORAE_PRODUCT_RUNTIME": "release",
    "PYTHONPATH": str(ROOT),
}


def _python_query(raw: dict) -> tuple[str, dict[str, Any]]:
    proc = subprocess.run(
        [sys.executable, "-m", "engine.query"],
        cwd=ROOT,
        env={**os.environ, **RELEASE_ENV},
        input=json.dumps(raw),
        capture_output=True,
        text=True,
        timeout=180,
    )
    assert proc.returncode == 0, proc.stderr or proc.stdout
    return proc.stdout, json.loads(proc.stdout)


class WasmContractVectorsTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.vectors = json.loads(VECTORS.read_text(encoding="utf-8"))["vectors"]
        cls.wasm_contract = json.loads(WASM_CONTRACT.read_text(encoding="utf-8"))

    def test_wasm_contract_matches_v1_contract_version(self) -> None:
        self.assertEqual(self.wasm_contract["contract_version"], "v1")

    def test_wasm_contract_forbids_escape_capabilities(self) -> None:
        forbidden = set(self.wasm_contract["forbidden_capabilities"])
        self.assertIn("http_access", forbidden)
        self.assertIn("filesystem_access", forbidden)
        self.assertIn("python_engine_fallback_in_wasm_mode", forbidden)
        self.assertIn("fastapi_transport", forbidden)

    def test_vectors_schema_and_metadata(self) -> None:
        from engine.runtime_wasm import validate_wasm_input, validate_wasm_output

        for vector in self.vectors:
            with self.subTest(vector_id=vector["id"]):
                req = validate_wasm_input(vector["input"])
                _, body = _python_query(vector["input"])
                validate_wasm_output(body)
                self.assertTrue(body["metadata"]["deterministic_flag"])
                self.assertEqual(body["metadata"]["engine_contract_version"], "v1")
                if "metadata" in vector.get("assertions", {}):
                    for key, value in vector["assertions"]["metadata"].items():
                        self.assertEqual(body["metadata"].get(key), value, key)
                self.assertIn("op", req)

    def test_canonical_serialization_stable_per_vector(self) -> None:
        from engine.json_serializer import canonicalize_json

        for vector in self.vectors:
            with self.subTest(vector_id=vector["id"]):
                stdout_a, body_a = _python_query(vector["input"])
                stdout_b, body_b = _python_query(vector["input"])
                self.assertEqual(stdout_a, stdout_b)
                self.assertEqual(stdout_a, canonicalize_json(body_a))
                self.assertEqual(body_a, body_b)

    def test_wasm_stub_input_validator_accepts_all_vectors(self) -> None:
        from engine.runtime_wasm import validate_wasm_input

        for vector in self.vectors:
            with self.subTest(vector_id=vector["id"]):
                normalized = validate_wasm_input(vector["input"])
                self.assertIn("op", normalized)
                self.assertIsInstance(normalized["params"], dict)


if __name__ == "__main__":
    unittest.main()
