"""Preflight lock detection for ``frontend/dist`` before Expo ``export --clear``."""

from __future__ import annotations

import os
import re
import shutil
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path

GENERIC_READ = 0x80000000
GENERIC_WRITE = 0x40000000
DELETE = 0x00010000
FILE_SHARE_NONE = 0
OPEN_EXISTING = 3
FILE_FLAG_BACKUP_SEMANTICS = 0x02000000
INVALID_HANDLE_VALUE = -1
ERROR_SHARING_VIOLATION = 32
ERROR_ACCESS_DENIED = 5
ERROR_DIR_NOT_EMPTY = 145
ERROR_MORE_DATA = 234

HANDLE_LINE_RE = re.compile(
    r"^\s*(?P<name>.+?)\s+pid:\s*(?P<pid>\d+)\s+type:\s*(?P<type>\S+)",
    re.IGNORECASE,
)

POSSIBLE_LOCK_CAUSES = (
    "Running OraeAevara.exe",
    "Running WebView2 instance",
    "Explorer window",
    "VS Code / Cursor watcher",
    "Antivirus",
    "Search indexer",
)


@dataclass(frozen=True)
class LockHolder:
    process_name: str
    pid: int
    source: str = "restart_manager"


@dataclass(frozen=True)
class RenameProbeResult:
    attempted: bool
    succeeded: bool
    error: str | None
    interpretation: str | None


@dataclass(frozen=True)
class DeleteProbeResult:
    attempted: bool
    error_class: str | None
    error_detail: str | None
    blocked_path: str | None


@dataclass(frozen=True)
class HandleProbeResult:
    attempted: bool
    executable: str | None
    output: str | None
    holders: tuple[LockHolder, ...]
    error: str | None


@dataclass(frozen=True)
class FrontendExportLockReport:
    path: Path
    locked: bool
    holders: tuple[LockHolder, ...]
    process_info_available: bool
    rename_probe: RenameProbeResult | None = None
    delete_probe: DeleteProbeResult | None = None
    handle_probe: HandleProbeResult | None = None


def _windows_directory_locked(path: Path) -> bool:
    import ctypes

    kernel32 = ctypes.windll.kernel32
    handle = kernel32.CreateFileW(
        str(path.resolve()),
        GENERIC_READ | GENERIC_WRITE | DELETE,
        FILE_SHARE_NONE,
        None,
        OPEN_EXISTING,
        FILE_FLAG_BACKUP_SEMANTICS,
        None,
    )
    if handle == INVALID_HANDLE_VALUE:
        return kernel32.GetLastError() == ERROR_SHARING_VIOLATION
    kernel32.CloseHandle(handle)
    return False


def _format_winerror(winerror: int) -> str:
    import ctypes

    kernel32 = ctypes.windll.kernel32
    buffer = ctypes.create_unicode_buffer(512)
    length = kernel32.FormatMessageW(
        0x00001000,
        None,
        winerror,
        0,
        buffer,
        len(buffer),
        None,
    )
    if length:
        return buffer.value.strip()
    return f"winerror={winerror}"


def _classify_winerror(winerror: int | None, message: str = "") -> str:
    if winerror == ERROR_SHARING_VIOLATION:
        return "used_by_another_process"
    if winerror == ERROR_ACCESS_DENIED:
        return "access_denied"
    if winerror == ERROR_DIR_NOT_EMPTY:
        return "directory_not_empty"
    lowered = message.lower()
    if "being used by another process" in lowered:
        return "used_by_another_process"
    if "access is denied" in lowered or "access denied" in lowered:
        return "access_denied"
    if "directory is not empty" in lowered or "not empty" in lowered:
        return "directory_not_empty"
    return "other"


def _classify_windows_oserror(error: OSError) -> str:
    return _classify_winerror(getattr(error, "winerror", None), str(error))


def _probe_rename(path: Path) -> RenameProbeResult:
    if not path.exists():
        return RenameProbeResult(
            attempted=False,
            succeeded=False,
            error=None,
            interpretation=None,
        )

    probe_name = f"{path.name}.__orae_rename_probe__"
    probe_path = path.with_name(probe_name)
    if probe_path.exists():
        return RenameProbeResult(
            attempted=False,
            succeeded=False,
            error=f"probe path already exists: {probe_path}",
            interpretation=None,
        )

    try:
        path.rename(probe_path)
    except OSError as exc:
        return RenameProbeResult(
            attempted=True,
            succeeded=False,
            error=str(exc),
            interpretation=(
                "Rename failed — something owns the directory itself "
                "(same class of failure Expo --clear hits on rmdir)."
            ),
        )

    try:
        probe_path.rename(path)
    except OSError as exc:
        return RenameProbeResult(
            attempted=True,
            succeeded=False,
            error=f"rename forward succeeded but restore failed: {exc}",
            interpretation=(
                "Directory was renamed but could not be restored — "
                "manual recovery may be required."
            ),
        )

    return RenameProbeResult(
        attempted=True,
        succeeded=True,
        error=None,
        interpretation=(
            "Rename succeeded — the directory itself is not exclusively locked; "
            "recursive deletion may fail on a child path or during tree walk."
        ),
    )


