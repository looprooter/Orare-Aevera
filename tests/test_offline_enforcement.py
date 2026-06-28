"""Phase 25.2 — offline purity enforcement tests."""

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


class ReleaseGuardTests(unittest.TestCase):
    def test_forbidden_fastapi_module_blocked_in_release(self) -> None:
        code = """
import sys
sys.path.insert(0, r'{root}')
sys.modules['fastapi'] = object()
from engine.entrypoint_guard import assert_release_engine_purity
try:
    assert_release_engine_purity()
    raise SystemExit(0)
except RuntimeError:
    raise SystemExit(42)
""".format(root=ROOT)
        proc = subprocess.run(
            [sys.executable, "-c", code],
            env={**os.environ, **RELEASE_ENV},
            capture_output=True,
            text=True,
        )
        self.assertEqual(proc.returncode, 42, proc.stdout + proc.stderr)

    def test_api_server_flag_blocked_in_release(self) -> None:
        code = """
import sys
sys.path.insert(0, r'{root}')
from engine.entrypoint_guard import assert_release_engine_purity
try:
    assert_release_engine_purity()
    raise SystemExit(0)
except RuntimeError:
    raise SystemExit(42)
""".format(root=ROOT)
        env = {**os.environ, **RELEASE_ENV, "ORAE_STARTING_API_SERVER": "1"}
        proc = subprocess.run(
            [sys.executable, "-c", code],
            env=env,
            capture_output=True,
            text=True,
        )
        self.assertEqual(proc.returncode, 42, proc.stdout + proc.stderr)

    def test_direct_calendar_access_blocked_without_query_context(self) -> None:
        code = """
import sys
sys.path.insert(0, r'{root}')
from engine.calendar import get_calendar_now
try:
    get_calendar_now()
    raise SystemExit(0)
except RuntimeError:
    raise SystemExit(42)
""".format(root=ROOT)
        proc = subprocess.run(
            [sys.executable, "-c", code],
            env={**os.environ, **RELEASE_ENV},
            capture_output=True,
            text=True,
        )
        self.assertEqual(proc.returncode, 42, proc.stdout + proc.stderr)

    def test_engine_query_succeeds_in_release_without_network(self) -> None:
        payload = json.dumps({"op": "health"})
        proc = subprocess.run(
            [sys.executable, "-m", "engine.query"],
            cwd=ROOT,
            env={**os.environ, **RELEASE_ENV},
            input=payload,
            capture_output=True,
            text=True,
            timeout=120,
        )
        self.assertEqual(proc.returncode, 0, proc.stderr)
        body = json.loads(proc.stdout)
        self.assertTrue(body["ok"], body.get("error"))
        self.assertEqual(body["result"]["status"], "ok")


class AstroAppSourceIsolationTests(unittest.TestCase):
    def test_embedded_transport_has_no_http_fallback(self) -> None:
        text = (ROOT / "AstroApp" / "src" / "engine" / "embeddedTransport.ts").read_text(
            encoding="utf-8"
        )
        forbidden = ("fetch(", "getApiBaseUrl", "DevHttpTransport", "http://127.0.0.1")
        for token in forbidden:
            self.assertNotIn(token, text, f"embeddedTransport must not contain {token}")

    def test_release_guard_module_exists(self) -> None:
        path = ROOT / "AstroApp" / "src" / "engine" / "releaseGuard.ts"
        self.assertTrue(path.is_file())
        text = path.read_text(encoding="utf-8")
        self.assertIn("assertReleaseTransportAllowed", text)

    def test_ui_contract_pure_renderer(self) -> None:
        path = ROOT / "AstroApp" / "src" / "config" / "uiContract.ts"
        self.assertTrue(path.is_file())
        self.assertIn("UI_RENDERING_ONLY", path.read_text(encoding="utf-8"))


class LauncherReleaseIsolationTests(unittest.TestCase):
    def test_release_launcher_does_not_start_uvicorn(self) -> None:
        launcher = (ROOT / "scripts" / "orae_aevara_launcher.py").read_text(encoding="utf-8")
        self.assertIn("cmd_start_release", launcher)
        release_block = launcher.split("def cmd_start_release")[1].split("def cmd_start")[0]
        self.assertNotIn("uvicorn", release_block.lower())
        self.assertNotIn("_api_command", release_block)
        self.assertIn("_launch_embedded_tauri_binary", release_block)


if __name__ == "__main__":
    unittest.main()
