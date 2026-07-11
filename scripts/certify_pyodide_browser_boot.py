#!/usr/bin/env python3
"""
OBS-3G2 Phase 3B — Browser cold-boot certification entry.

Invokes AstroApp/scripts/certify_pyodide_browser_boot.ts against the staged
frontend export (Tauri frontendDist) or an explicit Runtime Bundle root.
"""

from __future__ import annotations

import os
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ASTRO_APP = ROOT / "AstroApp"
SCRIPT = ASTRO_APP / "scripts" / "certify_pyodide_browser_boot.ts"
FRONTEND = ROOT / "dist" / "artifacts" / "frontend"
CANONICAL = ROOT / "dist" / "runtime_bundle"


def main() -> int:
    if os.environ.get("ORAE_SKIP_BROWSER_BOOT", "").strip() in {"1", "true", "TRUE", "yes", "YES"}:
        print("Runtime browser cold-boot skipped (ORAE_SKIP_BROWSER_BOOT=1)")
        return 0

    if not SCRIPT.is_file():
        print(f"PYODIDE_BROWSER_BOOT_FAIL: missing {SCRIPT}", file=sys.stderr)
        return 1

    npx = shutil.which("npx")
    if not npx:
        print("PYODIDE_BROWSER_BOOT_FAIL: npx not found on PATH", file=sys.stderr)
        return 1

    # Ensure playwright-core is available for system Chrome/Edge channels.
    npm = shutil.which("npm")
    pw = ASTRO_APP / "node_modules" / "playwright-core"
    if not pw.is_dir():
        if not npm:
            print("PYODIDE_BROWSER_BOOT_FAIL: npm not found on PATH", file=sys.stderr)
            return 1
        print("  installing playwright-core (no-save) for browser cold-boot...")
        install = subprocess.run(
            [npm, "install", "--no-save", "playwright-core"],
            cwd=str(ASTRO_APP),
            check=False,
            shell=(sys.platform == "win32"),
        )
        if install.returncode != 0:
            print(
                "PYODIDE_BROWSER_BOOT_FAIL: could not install playwright-core",
                file=sys.stderr,
            )
            return install.returncode or 1

    args = [npx, "tsx", str(SCRIPT)]
    if FRONTEND.is_dir() and (
        FRONTEND / "assets" / "runtime_bundle" / "engines" / "cosmology" / "pyodide" / "pyodide.js"
    ).is_file():
        args.extend(["--root", str(FRONTEND)])
    elif CANONICAL.is_dir():
        args.extend(["--bundle-root", str(CANONICAL)])
    else:
        print(
            "PYODIDE_BROWSER_BOOT_FAIL: no frontend export or canonical Runtime Bundle found",
            file=sys.stderr,
        )
        return 1

    print("\n=== Runtime Browser Cold-Boot (OBS-3G2 Phase 3B) ===")
    result = subprocess.run(
        args,
        cwd=str(ASTRO_APP),
        check=False,
        shell=(sys.platform == "win32"),
    )
    if result.returncode != 0:
        print("Runtime Browser Cold-Boot FAIL", file=sys.stderr)
        return int(result.returncode)
    print("  Runtime Browser Cold-Boot PASS")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