def _windows_path_delete_blocked(path: Path) -> tuple[str, str, Path]:
    import ctypes

    kernel32 = ctypes.windll.kernel32
    targets = [path, *sorted(path.rglob("*"), key=lambda item: (len(item.parts), str(item)))]
    for target in targets:
        if not target.exists():
            continue
        handle = kernel32.CreateFileW(
            str(target.resolve()),
            DELETE,
            FILE_SHARE_NONE,
            None,
            OPEN_EXISTING,
            FILE_FLAG_BACKUP_SEMANTICS if target.is_dir() else 0,
            None,
        )
        if handle == INVALID_HANDLE_VALUE:
            winerror = kernel32.GetLastError()
            return (
                _classify_winerror(winerror),
                (
                    "CreateFile(DELETE) failed: "
                    f"winerror={winerror} {_format_winerror(winerror)}"
                ),
                target,
            )
        kernel32.CloseHandle(handle)
    return ("none", "no delete block detected via exclusive DELETE probe", path)


def _probe_recursive_delete(path: Path) -> DeleteProbeResult:
    if not path.exists():
        return DeleteProbeResult(
            attempted=False,
            error_class=None,
            error_detail=None,
            blocked_path=None,
        )

    if sys.platform == "win32":
        error_class, detail, blocked = _windows_path_delete_blocked(path)
        if error_class == "none":
            try:
                os.rmdir(path)
                detail = "os.rmdir(root) succeeded — directory was empty"
                error_class = "removed_empty_directory"
            except OSError as exc:
                error_class = _classify_windows_oserror(exc)
                detail = f"os.rmdir(root) failed: {exc}"
                blocked = path
        return DeleteProbeResult(
            attempted=True,
            error_class=error_class,
            error_detail=detail,
            blocked_path=str(blocked.resolve()),
        )

    try:
        shutil.rmtree(path)
        return DeleteProbeResult(
            attempted=True,
            error_class="removed_directory",
            error_detail="shutil.rmtree succeeded",
            blocked_path=str(path.resolve()),
        )
    except OSError as exc:
        return DeleteProbeResult(
            attempted=True,
            error_class=_classify_windows_oserror(exc),
            error_detail=str(exc),
            blocked_path=str(path.resolve()),
        )


def _handle_exe_candidates() -> list[Path]:
    candidates: list[Path] = []
    env_path = os.environ.get("HANDLE_EXE", "").strip()
    if env_path:
        candidates.append(Path(env_path))

    resolved = shutil.which("handle")
    if resolved:
        candidates.append(Path(resolved))

    for parent in (
        Path(r"C:\Sysinternals"),
        Path(r"C:\Tools\Sysinternals"),
        Path(os.environ.get("ProgramFiles", r"C:\Program Files")) / "Sysinternals",
    ):
        candidates.append(parent / "handle.exe")

    seen: set[Path] = set()
    unique: list[Path] = []
    for candidate in candidates:
        resolved_candidate = candidate.resolve()
        if resolved_candidate in seen:
            continue
        seen.add(resolved_candidate)
        unique.append(resolved_candidate)
    return unique


def _parse_handle_output(output: str) -> tuple[LockHolder, ...]:
    holders: list[LockHolder] = []
    seen: set[tuple[str, int]] = set()
    for line in output.splitlines():
        match = HANDLE_LINE_RE.match(line)
        if not match:
            continue
        name = match.group("name").strip()
        pid = int(match.group("pid"))
        key = (name.lower(), pid)
        if key in seen:
            continue
        seen.add(key)
        holders.append(LockHolder(process_name=name, pid=pid, source="handle.exe"))
    return tuple(holders)


def _probe_handle_exe(path: Path) -> HandleProbeResult:
    if sys.platform != "win32":
        return HandleProbeResult(
            attempted=False,
            executable=None,
            output=None,
            holders=(),
            error="handle.exe probe is Windows-only",
        )

    for executable in _handle_exe_candidates():
        if not executable.is_file():
            continue
        command = [str(executable), str(path)]
        try:
            completed = subprocess.run(
                command,
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                timeout=30,
                check=False,
            )
        except (OSError, subprocess.TimeoutExpired) as exc:
            return HandleProbeResult(
                attempted=True,
                executable=str(executable),
                output=None,
                holders=(),
                error=str(exc),
            )

        output = (completed.stdout or "") + (completed.stderr or "")
        holders = _parse_handle_output(output)
        return HandleProbeResult(
            attempted=True,
            executable=str(executable),
            output=output.strip() or None,
            holders=holders,
            error=None if completed.returncode in (0, 1) else f"exit code {completed.returncode}",
        )

    return HandleProbeResult(
        attempted=False,
        executable=None,
        output=None,
        holders=(),
        error="handle.exe not found (optional Sysinternals diagnostic)",
    )


