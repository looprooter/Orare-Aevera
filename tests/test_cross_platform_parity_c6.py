"""Phase 25.C6 — cross-platform engine output parity gate."""

from __future__ import annotations

import json
import os
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
VECTORS = ROOT / "tests" / "engine_contract" / "v1_vectors.json"
WASM_DIST = ROOT / "dist" / "wasm" / "engine.wasm"
MOBILE_WASM = ROOT / "AstroApp" / "assets" / "wasm" / "engine.wasm"

RELEASE_ENV = {
    "ORACLE_CALENDAR_MODE": "artifact",
    "ORAE_PRODUCT_RUNTIME": "release",
    "PYTHONPATH": str(ROOT),
}


def _normalize_input(raw: dict) -> dict:
    from engine.contract_v1 import parse_contract_input

    return parse_contract_input(json.dumps(raw))


def _python_canonical(req: dict) -> str:
    from engine.json_serializer import canonicalize_json
    from engine.runtime_interface import ReleaseEngineRuntime

    os.environ.update(RELEASE_ENV)
    return canonicalize_json(ReleaseEngineRuntime().query(req))


def _wasm_canonical(req: dict, *, wasm_path: Path | None = None) -> str:
    from engine.json_serializer import canonicalize_json
    from engine.runtime_wasm import validate_wasm_input
    from engine.wasm_bridge import (
        reset_wasm_cache,
        set_wasm_artifact_path_override,
        wasm_call_engine,
    )

    os.environ["ORAE_PRODUCT_RUNTIME"] = "wasm"
    set_wasm_artifact_path_override(wasm_path)
    reset_wasm_cache()
    try:
        validated = validate_wasm_input(req)
        key = canonicalize_json(validated)
        return wasm_call_engine(key)
    finally:
        set_wasm_artifact_path_override(None)
        reset_wasm_cache()


class CrossPlatformParityC6Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.vectors = json.loads(VECTORS.read_text(encoding="utf-8"))["vectors"]
        from engine.wasm_bridge import assert_wasm_artifact_present

        assert_wasm_artifact_present()

    def test_python_wasm_desktop_parity(self) -> None:
        for vector in self.vectors:
            with self.subTest(vector_id=vector["id"], runtime="desktop_wasm"):
                req = _normalize_input(vector["input"])
                py = _python_canonical(req)
                wasm = _wasm_canonical(req)
                self.assertEqual(wasm, py)

    def test_python_mobile_wasm_parity(self) -> None:
        if not MOBILE_WASM.is_file():
            self.skipTest("mobile WASM not staged")
        for vector in self.vectors:
            with self.subTest(vector_id=vector["id"], runtime="mobile_wasm"):
                req = _normalize_input(vector["input"])
                py = _python_canonical(req)
                mobile = _wasm_canonical(req, wasm_path=MOBILE_WASM)
                self.assertEqual(mobile, py)

    def test_dist_and_mobile_wasm_binary_identity(self) -> None:
        if not MOBILE_WASM.is_file():
            self.skipTest("mobile WASM not staged")
        from release.hash_utils import sha256_file

        self.assertEqual(sha256_file(WASM_DIST), sha256_file(MOBILE_WASM))

    def test_envelope_fields_across_runtimes(self) -> None:
        req = _normalize_input({"operation": "health"})
        py_raw = _python_canonical(req)
        wasm_raw = _wasm_canonical(req)
        py_body = json.loads(py_raw)
        wasm_body = json.loads(wasm_raw)
        self.assertEqual(wasm_body["status"], py_body["status"])
        self.assertEqual(wasm_body["metadata"], py_body["metadata"])
        self.assertTrue(wasm_body["metadata"]["deterministic_flag"])


if __name__ == "__main__":
    unittest.main()
