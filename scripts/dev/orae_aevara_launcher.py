#!/usr/bin/env python3
"""
Phase 20.3 / 26D.1 — Orae Aevara product launcher.

Dev mode: FastAPI + static UI (and optional Tauri dev shell via npm).
Release mode: embedded Tauri binary + bundled WASM only (no npm, no Python engine).
"""

from __future__ import annotations

import argparse
import json
import os
import shutil
import signal
import subprocess
import sys
import time
import urllib.error
import urllib.request
import webbrowser
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

_SCRIPT = Path(__file__).resolve()
_LAUNCHER_DIR = _SCRIPT.parent
if str(_LAUNCHER_DIR) not in sys.path:
    sys.path.insert(0, str(_LAUNCHER_DIR))

from runtime_layout import (  # noqa: E402
    ARTIFACT_ID,
    PRODUCT_VERSION,
    STATIC_UI_PAGES,
    RuntimeLayout,
    resolve_layout,
)
from tauri_bundle import (  # noqa: E402
    UNIX_BIN_NAME,
    WINDOWS_EXE_NAME,
    resolve_release_launch_binary,
)

LAYOUT = resolve_layout(_SCRIPT)
PACKAGE_ROOT = LAYOUT.package_root
RUNTIME_DIR = LAYOUT.runtime_state_dir
PID_FILE = RUNTIME_DIR / "runtime.json"

ARTIFACT_ROOT_FILES = (
    "manifest.json",
    "registry.json",
    "temporal_index.json",
    "swas_snapshot.json",
    "index.json",
)

API_HOST = "127.0.0.1"
API_PORT = 8000
API_URL = f"http://{API_HOST}:{API_PORT}"
HEALTH_URL = f"{API_URL}/health"
OBSERVATORY_URL = f"{API_URL}/observatory"
HEALTH_TIMEOUT_S = 120.0
FRONTEND_TIMEOUT_S = 30.0
HEALTH_POLL_INTERVAL_S = 0.5


@dataclass
class ValidationResult:
    ok: bool
    errors: list[str]
    warnings: list[str]
    info: list[str] = field(default_factory=list)


def _run_checked(cmd: list[str], *, cwd: Path | None = None, env: dict[str, str] | None = None) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        cmd,
        cwd=cwd or PACKAGE_ROOT,
        env=env,
        capture_output=True,
        text=True,
        check=False,
    )


def _tool_on_path(name: str) -> bool:
    return shutil.which(name) is not None


def _static_frontend_ready() -> bool:
    return all((LAYOUT.static_frontend_dir / name).is_file() for name in STATIC_UI_PAGES)


def _static_frontend_wasm_ready() -> bool:
    wasm = LAYOUT.static_frontend_dir / "assets" / "wasm" / "engine.wasm"
    return wasm.is_file()


def _bundled_tauri_exe_name() -> str:
    return WINDOWS_EXE_NAME if sys.platform == "win32" else UNIX_BIN_NAME


def _is_sealed_desktop_package() -> bool:
    """True when package ships prebuilt Tauri + WASM (no embedded Python runtime)."""
    binary = LAYOUT.package_root / "tauri" / _bundled_tauri_exe_name()
    if not binary.is_file():
        return False
    embedded_py = LAYOUT.package_root / "runtime" / (
        "python" if sys.platform == "win32" else "venv"
    )
    return not embedded_py.exists()


def _embedded_python_ready() -> bool:
    exe = LAYOUT.python_exe
    return exe is not None and exe.is_file()


def _python_import_check(cmd_prefix: list[str]) -> subprocess.CompletedProcess[str]:
    return _run_checked(
        [
            *cmd_prefix,
            "-c",
            "import fastapi, uvicorn, pydantic; print('ok')",
        ],
        cwd=LAYOUT.api_working_directory(),
        env=LAYOUT.api_environment(api_url=API_URL),
    )


