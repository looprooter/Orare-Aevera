"""Tests for frontend/dist export lock preflight (Phase 9.6)."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[2]


class FrontendExportLockTests(unittest.TestCase):
    def test_missing_directory_is_unlocked(self) -> None:
        from release.frontend_export_lock import check_frontend_export_directory

        with tempfile.TemporaryDirectory() as tmp:
            missing = Path(tmp) / "does-not-exist"
            report = check_frontend_export_directory(missing)
            self.assertFalse(report.locked)
            self.assertEqual(report.path, missing.resolve())

    def test_unlocked_directory_passes(self) -> None:
        from release.frontend_export_lock import check_frontend_export_directory

        with tempfile.TemporaryDirectory() as tmp:
            dist = Path(tmp) / "dist"
            dist.mkdir()
            (dist / "index.html").write_text("<html></html>", encoding="utf-8")
            report = check_frontend_export_directory(dist)
            self.assertFalse(report.locked)

    def test_classify_winerror_sharing_violation(self) -> None:
        from release.frontend_export_lock import _classify_winerror

        self.assertEqual(_classify_winerror(32), "used_by_another_process")

    def test_parse_handle_output(self) -> None:
        from release.frontend_export_lock import _parse_handle_output

        output = (
            "Cursor.exe         pid: 12345  type: File          1AB: C:\\repo\\frontend\\dist\n"
            "explorer.exe       pid: 9999   type: File          22C: C:\\repo\\frontend\\dist\\index.html\n"
        )
        holders = _parse_handle_output(output)
        self.assertEqual(len(holders), 2)
        self.assertEqual(holders[0].process_name, "Cursor.exe")
        self.assertEqual(holders[0].pid, 12345)
        self.assertEqual(holders[0].source, "handle.exe")

    def test_locked_directory_aborts_with_diagnostic(self) -> None:
        from release.frontend_export_lock import (
            DeleteProbeResult,
            FrontendExportLockReport,
            HandleProbeResult,
            RenameProbeResult,
            assert_frontend_export_directory_unlocked,
            format_lock_diagnostic,
        )

        report = FrontendExportLockReport(
            path=Path("C:/repo/frontend/dist"),
            locked=True,
            holders=(),
            process_info_available=False,
            rename_probe=RenameProbeResult(
                attempted=True,
                succeeded=False,
                error="WinError 32",
                interpretation="Rename failed",
            ),
            delete_probe=DeleteProbeResult(
                attempted=True,
                error_class="used_by_another_process",
                error_detail="blocked",
                blocked_path="C:/repo/frontend/dist",
            ),
            handle_probe=HandleProbeResult(
                attempted=False,
                executable=None,
                output=None,
                holders=(),
                error="handle.exe not found",
            ),
        )
        text = format_lock_diagnostic(report)
        self.assertIn("FRONTEND_EXPORT_DIRECTORY_LOCKED", text)
        self.assertIn("Rename probe", text)
        self.assertIn("Recursive delete probe", text)
        self.assertIn("Sysinternals handle.exe", text)
        self.assertIn("Expo export was NOT started.", text)
        import sys as _sys

        if _sys.platform == "win32":
            self.assertIn("Windows did not expose the owning process", text)
        else:
            self.assertIn("does not expose the owning process", text)

        with mock.patch(
            "release.frontend_export_lock.check_frontend_export_directory",
            return_value=report,
        ):
            with self.assertRaises(SystemExit) as ctx:
                assert_frontend_export_directory_unlocked(report.path)
            self.assertEqual(ctx.exception.code, 2)

    def test_handle_probe_preferred_over_restart_manager(self) -> None:
        from release.frontend_export_lock import (
            FrontendExportLockReport,
            HandleProbeResult,
            LockHolder,
            format_lock_diagnostic,
        )

        report = FrontendExportLockReport(
            path=Path("C:/repo/frontend/dist"),
            locked=True,
            holders=(LockHolder("Cursor.exe", 42, "handle.exe"),),
            process_info_available=True,
            handle_probe=HandleProbeResult(
                attempted=True,
                executable=r"C:\Sysinternals\handle.exe",
                output="Cursor.exe pid: 42 type: File",
                holders=(LockHolder("Cursor.exe", 42, "handle.exe"),),
                error=None,
            ),
        )
        text = format_lock_diagnostic(report)
        self.assertIn("Cursor.exe (PID 42) [handle.exe]", text)

    def test_build_static_frontend_invokes_preflight_before_expo(self) -> None:
        static = (ROOT / "scripts" / "build_static_frontend.py").read_text(encoding="utf-8")
        expo_idx = static.index("ENTER Expo export")
        preflight_idx = static.index("assert_frontend_export_directory_unlocked")
        self.assertLess(preflight_idx, expo_idx)

    def test_check_script_exists(self) -> None:
        script = ROOT / "scripts" / "check_frontend_dist_lock.py"
        self.assertTrue(script.is_file())


if __name__ == "__main__":
    unittest.main()
