#!/usr/bin/env python3
"""Stop processes that commonly lock the static frontend export before release builds."""

from __future__ import annotations

import argparse
import subprocess
import sys
import time
from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from buildlib.dist_layout import ARTIFACT_FRONTEND, COMPAT_FRONTEND_DIST  # noqa: E402
from buildlib.frontend_export_lock import (  # noqa: E402
    check_frontend_export_directory,
    format_lock_diagnostic,
)

DESKTOP_IMAGE_NAMES = ("OraeAevara.exe", "orae-aevara.exe", "OraeAevara")
STATIC_SERVE_PORTS = (8772,)
DEV_API_PORT = 8000


@dataclass(frozen=True)
class StopAction:
    label: str
    pid: int
    stopped: bool


def _run(cmd: list[str], *, check: bool = False) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        cmd,
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=check,
    )


def _kill_pid(pid: int) -> bool:
    if pid <= 0:
        return False
    if sys.platform == "win32":
        result = _run(["taskkill", "/PID", str(pid), "/T", "/F"])
        return result.returncode == 0
    result = _run(["kill", "-TERM", str(pid)])
    return result.returncode == 0


def _kill_image(image: str) -> list[StopAction]:
    if sys.platform == "win32":
        result = _run(["taskkill", "/IM", image, "/T", "/F"])
        if result.returncode == 0:
            return [StopAction(label=f"image:{image}", pid=-1, stopped=True)]
        return []

    result = _run(["pkill", "-f", image])
    if result.returncode == 0:
        return [StopAction(label=f"image:{image}", pid=-1, stopped=True)]
    return []


def _windows_powershell(script: str) -> str:
    result = _run(
        ["powershell", "-NoProfile", "-Command", script],
    )
    return (result.stdout or "").strip()


def _windows_pids_on_ports(ports: tuple[int, ...]) -> list[int]:
    if not ports:
        return []
    port_expr = ",".join(str(port) for port in ports)
    output = _windows_powershell(
        f"$ports = @({port_expr}); "
        "Get-NetTCPConnection -State Listen -ErrorAction SilentlyContinue | "
        "Where-Object { $ports -contains $_.LocalPort } | "
        "Select-Object -ExpandProperty OwningProcess -Unique"
    )
    pids: list[int] = []
    for line in output.splitlines():
        line = line.strip()
        if line.isdigit():
            pids.append(int(line))
    return pids


def _windows_process_command_lines() -> list[tuple[int, str]]:
    output = _windows_powershell(
        "Get-CimInstance Win32_Process | "
        "Select-Object ProcessId, CommandLine | "
        "ForEach-Object { \"$($_.ProcessId)`t$($_.CommandLine)\" }"
    )
    rows: list[tuple[int, str]] = []
    for line in output.splitlines():
        if not line.strip():
            continue
        pid_text, _, command = line.partition("\t")
        if pid_text.strip().isdigit():
            rows.append((int(pid_text.strip()), command or ""))
    return rows


def _unix_pids_on_port(port: int) -> list[int]:
    for cmd in (
        ["lsof", "-ti", f"tcp:{port}"],
        ["fuser", f"{port}/tcp"],
    ):
        result = _run(cmd)
        if result.returncode != 0:
            continue
        pids: list[int] = []
        for token in result.stdout.replace("\n", " ").split():
            if token.isdigit():
                pids.append(int(token))
        if pids:
            return pids
    return []


def _stop_launcher_runtime() -> list[StopAction]:
    launcher = ROOT / "scripts" / "orae_aevara_launcher.py"
    if not launcher.is_file():
        return []
    if shutil_which("poetry"):
        cmd = ["poetry", "run", "python", str(launcher), "stop"]
    else:
        cmd = [sys.executable, str(launcher), "stop"]
    result = _run(cmd)
    if result.returncode == 0 and "Stopping Orae Aevara" in (result.stdout or ""):
        return [StopAction(label="launcher:dev-runtime", pid=-1, stopped=True)]
    return []


def shutil_which(name: str) -> str | None:
    import shutil

    return shutil.which(name)


def _stop_http_servers() -> list[StopAction]:
    actions: list[StopAction] = []
    if sys.platform == "win32":
        for pid, command in _windows_process_command_lines():
            lowered = command.lower()
            if "http.server" not in lowered and "-m http.server" not in lowered:
                continue
            stopped = _kill_pid(pid)
            actions.append(StopAction(label="python:http.server", pid=pid, stopped=stopped))
        return actions

    result = _run(["pkill", "-f", "http.server"])
    if result.returncode == 0:
        actions.append(StopAction(label="python:http.server", pid=-1, stopped=True))
    return actions