def _calendar_mode_check(cmd_prefix: list[str]) -> subprocess.CompletedProcess[str]:
    return _run_checked(
        [
            *cmd_prefix,
            "-c",
            (
                "import os; os.environ['ORACLE_CALENDAR_MODE']='artifact'; "
                "from CALENDAR.provider.factory import resolve_calendar_mode; "
                "m=resolve_calendar_mode(); "
                "assert m=='artifact', m; print(m)"
            ),
        ],
        cwd=LAYOUT.api_working_directory(),
        env=LAYOUT.api_environment(api_url=API_URL),
    )


def validate_environment(*, for_start: bool = True) -> ValidationResult:
    errors: list[str] = []
    warnings: list[str] = []
    release_runtime = os.environ.get("ORAE_PRODUCT_RUNTIME", "dev").strip().lower() == "release"

    if release_runtime and _is_sealed_desktop_package():
        if not _static_frontend_ready():
            errors.append(
                "Static frontend export missing in sealed package (frontend/dist)."
            )
        if not _static_frontend_wasm_ready():
            errors.append("WASM engine missing from sealed package frontend/dist/assets/wasm/")
        binary = resolve_release_launch_binary(package_root=LAYOUT.package_root)
        if binary is None:
            errors.append(
                f"Bundled Tauri binary missing: tauri/{_bundled_tauri_exe_name()}"
            )
        if for_start and _is_runtime_active():
            warnings.append(
                "Orae Aevara may already be running (runtime pid file present). "
                "Run stop script first if needed."
            )
        return ValidationResult(ok=not errors, errors=errors, warnings=warnings)

    if LAYOUT.is_embedded:
        LAYOUT.ensure_embedded_runtime_path()
        if not _embedded_python_ready():
            if LAYOUT.mode == "linux_bundled":
                errors.append(
                    f"Bundled Python venv missing: {LAYOUT.python_exe}. "
                    "Rebuild with: python3 scripts/build_linux_package.py"
                )
            else:
                errors.append(
                    f"Embedded Python not found: {LAYOUT.python_exe}. "
                    "Rebuild with: poetry run python scripts/build_orae_aevara_package.py"
                )
        elif not release_runtime:
            py_check = _python_import_check([str(LAYOUT.python_exe)])
            if py_check.returncode != 0:
                errors.append(
                    "Embedded Python API dependencies missing. "
                    f"{py_check.stderr.strip() or py_check.stdout.strip()}"
                )
    elif not release_runtime:
        if not _tool_on_path("poetry"):
            errors.append("Poetry is not installed or not on PATH. Install: https://python-poetry.org/")
        else:
            poetry_ver = _run_checked(["poetry", "--version"])
            if poetry_ver.returncode != 0:
                errors.append(f"Poetry failed: {poetry_ver.stderr.strip() or poetry_ver.stdout}")
            py_check = _run_checked(["poetry", "run", "python", "-c", "import fastapi, uvicorn"])
            if py_check.returncode != 0:
                errors.append("Python API dependencies missing. Run: poetry install --with api")

    if not _static_frontend_ready():
        errors.append(
            "Static frontend export missing. "
            "Run: poetry run python scripts/build_static_frontend.py "
            "(requires Node.js — developers only)"
        )
    if release_runtime and not _static_frontend_wasm_ready():
        errors.append(
            "WASM engine missing from static frontend export. "
            "Run: poetry run python scripts/build_static_frontend.py --runtime-mode release"
        )

    if not LAYOUT.artifact_dir.is_dir():
        errors.append(f"Certified artifact folder missing: {LAYOUT.artifact_dir}")
    else:
        for name in ARTIFACT_ROOT_FILES:
            path = LAYOUT.artifact_dir / name
            if not path.is_file():
                errors.append(f"Artifact missing required file: {path}")
        panels = LAYOUT.artifact_dir / "month_panels"
        if not panels.is_dir() or not any(panels.glob("*.json")):
            errors.append(f"Artifact month_panels missing or empty: {panels}")

    if LAYOUT.registry_file.is_file():
        try:
            reg = json.loads(LAYOUT.registry_file.read_text(encoding="utf-8"))
            current = reg.get("current")
            if current != ARTIFACT_ID:
                errors.append(
                    f"Artifact registry current is {current!r}, expected {ARTIFACT_ID!r}."
                )
        except (json.JSONDecodeError, OSError) as exc:
            errors.append(f"Cannot read artifact registry: {exc}")
    else:
        errors.append(f"Artifact registry missing: {LAYOUT.registry_file}")

    if not LAYOUT.elp_sample.is_file():
        errors.append(f"Observatory reference data missing: {LAYOUT.elp_sample}")

    if LAYOUT.is_embedded and _embedded_python_ready():
        mode_check = _calendar_mode_check([str(LAYOUT.python_exe)])
    elif _tool_on_path("poetry"):
        mode_check = _calendar_mode_check(["poetry", "run", "python"])
    else:
        mode_check = None

    if mode_check is not None and mode_check.returncode != 0:
        errors.append(
            "Calendar mode does not resolve to artifact with ORACLE_CALENDAR_MODE=artifact. "
            f"{mode_check.stderr.strip() or mode_check.stdout.strip()}"
        )

    if for_start and _is_runtime_active():
        warnings.append(
            "Orae Aevara may already be running (runtime pid file present). "
            "Run stop script first if needed."
        )

    info: list[str] = []

    if not release_runtime or not _is_sealed_desktop_package():
        bundle_check = _verify_runtime_bundles()
        combined = ((bundle_check.stdout or "") + (bundle_check.stderr or "")).strip()
        if bundle_check.returncode != 0:
            # Surface canonical verifier output (no launcher-specific wording).
            if combined:
                errors.append(combined)
            else:
                errors.append("Runtime integrity verification failed.")
        elif bundle_check.stdout:
            for line in bundle_check.stdout.splitlines():
                if line.strip():
                    info.append(line.strip())

    return ValidationResult(ok=not errors, errors=errors, warnings=warnings, info=info)


