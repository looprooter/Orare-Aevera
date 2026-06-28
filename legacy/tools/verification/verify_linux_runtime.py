"""Phase 23 — verify Linux packaged runtime (venv layout)."""

from __future__ import annotations

import json
import subprocess
import sys
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
DEFAULT_PACKAGE = ROOT / "dist" / "OraeAevara_linux"
PROBE_PATHS = (
    "/health",
    "/observatory",
    "/calendar",
    "/calendar/now",
    "/cosmology/live",
)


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
    for path in PROBE_PATHS:
        url = f"{base}{path}"
        with urllib.request.urlopen(url, timeout=60) as resp:
            body = resp.read()
            lines.append(f"OK {url} status={resp.status} bytes={len(body)}")
    health = json.loads(urllib.request.urlopen(f"{base}/health", timeout=30).read())
    assert health.get("status") == "ok", health
    lines.append(f"health={json.dumps(health)}")
    return lines


def verify_linux_package(package: Path, *, port: int = 8011) -> int:
    launcher = package / "launcher" / "orae_aevara_launcher.py"
    python_exe = package / "runtime" / "venv" / "bin" / "python"

    if not launcher.is_file():
        print(f"error: package launcher missing: {launcher}")
        return 1
    if not python_exe.is_file():
        print(f"error: bundled venv python missing: {python_exe}")
        return 1

    print("Validating Linux packaged runtime...")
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
    import os

    env = os.environ.copy()
    env["ORACLE_CALENDAR_MODE"] = "artifact"
    env["ORAE_STATIC_FRONTEND_DIR"] = str((package / "frontend" / "dist").resolve())
    env["PYTHONPATH"] = str((package / "runtime").resolve())
    proc = subprocess.Popen(
        [
            str(python_exe),
            "-m",
            "uvicorn",
            "api.server:app",
            "--host",
            "127.0.0.1",
            "--port",
            str(port),
        ],
        cwd=package / "runtime",
        env=env,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    base = f"http://127.0.0.1:{port}"
    try:
        _wait_for_health(base)
        for line in _probe(base):
            print(line)
    finally:
        proc.terminate()
        try:
            proc.wait(timeout=10)
        except subprocess.TimeoutExpired:
            proc.kill()

    print("LINUX_RUNTIME_OK")
    return 0


def main() -> int:
    package = Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else DEFAULT_PACKAGE.resolve()
    port = int(sys.argv[2]) if len(sys.argv) > 2 else 8011
    return verify_linux_package(package, port=port)


if __name__ == "__main__":
    raise SystemExit(main())
