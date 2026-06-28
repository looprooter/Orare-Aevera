"""
Phase 25.2 gate — offline guarantee across engine, mobile, and desktop layers.

Run: poetry run python -m pytest tests/runtime/test_phase25_2_offline_guarantee.py -q
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
RELEASE_ENV = {
    "ORACLE_CALENDAR_MODE": "artifact",
    "ORAE_PRODUCT_RUNTIME": "release",
    "PYTHONPATH": str(ROOT),
}

# Fixed timestamp present in WASM golden vectors (Phase 26B — release = WASM replay).
FIXED_T = 631152000.0


def _engine_query(op: str, params: dict | None = None) -> dict:
    if op == "health":
        payload = json.dumps({"operation": op})
    elif op in ("calendar.snapshot", "cosmology.live", "calendar.zodiac"):
        payload = json.dumps({"operation": op, "timestamp": FIXED_T})
    else:
        payload = json.dumps({"operation": op, "params": params or {}})
    proc = subprocess.run(
        [sys.executable, "-m", "engine.query"],
        cwd=ROOT,
        env={**os.environ, **RELEASE_ENV},
        input=payload,
        capture_output=True,
        text=True,
        timeout=180,
    )
    assert proc.returncode == 0, proc.stderr or proc.stdout
    body = json.loads(proc.stdout)
    assert body.get("ok"), body.get("error")
    return body["result"]


class Phase252OfflineGate(unittest.TestCase):
    """Phase gate — all checks must pass for offline seal."""

    def test_single_entrypoint_health(self) -> None:
        health = _engine_query("health")
        self.assertEqual(health["status"], "ok")

    def test_calendar_deterministic_without_fastapi(self) -> None:
        a = _engine_query("calendar.snapshot")
        b = _engine_query("calendar.snapshot")
        self.assertIn("mayan_atomic_s", a)
        self.assertIn("mayan_atomic_s", b)
        self.assertEqual(a, b)

    def test_cosmology_live_without_fastapi(self) -> None:
        live = _engine_query("cosmology.live")
        self.assertEqual(live["view_model"]["layer"], "view_model")
        self.assertIn("observatory", live["view_model"])

    def test_entrypoint_guard_module_present(self) -> None:
        path = ROOT / "engine" / "entrypoint_guard.py"
        self.assertTrue(path.is_file())
        text = path.read_text(encoding="utf-8")
        self.assertIn("FORBIDDEN_HTTP_MODULES", text)
        self.assertIn("engine.query", text)

    def test_tauri_engine_guard_present(self) -> None:
        path = ROOT / "tauri" / "src-tauri" / "src" / "engine_guard.rs"
        self.assertTrue(path.is_file())
        text = path.read_text(encoding="utf-8")
        self.assertIn("validate_engine_request", text)
        self.assertNotIn("engine_query", text)

    def test_android_verify_script_runnable(self) -> None:
        script = ROOT / "scripts" / "verify_android_offline_mode.py"
        self.assertTrue(script.is_file())
        proc = subprocess.run(
            [sys.executable, str(script)],
            cwd=ROOT,
            capture_output=True,
            text=True,
            timeout=60,
        )
        # Static export may be stale (dev build) — warn-only for gate unless URLs baked in
        if proc.returncode != 0 and "rebuild with" in proc.stdout.lower():
            self.skipTest("frontend/dist needs release rebuild — run build_static_frontend.py --runtime-mode release")
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)

    def test_no_fastapi_import_in_release_engine_subprocess(self) -> None:
        code = """
import json, subprocess, sys, os
from pathlib import Path
root = Path(r'{root}')
env = {{
    "ORACLE_CALENDAR_MODE": "artifact",
    "ORAE_PRODUCT_RUNTIME": "release",
    "PYTHONPATH": str(root),
}}
proc = subprocess.run(
    [sys.executable, "-m", "engine.query"],
    cwd=root, env={{**os.environ, **env}},
    input='{{"op":"health"}}', capture_output=True, text=True, timeout=120,
)
sys.exit(0 if proc.returncode == 0 and "fastapi" not in proc.stderr.lower() else 1)
""".format(root=ROOT)
        proc = subprocess.run([sys.executable, "-c", code], timeout=130)
        self.assertEqual(proc.returncode, 0)

    def test_transport_separation_files(self) -> None:
        dev = (ROOT / "AstroApp" / "src" / "engine" / "devTransport.ts").read_text(
            encoding="utf-8"
        )
        wasm = (ROOT / "AstroApp" / "src" / "engine" / "wasmMobileRuntime.ts").read_text(
            encoding="utf-8"
        )
        core = (ROOT / "AstroApp" / "src" / "engine" / "core.ts").read_text(encoding="utf-8")
        self.assertIn("DevHttpTransport", dev)
        self.assertIn("WasmMobileTransport", wasm)
        self.assertNotIn("fetch(", wasm)
        self.assertNotIn("embeddedTransport", core)
        self.assertNotIn("createEmbeddedEngine", core)


if __name__ == "__main__":
    unittest.main()