def _verify_runtime_bundles() -> subprocess.CompletedProcess[str]:
    """OBS-3G2-B.6.6 — canonical Runtime Bundle certification (same as RuntimeBootstrap)."""
    astro = PACKAGE_ROOT / "AstroApp"
    script = astro / "scripts" / "verify_runtime_bundle.ts"
    if not script.is_file():
        return subprocess.CompletedProcess(
            args=[],
            returncode=1,
            stdout="",
            stderr="Runtime integrity verification failed. verifier script missing: "
            + str(script),
        )
    npx = shutil.which("npx")
    if not npx:
        return subprocess.CompletedProcess(
            args=[],
            returncode=1,
            stdout="",
            stderr="Runtime integrity verification failed. npx not found on PATH.",
        )

    # Bootstrap-relevant roots only (same trees RuntimeBootstrap / packaged shells use).
    candidates = [
        PACKAGE_ROOT / "AstroApp" / "assets" / "runtime_bundle",
        PACKAGE_ROOT / "dist" / "runtime_bundle",
        PACKAGE_ROOT / "dist" / "artifacts" / "frontend" / "assets" / "runtime_bundle",
        PACKAGE_ROOT / "dist" / "artifacts" / "desktop" / "assets" / "runtime_bundle",
    ]
    roots = [str(p) for p in candidates if (p / "manifest.json").is_file()]
    if not roots:
        return subprocess.CompletedProcess(
            args=[],
            returncode=1,
            stdout="",
            stderr="Runtime integrity verification failed. Runtime Bundle root missing.",
        )

    return subprocess.run(
        [npx, "tsx", str(script), "--mode=enforce", *roots],
        cwd=str(astro),
        capture_output=True,
        text=True,
        check=False,
        shell=(sys.platform == "win32"),
    )


