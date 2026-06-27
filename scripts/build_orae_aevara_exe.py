#!/usr/bin/env python3
"""
Phase 20.7 — build OraeAevara.exe with Windows executable metadata and icon.

Uses the .NET Framework csc compiler (ships with Windows). No runtime changes.
"""

from __future__ import annotations

import argparse
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CS_SRC = ROOT / "packaging" / "windows" / "OraeAevaraLauncher.cs"
ICO = ROOT / "packaging" / "windows" / "OraeAevara.ico"
CSC_CANDIDATES = (
    Path(r"C:\Windows\Microsoft.NET\Framework64\v4.0.30319\csc.exe"),
    Path(r"C:\Windows\Microsoft.NET\Framework\v4.0.30319\csc.exe"),
)


def _find_csc() -> Path | None:
    for path in CSC_CANDIDATES:
        if path.is_file():
            return path
    resolved = shutil.which("csc")
    return Path(resolved) if resolved else None


def build_exe(*, output: Path, icon: Path = ICO) -> None:
    if not CS_SRC.is_file():
        raise FileNotFoundError(CS_SRC)
    if not icon.is_file():
        raise FileNotFoundError(
            f"Application icon missing: {icon}. Run: poetry run python scripts/build_app_icon_ico.py"
        )
    csc = _find_csc()
    if csc is None:
        raise RuntimeError(
            ".NET Framework csc.exe not found. Install .NET Framework Developer Pack "
            "or build on a Windows machine with csc available."
        )

    output.parent.mkdir(parents=True, exist_ok=True)
    cmd = [
        str(csc),
        "/nologo",
        "/target:winexe",
        f"/win32icon:{icon}",
        f"/out:{output.resolve()}",
        str(CS_SRC.resolve()),
    ]
    subprocess.run(cmd, check=True, cwd=ROOT)
    if not output.is_file():
        raise RuntimeError(f"csc did not produce: {output}")
    print(f"Built {output}")


def main() -> int:
    parser = argparse.ArgumentParser(description="Build OraeAevara.exe with product metadata")
    parser.add_argument(
        "--output",
        type=Path,
        default=ROOT / "dist" / "OraeAevara_staging" / "OraeAevara.exe",
    )
    args = parser.parse_args()
    build_exe(output=args.output.resolve())
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
