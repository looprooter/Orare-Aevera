"""Phase 25.C2 — runtime adapter standardization tests."""

from __future__ import annotations

import json
import os
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

RELEASE_ENV = {
    "ORACLE_CALENDAR_MODE": "artifact",
    "ORAE_PRODUCT_RUNTIME": "release",
    "PYTHONPATH": str(ROOT),
}

DEV_ENV = {
    "ORACLE_CALENDAR_MODE": "artifact",
    "ORAE_PRODUCT_RUNTIME": "dev",
    "PYTHONPATH": str(ROOT),
}


def _subprocess_query(raw: dict, *, env: dict[str, str]) -> tuple[str, dict]:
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
    stdout = proc.stdout
    return stdout, json.loads(stdout)


class RuntimeAdapterC2Tests(unittest.TestCase):
    def setUp(self) -> None:
        from engine.runtime_selector import reset_runtime_cache

        reset_runtime_cache()

    def test_mode_switching_transport_paths(self) -> None:
        from engine.runtime_selector import get_runtime_engine, get_runtime_mode

        os.environ["ORAE_PRODUCT_RUNTIME"] = "dev"
        self.addCleanup(lambda: os.environ.pop("ORAE_PRODUCT_RUNTIME", None))
        from engine.runtime_selector import reset_runtime_cache

        reset_runtime_cache()
        dev_engine = get_runtime_engine()
        self.assertEqual(get_runtime_mode(), "dev")
        self.assertEqual(dev_engine.transport_path, "fastapi")
        self.assertEqual(dev_engine.mode, "dev")

        os.environ["ORAE_PRODUCT_RUNTIME"] = "release"
        reset_runtime_cache()
        release_engine = get_runtime_engine()
        self.assertEqual(get_runtime_mode(), "release")
        self.assertEqual(release_engine.transport_path, "embedded")
        self.assertEqual(release_engine.mode, "release")
        self.assertNotEqual(dev_engine.transport_path, release_engine.transport_path)

    def test_deterministic_canonical_serialization(self) -> None:
        payload = {"operation": "health"}
        env = {**os.environ, **RELEASE_ENV}
        stdout_a, body_a = _subprocess_query(payload, env=env)
        stdout_b, body_b = _subprocess_query(payload, env=env)
        self.assertEqual(stdout_a, stdout_b)
        self.assertTrue(body_a.get("ok"))
        self.assertEqual(body_a["metadata"]["deterministic_flag"], True)

        from engine.json_serializer import canonicalize_json

        self.assertEqual(stdout_a, canonicalize_json(body_a))

    def test_release_enforcement_blocks_direct_calendar_access(self) -> None:
        code = """
import sys
sys.path.insert(0, r'{root}')
from engine.calendar import get_calendar_now
try:
    get_calendar_now()
    raise SystemExit(0)
except RuntimeError as exc:
    if str(exc) == "Release runtime violation: invalid engine access":
        raise SystemExit(42)
    raise
""".format(root=ROOT)
        proc = subprocess.run(
            [sys.executable, "-c", code],
            env={**os.environ, **RELEASE_ENV},
            capture_output=True,
            text=True,
        )
        self.assertEqual(proc.returncode, 42, proc.stdout + proc.stderr)

    def test_wasm_placeholder_executes_when_built(self) -> None:
        from engine.runtime_wasm import WasmEngineRuntime
        from engine.wasm_bridge import assert_wasm_artifact_present

        try:
            assert_wasm_artifact_present()
        except Exception:
            self.skipTest("WASM artifact not built")

        runtime = WasmEngineRuntime()
        self.assertEqual(runtime.mode, "wasm")
        self.assertEqual(runtime.transport_path, "wasm")
        body = runtime.query({"op": "health", "params": {}})
        self.assertEqual(body["status"], "ok")

    def test_wasm_mode_query_returns_success_envelope(self) -> None:
        from engine.wasm_bridge import assert_wasm_artifact_present

        try:
            assert_wasm_artifact_present()
        except Exception:
            self.skipTest("WASM artifact not built")

        env = {
            **os.environ,
            "ORACLE_CALENDAR_MODE": "artifact",
            "ORAE_PRODUCT_RUNTIME": "wasm",
            "PYTHONPATH": str(ROOT),
        }
        proc = subprocess.run(
            [sys.executable, "-m", "engine.query"],
            cwd=ROOT,
            env=env,
            input=json.dumps({"operation": "health"}),
            capture_output=True,
            text=True,
            timeout=120,
        )
        self.assertEqual(proc.returncode, 0, proc.stderr or proc.stdout)
        body = json.loads(proc.stdout)
        self.assertEqual(body["status"], "ok")
        self.assertTrue(body.get("ok"))

    def test_legacy_op_bridge_still_works(self) -> None:
        env = {**os.environ, **DEV_ENV}
        _, body = _subprocess_query(
            {"op": "health", "params": {}},
            env=env,
        )
        self.assertTrue(body.get("ok"))
        self.assertEqual(body["result"]["status"], "ok")


if __name__ == "__main__":
    unittest.main()