def _is_runtime_active() -> bool:
    if not PID_FILE.is_file():
        return False
    try:
        data = json.loads(PID_FILE.read_text(encoding="utf-8"))
        for key in ("api_pid", "expo_pid"):
            pid = data.get(key)
            if pid and _process_alive(int(pid)):
                return True
    except (json.JSONDecodeError, OSError, ValueError):
        return False
    return False


def _process_alive(pid: int) -> bool:
    if pid <= 0:
        return False
    if sys.platform == "win32":
        result = subprocess.run(
            ["tasklist", "/FI", f"PID eq {pid}"],
            capture_output=True,
            text=True,
            check=False,
        )
        return str(pid) in result.stdout
    try:
        os.kill(pid, 0)
        return True
    except OSError:
        return False


def _wait_for_health() -> bool:
    deadline = time.monotonic() + HEALTH_TIMEOUT_S
    while time.monotonic() < deadline:
        try:
            with urllib.request.urlopen(HEALTH_URL, timeout=2.0) as resp:
                if resp.status == 200:
                    body = json.loads(resp.read().decode("utf-8"))
                    if body.get("status") == "ok":
                        return True
        except (urllib.error.URLError, TimeoutError, json.JSONDecodeError, OSError):
            pass
        time.sleep(HEALTH_POLL_INTERVAL_S)
    return False


def _wait_for_static_ui() -> bool:
    deadline = time.monotonic() + FRONTEND_TIMEOUT_S
    while time.monotonic() < deadline:
        try:
            with urllib.request.urlopen(OBSERVATORY_URL, timeout=2.0) as resp:
                if resp.status == 200:
                    return True
        except (urllib.error.URLError, TimeoutError, OSError):
            pass
        time.sleep(HEALTH_POLL_INTERVAL_S)
    return False


def _ui_mode() -> str:
    return os.environ.get("ORAE_UI_MODE", "").strip().lower()


def _should_open_external_browser() -> bool:
    return _ui_mode() != "tauri"


def _tauri_project_dir() -> Path:
    return PACKAGE_ROOT / "tauri"


def _tauri_cli_executable(tauri_dir: Path) -> Path | None:
    """Local @tauri-apps/cli binary after npm install."""
    bin_name = "tauri.cmd" if sys.platform == "win32" else "tauri"
    candidate = tauri_dir / "node_modules" / ".bin" / bin_name
    return candidate if candidate.is_file() else None


def _ensure_tauri_npm_deps(tauri_dir: Path) -> bool:
    """Install tauri/package.json devDependencies when node_modules is missing."""
    if _tauri_cli_executable(tauri_dir) is not None:
        return True
    npm = shutil.which("npm")
    if not npm:
        print("warning: npm not found — install Node.js 18+ for the Tauri shell")
        return False
    print("Installing Tauri CLI (first run: npm install in tauri/)...")
    result = subprocess.run(
        [npm, "install", "--no-audit", "--no-fund"],
        cwd=tauri_dir,
        check=False,
    )
    if result.returncode != 0:
        print("error: npm install failed in tauri/ — run manually: cd tauri && npm install")
        return False
    return _tauri_cli_executable(tauri_dir) is not None


def _product_runtime() -> str:
    raw = os.environ.get("ORAE_PRODUCT_RUNTIME", "dev").strip().lower()
    return raw if raw in ("dev", "release") else "dev"


def _python_command_prefix() -> list[str]:
    if LAYOUT.python_exe is not None:
        return [str(LAYOUT.python_exe)]
    return ["poetry", "run", "python"]


def _engine_environment(*, product_runtime: str) -> dict[str, str]:
    env = os.environ.copy()
    env["ORACLE_CALENDAR_MODE"] = "artifact"
    env["ORAE_PACKAGE_ROOT"] = str(LAYOUT.package_root.resolve())
    env["ORAE_PRODUCT_RUNTIME"] = product_runtime
    env["PYTHONPATH"] = str(LAYOUT.api_working_directory().resolve())
    if LAYOUT.python_exe is not None:
        env["ORAE_ENGINE_PYTHON"] = str(LAYOUT.python_exe)
    return env