def _stop_dev_api_listeners() -> list[StopAction]:
    actions: list[StopAction] = []
    if sys.platform == "win32":
        candidates = _windows_pids_on_ports((DEV_API_PORT,))
        commands = dict(_windows_process_command_lines())
        for pid in candidates:
            command = commands.get(pid, "")
            if "uvicorn" not in command and "api.server" not in command:
                continue
            stopped = _kill_pid(pid)
            actions.append(StopAction(label=f"dev-api:{DEV_API_PORT}", pid=pid, stopped=stopped))
        return actions

    for pid in _unix_pids_on_port(DEV_API_PORT):
        stopped = _kill_pid(pid)
        actions.append(StopAction(label=f"dev-api:{DEV_API_PORT}", pid=pid, stopped=stopped))
    return actions


def _stop_static_serve_ports() -> list[StopAction]:
    actions: list[StopAction] = []
    if sys.platform == "win32":
        for pid in _windows_pids_on_ports(STATIC_SERVE_PORTS):
            stopped = _kill_pid(pid)
            actions.append(StopAction(label="static-serve-port", pid=pid, stopped=stopped))
        return actions

    for port in STATIC_SERVE_PORTS:
        for pid in _unix_pids_on_port(port):
            stopped = _kill_pid(pid)
            actions.append(StopAction(label=f"static-serve-port:{port}", pid=pid, stopped=stopped))
    return actions


def _stop_desktop_shells() -> list[StopAction]:
    actions: list[StopAction] = []
    for image in DESKTOP_IMAGE_NAMES:
        actions.extend(_kill_image(image))
    return actions


def _export_directories() -> tuple[Path, ...]:
    paths = [ARTIFACT_FRONTEND.resolve(), COMPAT_FRONTEND_DIST.resolve()]
    unique: list[Path] = []
    seen: set[str] = set()
    for path in paths:
        key = str(path)
        if key in seen:
            continue
        seen.add(key)
        unique.append(path)
    return tuple(unique)


def _check_export_directories() -> tuple[bool, str]:
    blocked: list[str] = []
    for path in _export_directories():
        report = check_frontend_export_directory(path)
        if report.locked:
            blocked.append(format_lock_diagnostic(report))
    if not blocked:
        return True, ""
    return False, "\n\n".join(blocked)


def run_preflight(*, check_only: bool = False, settle_s: float = 0.5) -> int:
    print("Orae Aevara - release build preflight")
    print()

    if not check_only:
        actions: list[StopAction] = []
        actions.extend(_stop_desktop_shells())
        actions.extend(_stop_launcher_runtime())
        actions.extend(_stop_http_servers())
        actions.extend(_stop_static_serve_ports())
        actions.extend(_stop_dev_api_listeners())

        if actions:
            print("Stopped:")
            for action in actions:
                if action.pid > 0:
                    print(f"  - {action.label} (PID {action.pid})")
                else:
                    print(f"  - {action.label}")
        else:
            print("No known lock holders were running.")

        if settle_s > 0:
            time.sleep(settle_s)
        print()

    ok, diagnostic = _check_export_directories()
    if ok:
        for path in _export_directories():
            print(f"frontend export directory is clear: {path}")
        print()
        print("PREFLIGHT_RELEASE_BUILD_OK")
        return 0

    print(diagnostic, file=sys.stderr)
    print(file=sys.stderr)
    print("PREFLIGHT_RELEASE_BUILD_FAILED - resolve locks above, then retry.", file=sys.stderr)
    return 1


def main() -> int:
    parser = argparse.ArgumentParser(
        description=(
            "Stop Orae Aevara processes that lock the static frontend export "
            "and verify dist/artifacts/frontend is ready for build_project.py"
        )
    )
    parser.add_argument(
        "--check-only",
        action="store_true",
        help="Probe lock status only; do not stop any processes",
    )
    parser.add_argument(
        "--settle-ms",
        type=int,
        default=500,
        help="Milliseconds to wait after stopping processes before lock probe (default: 500)",
    )
    args = parser.parse_args()
    return run_preflight(check_only=args.check_only, settle_s=max(0, args.settle_ms) / 1000.0)


if __name__ == "__main__":
    raise SystemExit(main())
