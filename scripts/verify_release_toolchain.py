#!/usr/bin/env python3
"""
Release toolchain audit — version checks only (Phase 27D host prep).

NEVER invokes:
  - ci_release_gate.py --sealed-build
  - github_release_publish.py
  - gh release create
  - build_release_all.py or any installer/build orchestrator
"""

from __future__ import annotations

import argparse
import os
import platform
import shutil
import subprocess
import sys
from dataclasses import dataclass, field
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


@dataclass
class ToolCheck:
    name: str
    status: str  # OK | MISSING | OPTIONAL_MISSING | WARN
    detail: str = ""
    required_on_host: bool = False


@dataclass
class ToolchainReport:
    checks: list[ToolCheck] = field(default_factory=list)

    def add(self, check: ToolCheck) -> None:
        self.checks.append(check)

    @property
    def host_failures(self) -> list[ToolCheck]:
        return [c for c in self.checks if c.required_on_host and c.status != "OK"]


def _resolve_executable(executable: str) -> str:
    """Resolve CLI shims to an invokable path (Windows .cmd/.bat need full paths)."""
    found = shutil.which(executable)
    if found:
        return found
    if platform.system().lower() == "windows":
        for candidate in (f"{executable}.cmd", f"{executable}.bat", f"{executable}.exe"):
            found = shutil.which(candidate)
            if found:
                return found
    return executable


def _run_version(cmd: list[str]) -> tuple[bool, str]:
    cmd = [_resolve_executable(cmd[0]), *cmd[1:]]
    try:
        proc = subprocess.run(cmd, capture_output=True, text=True, check=False, timeout=15)
    except (OSError, subprocess.TimeoutExpired) as exc:
        return False, str(exc)
    output = (proc.stdout or proc.stderr or "").strip()
    if proc.returncode != 0 and not output:
        return False, f"exit {proc.returncode}"
    first_line = output.splitlines()[0] if output else f"exit {proc.returncode}"
    return proc.returncode == 0 or bool(output), first_line


def _find_iscc() -> tuple[bool, str]:
    found = shutil.which("ISCC") or shutil.which("ISCC.exe")
    if found:
        return True, found
    candidates = (
        Path(r"C:\Program Files (x86)\Inno Setup 6\ISCC.exe"),
        Path(r"C:\Program Files\Inno Setup 6\ISCC.exe"),
    )
    for path in candidates:
        if path.is_file():
            return True, str(path)
    return False, "ISCC.exe not found — install Inno Setup 6"


def _check_core(report: ToolchainReport) -> None:
    for name, cmd in (
        ("Python", [sys.executable, "--version"]),
        ("Poetry", ["poetry", "--version"]),
        ("Node.js", ["node", "-v"]),
        ("npm", ["npm", "-v"]),
        ("Git", ["git", "--version"]),
        ("Rust (cargo)", ["cargo", "--version"]),
        ("Rust (rustc)", ["rustc", "--version"]),
    ):
        ok, detail = _run_version(cmd)
        if name == "npm" and not ok:
            npx_ok, npx_detail = _run_version(["npx", "-v"])
            if npx_ok:
                ok, detail = True, f"npx available ({npx_detail}); npm CLI not on PATH"
        report.add(
            ToolCheck(
                name=name,
                status="OK" if ok else "MISSING",
                detail=detail,
                required_on_host=True,
            )
        )


def _check_wasmtime(report: ToolchainReport) -> None:
    try:
        import wasmtime  # noqa: F401
    except ImportError:
        report.add(
            ToolCheck(
                name="wasmtime (Python)",
                status="MISSING",
                detail="poetry install --with wasm",
                required_on_host=True,
            )
        )
        return
    report.add(
        ToolCheck(
            name="wasmtime (Python)",
            status="OK",
            detail=getattr(wasmtime, "__version__", "installed"),
            required_on_host=True,
        )
    )


def _check_windows(report: ToolchainReport) -> None:
    ok, detail = _find_iscc()
    report.add(
        ToolCheck(
            name="Inno Setup (ISCC)",
            status="OK" if ok else "MISSING",
            detail=detail,
            required_on_host=True,
        )
    )
    gh_ok, gh_detail = _run_version(["gh", "--version"])
    report.add(
        ToolCheck(
            name="GitHub CLI (gh)",
            status="OK" if gh_ok else "OPTIONAL_MISSING",
            detail=gh_detail if gh_ok else "optional until publish — winget install GitHub.cli",
            required_on_host=False,
        )
    )


