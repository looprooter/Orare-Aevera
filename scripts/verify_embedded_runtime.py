"""Phase 20.6 — verify packaged OraeAevara runtime without Poetry or Node."""

from __future__ import annotations

import json
import subprocess
import sys
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_PACKAGE = ROOT / "dist" / "OraeAevara"


def _wait_for_health(base: str, *, timeout_s: float = 90.0) -> None:
    import time

    deadline = time.monotonic() + timeout_s
    url = f"{base}/health"
    while time.monotonic() < deadline:
        try:
            with urllib.request.urlopen(url, timeout=3.0) as resp:
                if resp.status == 200:
                    return
        except (urllib.error.URLError, TimeoutError, OSError):
            time.sleep(0.5)
    raise RuntimeError(f"API did not become healthy: {url}")


def _probe(base: str) -> list[str]:
    lines: list[str] = []
    for path in ("/health", "/observatory", "/calendar", "/calendar/now", "/cosmology/live"):
        url = f"{base}{path}"
        with urllib.request.urlopen(url, timeout=60) as resp:
            body = resp.read()
            lines.append(f"OK {url} status={resp.status} bytes={len(body)}")
    health = json.loads(urllib.request.urlopen(f"{base}/health", timeout=30).read())
    assert health.get("status") == "ok", health
    lines.append(f"health={json.dumps(health)}")
    return lines


def main() -> int:
    package = Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else DEFAULT_PACKAGE.resolve()
    launcher = (package / "launcher" / "orae_aevara_launcher.py").resolve()
    python_exe = (package / "runtime" / "python" / "python.exe").resolve()

    if not launcher.is_file():
        print(f"error: package launcher missing: {launcher}")
        return 1
    if not python_exe.is_file():
        print(f"error: embedded python missing: {python_exe}")
        return 1

    print("Validating packaged runtime...")
    layout_pth = python_exe.parent / "Lib" / "site-packages" / "orae_aevara_runtime.pth"
    runtime_src = (package / "runtime").resolve()
    layout_pth.parent.mkdir(parents=True, exist_ok=True)
    layout_pth.write_text(str(runtime_src) + "\n", encoding="utf-8")

    validate = subprocess.run(
        [str(python_exe), str(launcher), "validate"],
        cwd=package,
        capture_output=True,
        text=True,
        check=False,
    )
    print(validate.stdout)
    if validate.returncode != 0:
        print(validate.stderr)
        return validate.returncode

    print("Starting API (background smoke)...")
    env = {
        **dict(__import__("os").environ),
        "ORACLE_CALENDAR_MODE": "artifact",
        "ORAE_STATIC_FRONTEND_DIR": str((package / "frontend" / "dist").resolve()),
        "PYTHONPATH": str((package / "runtime").resolve()),
    }
    proc = subprocess.Popen(
        [
            str(python_exe),
            "-m",
            "uvicorn",
            "api.server:app",
            "--host",
            "127.0.0.1",
            "--port",
            "8010",
        ],
        cwd=package / "runtime",
        env=env,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    try:
        _wait_for_health("http://127.0.0.1:8010")
        for line in _probe("http://127.0.0.1:8010"):
            print(line)
    finally:
        proc.terminate()
        try:
            proc.wait(timeout=10)
        except subprocess.TimeoutExpired:
            proc.kill()

    print("EMBEDDED_RUNTIME_OK")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