def _windows_lock_holders(path: Path) -> tuple[LockHolder, ...]:
    import ctypes
    from ctypes import wintypes

    class RM_UNIQUE_PROCESS(ctypes.Structure):
        _fields_ = [
            ("dwProcessId", wintypes.DWORD),
            ("ProcessStartTime", wintypes.FILETIME),
        ]

    class RM_PROCESS_INFO(ctypes.Structure):
        _fields_ = [
            ("Process", RM_UNIQUE_PROCESS),
            ("strAppName", wintypes.WCHAR * 256),
            ("strServiceShortName", wintypes.WCHAR * 64),
            ("ApplicationType", wintypes.DWORD),
            ("AppStatus", wintypes.DWORD),
            ("TSSessionId", wintypes.DWORD),
            ("bRestartable", wintypes.BOOL),
        ]

    def _query_holders(resources: list[str]) -> tuple[LockHolder, ...]:
        if not resources:
            return ()

        rstrtmgr = ctypes.windll.Rstrtmgr
        session_handle = wintypes.DWORD()
        session_key = ctypes.create_unicode_buffer(64)

        if rstrtmgr.RmStartSession(ctypes.byref(session_handle), 0, session_key) != 0:
            return ()

        try:
            resource_array = (ctypes.c_wchar_p * len(resources))(
                *[str(Path(item).resolve()) for item in resources]
            )
            if (
                rstrtmgr.RmRegisterResources(
                    session_handle,
                    len(resources),
                    resource_array,
                    0,
                    None,
                    0,
                    None,
                )
                != 0
            ):
                return ()

            proc_info_needed = wintypes.DWORD(0)
            proc_info_count = wintypes.DWORD(0)
            reboot_reasons = wintypes.DWORD(0)

            result = rstrtmgr.RmGetList(
                session_handle,
                ctypes.byref(proc_info_needed),
                ctypes.byref(proc_info_count),
                None,
                ctypes.byref(reboot_reasons),
            )
            if result not in (0, ERROR_MORE_DATA):
                return ()

            count = proc_info_needed.value
            if count == 0:
                return ()

            proc_array = (RM_PROCESS_INFO * count)()
            proc_info_count = wintypes.DWORD(count)
            result = rstrtmgr.RmGetList(
                session_handle,
                ctypes.byref(proc_info_needed),
                ctypes.byref(proc_info_count),
                proc_array,
                ctypes.byref(reboot_reasons),
            )
            if result != 0:
                return ()

            holders: list[LockHolder] = []
            seen: set[int] = set()
            for index in range(proc_info_count.value):
                info = proc_array[index]
                pid = int(info.Process.dwProcessId)
                if pid in seen:
                    continue
                seen.add(pid)
                name = info.strAppName.strip() or info.strServiceShortName.strip() or "unknown"
                holders.append(LockHolder(process_name=name, pid=pid, source="restart_manager"))
            return tuple(holders)
        finally:
            rstrtmgr.RmEndSession(session_handle)

    resolved = str(path.resolve())
    resources = [resolved]
    if path.is_dir():
        for child in sorted(path.rglob("*")):
            if child.is_file():
                resources.append(str(child.resolve()))
                if len(resources) >= 64:
                    break

    return _query_holders(resources)


def _merge_holders(*groups: tuple[LockHolder, ...]) -> tuple[LockHolder, ...]:
    merged: list[LockHolder] = []
    seen: set[tuple[str, int, str]] = set()
    for group in groups:
        for holder in group:
            key = (holder.process_name.lower(), holder.pid, holder.source)
            if key in seen:
                continue
            seen.add(key)
            merged.append(holder)
    return tuple(merged)


def _posix_directory_locked(path: Path) -> bool:
    if not path.is_dir():
        return False
    probe = path.with_name(f"{path.name}.__orae_export_lock_probe__")
    try:
        path.rename(probe)
    except OSError:
        return True
    try:
        probe.rename(path)
    except OSError:
        return True
    return False


