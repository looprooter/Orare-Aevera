#!/usr/bin/env python3
"""Verify OraeAevara_Portable.zip extracts and runs without Poetry."""

from __future__ import annotations

import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
DEFAULT_ZIP = ROOT / "dist" / "OraeAevara_v1.0.1" / "OraeAevara_Portable.zip"


def main() -> int:
    zip_path = Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else DEFAULT_ZIP.resolve()
    if not zip_path.is_file():
        print(f"error: portable zip not found: {zip_path}")
        return 1

    with tempfile.TemporaryDirectory(prefix="orae_portable_") as tmp:
        extract_dir = Path(tmp)
        with zipfile.ZipFile(zip_path) as zf:
            zf.extractall(extract_dir)
        if not (extract_dir / "OraeAevara.exe").is_file():
            print("error: OraeAevara.exe missing from portable zip root")
            return 1

        verify = subprocess.run(
            [
                sys.executable,
                str(ROOT / "legacy" / "tools" / "verification" / "verify_embedded_runtime.py"),
                str(extract_dir),
            ],
            cwd=ROOT,
            check=False,
        )
        return verify.returncode


if __name__ == "__main__":
    raise SystemExit(main())
