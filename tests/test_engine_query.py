"""Phase 25.1 — embedded engine query CLI tests."""

from __future__ import annotations

import json
import os
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


class EngineQueryTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.env = os.environ.copy()
        cls.env["ORACLE_CALENDAR_MODE"] = "artifact"
        cls.env["PYTHONPATH"] = str(ROOT)

    def _query(self, op: str, params: dict | None = None) -> dict:
        payload = json.dumps({"op": op, "params": params or {}})
        proc = subprocess.run(
            [sys.executable, "-m", "engine.query"],
            cwd=ROOT,
            env=self.env,
            input=payload,
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(proc.returncode, 0, proc.stderr or proc.stdout)
        body = json.loads(proc.stdout)
        self.assertTrue(body.get("ok"), body.get("error"))
        return body["result"]

    def test_health(self) -> None:
        health = self._query("health")
        self.assertEqual(health["status"], "ok")

    def test_calendar_now(self) -> None:
        now = self._query("calendar.now")
        self.assertIn("mayan_atomic_s", now)

    def test_cosmology_live(self) -> None:
        live = self._query("cosmology.live")
        self.assertEqual(live["view_model"]["layer"], "view_model")
        self.assertIn("observatory", live["view_model"])


if __name__ == "__main__":
    unittest.main()