def _verify_wasm_frontend_assets() -> bool:
    if _static_frontend_wasm_ready():
        return True
    print(
        "error: bundled WASM engine missing — rebuild static frontend with:\n"
        "  poetry run python scripts/build_static_frontend.py --runtime-mode release"
    )
    return False


def _tauri_run_command(tauri_dir: Path, *, release: bool) -> list[str] | None:
    """Resolve command to launch the native Tauri window."""
    subcommand = "run" if release else "dev"
    cli = _tauri_cli_executable(tauri_dir)
    if cli is not None:
        return [str(cli), subcommand]
    npx = shutil.which("npx")
    if npx:
        return [npx, "--yes", "@tauri-apps/cli@2", subcommand]
    npm = shutil.which("npm")
    if npm:
        script = "tauri:run" if release else "tauri:dev"
        return [npm, "run", script]
    return None


def _launch_embedded_tauri_binary(*, env: dict[str, str] | None = None) -> bool:
    """Launch prebuilt Tauri executable (release installers — no npm/cargo)."""
    binary = resolve_release_launch_binary(package_root=LAYOUT.package_root)
    if binary is None:
        return False

    launch_env = (env if env is not None else os.environ.copy()).copy()
    launch_env["ORAE_PRODUCT_RUNTIME"] = "release"
    launch_env["ORAE_UI_MODE"] = "tauri"
    launch_env["ORAE_PACKAGE_ROOT"] = str(LAYOUT.package_root.resolve())

    try:
        subprocess.Popen(
            [str(binary)],
            cwd=LAYOUT.package_root,
            env=launch_env,
            **_popen_kwargs(),
        )
        return True
    except OSError as exc:
        print(f"error: failed to start bundled Tauri binary: {exc}")
        return False


def _launch_tauri_shell(*, env: dict[str, str] | None = None, release: bool = False) -> bool:
    """Start native Tauri window."""
    if release:
        return _launch_embedded_tauri_binary(env=env)

    tauri_dir = _tauri_project_dir()
    config = tauri_dir / "src-tauri" / "tauri.conf.json"
    if not config.is_file():
        print(f"warning: Tauri project not found at {tauri_dir}")
        return False

    if not _ensure_tauri_npm_deps(tauri_dir):
        return False

    cmd = _tauri_run_command(tauri_dir, release=release)
    if not cmd:
        print("warning: npm/npx not found — install Node.js to launch Tauri shell")
        return False

    launch_env = env if env is not None else os.environ.copy()
    try:
        subprocess.Popen(
            cmd,
            cwd=tauri_dir,
            env=launch_env,
            **_popen_kwargs(),
        )
        return True
    except OSError as exc:
        print(f"warning: failed to start Tauri shell: {exc}")
        return False


def _open_browser(url: str) -> None:
    if not _should_open_external_browser():
        return
    try:
        webbrowser.open(url, new=2)
    except OSError:
        pass


def _write_runtime(payload: dict[str, Any]) -> None:
    RUNTIME_DIR.mkdir(parents=True, exist_ok=True)
    PID_FILE.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")


def _read_runtime() -> dict[str, Any] | None:
    if not PID_FILE.is_file():
        return None
    try:
        return json.loads(PID_FILE.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError):
        return None


def _popen_kwargs() -> dict[str, Any]:
    if sys.platform == "win32":
        return {"creationflags": subprocess.CREATE_NEW_PROCESS_GROUP}
    return {"start_new_session": True}