def check_frontend_export_directory(path: Path) -> FrontendExportLockReport:
    """Return whether ``path`` can be cleared by Expo ``export --clear`` (read-only)."""
    resolved = path.resolve()
    if not resolved.exists():
        return FrontendExportLockReport(
            path=resolved,
            locked=False,
            holders=(),
            process_info_available=False,
        )

    rename_probe: RenameProbeResult | None = None
    delete_probe: DeleteProbeResult | None = None
    handle_probe: HandleProbeResult | None = None

    if sys.platform == "win32":
        locked = _windows_directory_locked(resolved)
        if locked:
            rename_probe = _probe_rename(resolved)
            delete_probe = _probe_recursive_delete(resolved)
            handle_probe = _probe_handle_exe(resolved)
            holders = _merge_holders(
                handle_probe.holders if handle_probe else (),
                _windows_lock_holders(resolved),
            )
            process_info_available = bool(holders)
        else:
            holders = ()
            process_info_available = False

        return FrontendExportLockReport(
            path=resolved,
            locked=locked,
            holders=holders,
            process_info_available=process_info_available,
            rename_probe=rename_probe,
            delete_probe=delete_probe,
            handle_probe=handle_probe,
        )

    locked = _posix_directory_locked(resolved)
    if locked:
        rename_probe = _probe_rename(resolved)
        delete_probe = _probe_recursive_delete(resolved)
    return FrontendExportLockReport(
        path=resolved,
        locked=locked,
        holders=(),
        process_info_available=False,
        rename_probe=rename_probe,
        delete_probe=delete_probe,
    )


def _format_delete_class(error_class: str | None) -> str:
    labels = {
        "used_by_another_process": "Used by another process",
        "access_denied": "Access denied",
        "directory_not_empty": "Directory not empty",
        "removed_empty_directory": "Directory was empty (rmdir would succeed)",
        "removed_directory": "Recursive delete would succeed",
        "other": "Other / unrecognized",
        "none": "No delete block detected",
    }
    if not error_class:
        return "Not probed"
    return labels.get(error_class, error_class)


def format_lock_diagnostic(report: FrontendExportLockReport) -> str:
    lines = [
        "FRONTEND_EXPORT_DIRECTORY_LOCKED",
        "",
        "Path:",
        str(report.path),
        "",
        "Observed before Expo export.",
        "",
        "Possible causes:",
        "",
    ]
    for cause in POSSIBLE_LOCK_CAUSES:
        lines.append(f"- {cause}")
    lines.extend(
        [
            "",
            "Expo export was NOT started.",
            "",
            "Release pipeline terminated intentionally.",
        ]
    )

    if report.rename_probe and report.rename_probe.attempted:
        lines.extend(
            [
                "",
                "Rename probe (non-destructive):",
                f"- Attempted: {report.path.name} -> {report.path.name}.__orae_rename_probe__",
                f"- Succeeded: {report.rename_probe.succeeded}",
            ]
        )
        if report.rename_probe.error:
            lines.append(f"- Error: {report.rename_probe.error}")
        if report.rename_probe.interpretation:
            lines.append(f"- Interpretation: {report.rename_probe.interpretation}")

    if report.delete_probe and report.delete_probe.attempted:
        lines.extend(
            [
                "",
                "Recursive delete probe (non-destructive — simulates Remove-Item -Recurse -Force):",
                f"- Error class: {_format_delete_class(report.delete_probe.error_class)}",
            ]
        )
        if report.delete_probe.blocked_path:
            lines.append(f"- First blocked path: {report.delete_probe.blocked_path}")
        if report.delete_probe.error_detail:
            lines.append(f"- Detail: {report.delete_probe.error_detail}")

    if report.handle_probe:
        lines.extend(["", "Sysinternals handle.exe (optional):"])
        if report.handle_probe.executable:
            lines.append(f"- Executable: {report.handle_probe.executable}")
        elif report.handle_probe.attempted:
            lines.append("- Executable: (probe failed before launch)")
        else:
            lines.append("- Executable: not found on PATH or common install locations")
        if report.handle_probe.error and not report.handle_probe.holders:
            lines.append(f"- Note: {report.handle_probe.error}")
        if report.handle_probe.output:
            lines.extend(["- Output:", report.handle_probe.output])

    if report.locked:
        lines.extend(["", "Locking process(es):"])
        if report.holders:
            for holder in report.holders:
                lines.append(
                    f"- {holder.process_name} (PID {holder.pid}) [{holder.source}]"
                )
        elif sys.platform == "win32":
            lines.append("Windows did not expose the owning process.")
        else:
            lines.append(
                "This platform does not expose the owning process for directory locks."
            )

    return "\n".join(lines)


def assert_frontend_export_directory_unlocked(path: Path) -> FrontendExportLockReport:
    """Abort the release pipeline if ``path`` is locked (fail-fast, no Expo invocation)."""
    report = check_frontend_export_directory(path)
    if report.locked:
        print(format_lock_diagnostic(report), file=sys.stderr)
        raise SystemExit(2)
    return report
