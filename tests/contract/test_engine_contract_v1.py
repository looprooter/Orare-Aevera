"""Engine Contract v1 — vector compliance and determinism tests."""

from __future__ import annotations

import json
import os
import subprocess
import sys
import unittest
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
VECTORS = ROOT / "tests" / "engine_contract" / "v1_vectors.json"


def _query(raw: dict, *, env: dict[str, str]) -> dict[str, Any]:
    proc = subprocess.run(
        [sys.executable, "-m", "engine.query"],
        cwd=ROOT,
        env=env,
        input=json.dumps(raw),
        capture_output=True,
        text=True,
        check=False,
        timeout=180,
    )
    assert proc.returncode == 0, proc.stderr or proc.stdout
    return json.loads(proc.stdout)


def _path_get(obj: Any, path: list[str]) -> Any:
    cur = obj
    for key in path:
        cur = cur[key]
    return cur


class EngineContractV1Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.env = os.environ.copy()
        cls.env["ORACLE_CALENDAR_MODE"] = "artifact"
        cls.env["PYTHONPATH"] = str(ROOT)
        cls.env["ORAE_PRODUCT_RUNTIME"] = "release"
        data = json.loads(VECTORS.read_text(encoding="utf-8"))
        cls.vectors = data["vectors"]
        cls.contract_version = data["contract_version"]
        assert cls.contract_version == "v1"

    def _assert_metadata(self, metadata: dict, expected: dict) -> None:
        for key, value in expected.items():
            self.assertEqual(metadata.get(key), value, f"metadata.{key}")

    def _run_assertions(self, vector: dict, body: dict) -> None:
        assertions = vector.get("assertions", {})
        self.assertEqual(body.get("status"), assertions.get("status", "ok"))
        self.assertIn("metadata", body)
        metadata = body["metadata"]
        self.assertTrue(metadata.get("deterministic_flag"), "deterministic_flag must be true")
        self.assertEqual(metadata.get("engine_contract_version"), "v1")

        if "metadata" in assertions:
            self._assert_metadata(metadata, assertions["metadata"])

        result = body.get("result")
        self.assertIsInstance(result, dict)

        for key in assertions.get("result_keys", []):
            self.assertIn(key, result, f"missing result key {key}")

        if "result_path_equals" in assertions:
            spec = assertions["result_path_equals"]
            self.assertEqual(_path_get(result, spec["path"]), spec["value"])

        if "result_contains" in assertions:
            spec = assertions["result_contains"]
            value = _path_get(result, spec["path"])
            self.assertIn(spec["substring"], str(value))

        if "result_equals" in assertions:
            for key, value in assertions["result_equals"].items():
                self.assertEqual(result.get(key), value, key)

        if assertions.get("deterministic_repeat"):
            second = _query(vector["input"], env=self.env)
            self.assertEqual(second.get("result"), result, vector["id"])

    def test_vectors_file_present(self) -> None:
        self.assertTrue(VECTORS.is_file())
        self.assertGreaterEqual(len(self.vectors), 5)

    def test_contract_vectors(self) -> None:
        for vector in self.vectors:
            with self.subTest(vector_id=vector["id"]):
                body = _query(vector["input"], env=self.env)
                self.assertTrue(body.get("ok"), body.get("error"))
                self._run_assertions(vector, body)

    def test_identical_outputs_for_same_input(self) -> None:
        payload = {"operation": "cosmology.live", "timestamp": 631152000.0}
        a = _query(payload, env=self.env)
        b = _query(payload, env=self.env)
        self.assertEqual(a["result"], b["result"])
        self.assertEqual(a["metadata"]["deterministic_flag"], True)

    def test_error_envelope(self) -> None:
        proc = subprocess.run(
            [sys.executable, "-m", "engine.query"],
            cwd=ROOT,
            env=self.env,
            input=json.dumps({"operation": "not.a.real.op"}),
            capture_output=True,
            text=True,
            check=False,
        )
        body = json.loads(proc.stdout)
        self.assertEqual(body["status"], "error")
        self.assertFalse(body.get("ok"))
        self.assertIn("metadata", body)


if __name__ == "__main__":
    unittest.main()