def _check_linux(report: ToolchainReport) -> None:
    for name, cmd in (
        ("appimagetool", ["appimagetool", "--version"]),
        ("flatpak", ["flatpak", "--version"]),
        ("flatpak-builder", ["flatpak-builder", "--version"]),
    ):
        ok, detail = _run_version(cmd)
        required = name == "appimagetool"
        report.add(
            ToolCheck(
                name=name,
                status="OK" if ok else ("MISSING" if required else "OPTIONAL_MISSING"),
                detail=detail if ok else f"not found ({'required' if required else 'optional'})",
                required_on_host=required,
            )
        )


def _check_android(report: ToolchainReport) -> None:
    for name, cmd in (
        ("Expo CLI", ["npx", "expo", "--version"]),
        ("EAS CLI", ["eas", "--version"]),
        ("Java", ["java", "-version"]),
    ):
        ok, detail = _run_version(cmd)
        report.add(
            ToolCheck(
                name=name,
                status="OK" if ok else "OPTIONAL_MISSING",
                detail=detail if ok else "optional until mobile build",
                required_on_host=False,
            )
        )
    android_home = os.environ.get("ANDROID_HOME") or os.environ.get("ANDROID_SDK_ROOT")
    if android_home and Path(android_home).is_dir():
        report.add(ToolCheck("ANDROID_HOME", "OK", detail=android_home))
    else:
        report.add(
            ToolCheck(
                "ANDROID_HOME",
                "OPTIONAL_MISSING",
                detail="not set — optional for EAS cloud builds",
            )
        )


def _check_macos(report: ToolchainReport) -> None:
    ok, detail = _run_version(["xcode-select", "-p"])
    report.add(
        ToolCheck(
            name="Xcode CLI (xcode-select)",
            status="OK" if ok else "MISSING",
            detail=detail,
            required_on_host=True,
        )
    )
    ok, detail = _run_version(["xcodebuild", "-version"])
    report.add(
        ToolCheck(
            name="xcodebuild",
            status="OK" if ok else "MISSING",
            detail=detail.splitlines()[0] if detail else "not found",
            required_on_host=True,
        )
    )
    ok, detail = _run_version(["pod", "--version"])
    report.add(
        ToolCheck(
            name="CocoaPods",
            status="OK" if ok else "OPTIONAL_MISSING",
            detail=detail if ok else "sudo gem install cocoapods",
            required_on_host=False,
        )
    )


def _check_project_deps(report: ToolchainReport) -> None:
    checks = (
        ("AstroApp node_modules", ROOT / "AstroApp" / "node_modules"),
        ("tauri node_modules", ROOT / "tauri" / "node_modules"),
        ("engine.wasm (prebuilt)", ROOT / "dist" / "wasm" / "engine.wasm"),
    )
    for name, path in checks:
        if path.is_dir() or path.is_file():
            report.add(ToolCheck(name, "OK", detail=str(path.relative_to(ROOT))))
        else:
            report.add(
                ToolCheck(
                    name,
                    "WARN",
                    detail=f"missing — run npm/poetry install or build_wasm_engine.py when building",
                    required_on_host=False,
                )
            )


def audit_toolchain() -> ToolchainReport:
    report = ToolchainReport()
    system = platform.system().lower()

    print("=== Orae Aevara Release Toolchain Audit (verify-only) ===\n")
    print(f"Host: {platform.system()} {platform.release()} ({platform.machine()})")
    print("Mode: version checks only — no builds, no certification, no publish\n")

    _check_core(report)
    _check_wasmtime(report)
    _check_project_deps(report)

    if system == "windows":
        _check_windows(report)
    elif system == "linux":
        _check_linux(report)
    elif system == "darwin":
        _check_macos(report)
        _check_android(report)
    else:
        report.add(ToolCheck("Platform-specific tools", "WARN", detail=f"unknown OS: {system}"))

    # Mobile tooling useful on any host for EAS cloud builds
    if system != "darwin":
        _check_android(report)

    return report


def _print_report(report: ToolchainReport) -> None:
    print("| Tool | Status | Detail |")
    print("| --- | --- | --- |")
    for check in report.checks:
        print(f"| {check.name} | {check.status} | {check.detail} |")

    failures = report.host_failures
    print()
    if failures:
        print(f"Host-required gaps: {len(failures)}")
        for item in failures:
            print(f"  - {item.name}: {item.detail}")
    else:
        print("Host-required tools: all present")


def main() -> int:
    parser = argparse.ArgumentParser(description="Audit release build toolchain (no builds)")
    parser.add_argument(
        "--strict",
        action="store_true",
        help="Exit 1 if any host-required tool is missing",
    )
    args = parser.parse_args()

    report = audit_toolchain()
    _print_report(report)

    print("\nForbidden commands NOT run: sealed-build, publish, gh release, build_release_all")
    if args.strict and report.host_failures:
        print("\nTOOLCHAIN_AUDIT: FAIL (strict)", file=sys.stderr)
        return 1
    print("\nTOOLCHAIN_AUDIT: OK (report-only)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