def _kill_pid(pid: int) -> None:
    if pid <= 0 or not _process_alive(pid):
        return
    if sys.platform == "win32":
        subprocess.run(
            ["taskkill", "/PID", str(pid), "/T", "/F"],
            capture_output=True,
            check=False,
        )
    else:
        try:
            os.killpg(os.getpgid(pid), signal.SIGTERM)
        except (ProcessLookupError, OSError):
            try:
                os.kill(pid, signal.SIGTERM)
            except (ProcessLookupError, OSError):
                pass


def _api_command(env: dict[str, str]) -> list[str]:
    if LAYOUT.is_embedded:
        assert LAYOUT.python_exe is not None
        return [
            str(LAYOUT.python_exe),
            "-m",
            "uvicorn",
            "api.server:app",
            "--host",
            API_HOST,
            "--port",
            str(API_PORT),
        ]
    return [
        "poetry",
        "run",
        "uvicorn",
        "api.server:app",
        "--host",
        API_HOST,
        "--port",
        str(API_PORT),
    ]


def _print_banner() -> None:
    print()
    print(f"Orae Aevara v{PRODUCT_VERSION}")
    print()


def _print_validation_errors(result: ValidationResult) -> None:
    print("Startup validation failed.\n")
    for err in result.errors:
        print(f"  x {err}")
    if result.warnings:
        print()
        for warn in result.warnings:
            print(f"  ! {warn}")
    print()


def _print_summary(*, api_ready: bool, frontend_ready: bool) -> None:
    if LAYOUT.mode == "linux_bundled":
        runtime_label = "bundled Python venv"
    elif LAYOUT.is_embedded:
        runtime_label = "embedded Python"
    else:
        runtime_label = "Poetry Python"
    print()
    print("Calendar Artifact:")
    print(f"  {ARTIFACT_ID} ✓")
    print()
    print("Calendar Mode:")
    print("  artifact ✓")
    print()
    print(f"Runtime ({runtime_label}):")
    print(f"  {'running ✓' if api_ready else 'failed'}")
    print()
    print("Observatory:")
    print(f"  {'ready ✓' if api_ready else 'unavailable'}")
    print()
    print("Frontend:")
    print(f"  {'static UI ready ✓' if frontend_ready else 'unavailable'}")
    print()
    print(f"API:         {API_URL}")
    print(f"Observatory: {OBSERVATORY_URL}")
    print(f"Calendar:    {API_URL}/calendar")
    print()


def cmd_validate() -> int:
    result = validate_environment(for_start=False)
    if result.info:
        for line in result.info:
            print(line)
        print()
    if result.warnings:
        for warn in result.warnings:
            print(f"warning: {warn}")
    if not result.ok:
        _print_validation_errors(result)
        return 1
    print(f"Validation passed ({LAYOUT.mode} layout).")
    return 0


def cmd_start_release() -> int:
    """Release mode — embedded Tauri binary + bundled WASM (no FastAPI, no npm)."""
    _print_banner()
    print("Product runtime: release (WASM engine, embedded Tauri binary)\n")

    result = validate_environment(for_start=True)
    if not result.ok:
        _print_validation_errors(result)
        return 1

    for warn in result.warnings:
        print(f"warning: {warn}")

    if _is_runtime_active():
        print("error: Orae Aevara appears to be already running.")
        return 1

    if _ui_mode() != "tauri":
        print("error: release mode requires Tauri — set ORAE_UI_MODE=tauri")
        return 1

    env = _engine_environment(product_runtime="release")
    if not _verify_wasm_frontend_assets():
        return 1

    print("WASM engine assets ready.")
    if not _launch_embedded_tauri_binary(env=env):
        print(
            "error: bundled Tauri binary not found — rebuild installer with "
            "scripts/build_tauri_release.py"
        )
        return 1

    _write_runtime(
        {
            "artifact_id": ARTIFACT_ID,
            "product_runtime": "release",
            "engine": "wasm",
            "ui_mode": "tauri",
            "static_frontend_dir": str(LAYOUT.static_frontend_dir),
            "started_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        }
    )
    print("Tauri shell launched (WASM-only, no HTTP backend).")
    return 0


def cmd_start() -> int:
    if _product_runtime() == "release":
        return cmd_start_release()

    _print_banner()
    print("Product runtime: dev (FastAPI allowed)\n")
    result = validate_environment(for_start=True)
    if not result.ok:
        _print_validation_errors(result)
        return 1

    for warn in result.warnings:
        print(f"warning: {warn}")

    if _is_runtime_active():
        print("error: Orae Aevara appears to be already running.")
        print("       Run stop script or: python launcher/orae_aevara_launcher.py stop")
        return 1

    LAYOUT.ensure_embedded_runtime_path()
    LAYOUT.logs_dir.mkdir(parents=True, exist_ok=True)
    env = LAYOUT.api_environment(api_url=API_URL)
    api_cmd = _api_command(env)

    print("Starting Python API (with static frontend)...")
    log_path = LAYOUT.logs_dir / "api.log"
    log_file = open(log_path, "a", encoding="utf-8")
    api_proc = subprocess.Popen(
        api_cmd,
        cwd=LAYOUT.api_working_directory(),
        env=env,
        stdout=log_file,
        stderr=log_file,
        **_popen_kwargs(),
    )
    log_file.close()

    if not _wait_for_health():
        _kill_pid(api_proc.pid)
        print("error: API did not become healthy in time.")
        print(f"       Expected: GET {HEALTH_URL}")
        print(f"       See log: {log_path}")
        return 1

    print("API ready.")

    frontend_ready = _wait_for_static_ui()
    if not frontend_ready:
        _kill_pid(api_proc.pid)
        print("error: Static frontend did not become available in time.")
        print(f"       Expected: GET {OBSERVATORY_URL}")
        return 1

    print("Static frontend ready.")
    if _ui_mode() == "tauri":
        print("Tauri mode: opening native desktop window (dev → FastAPI)...")
        if not _launch_tauri_shell(release=False):
            print("       Manual: cd tauri && npm install && npm run tauri:run")
            print(f"       Fallback URL: {OBSERVATORY_URL}")
    else:
        _open_browser(OBSERVATORY_URL)

    _write_runtime(
        {
            "artifact_id": ARTIFACT_ID,
            "api_pid": api_proc.pid,
            "api_url": API_URL,
            "frontend_url": OBSERVATORY_URL,
            "runtime_mode": LAYOUT.mode,
            "product_runtime": "dev",
            "ui_mode": _ui_mode() or "browser",
            "static_frontend_dir": str(LAYOUT.static_frontend_dir),
            "started_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        }
    )

    _print_summary(api_ready=True, frontend_ready=True)
    print("Press Ctrl+C in this window to stop (or run the stop script).")
    print()

    try:
        api_proc.wait()
    except KeyboardInterrupt:
        pass
    finally:
        cmd_stop(quiet=True)
    return 0


def cmd_stop(*, quiet: bool = False) -> int:
    data = _read_runtime()
    if not data:
        if not quiet:
            print("No Orae Aevara runtime state found (not running or already stopped).")
        return 0

    api_pid = int(data.get("api_pid", 0))
    expo_pid = int(data.get("expo_pid", 0))

    if not quiet:
        print("Stopping Orae Aevara...")
    if api_pid:
        _kill_pid(api_pid)
    if expo_pid:
        _kill_pid(expo_pid)

    try:
        PID_FILE.unlink(missing_ok=True)
    except OSError:
        pass

    if not quiet:
        print("Stopped.")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Orae Aevara local product launcher")
    parser.add_argument("command", choices=["start", "stop", "validate"])
    args = parser.parse_args()

    if args.command == "validate":
        return cmd_validate()
    if args.command == "stop":
        return cmd_stop()
    return cmd_start()


if __name__ == "__main__":
    raise SystemExit(main())
