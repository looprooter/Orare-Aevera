#!/usr/bin/env python3
"""
Phase 20.5 — build production static web export for Orae Aevara.

Developers only: requires Node.js, npm, and AstroApp/node_modules.
End users run the pre-built export in frontend/dist/ via the launcher.
"""

from __future__ import annotations

import argparse
import os
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ASTRO_APP = ROOT / "AstroApp"
OUTPUT_DIR = ROOT / "frontend" / "dist"
DEFAULT_API_URL = "http://127.0.0.1:8000"


def _resolve_npx() -> str:
    resolved = shutil.which("npx")
    if not resolved:
        print("error: npx not found on PATH. Install Node.js 18+ and run: cd AstroApp && npm install")
        sys.exit(1)
    return resolved


def build(*, api_url: str, output_dir: Path) -> None:
    if not ASTRO_APP.is_dir():
        print(f"error: AstroApp not found: {ASTRO_APP}")
        sys.exit(1)
    if not (ASTRO_APP / "node_modules").is_dir():
        print("error: Node dependencies missing. Run: cd AstroApp && npm install")
        sys.exit(1)

    output_dir.mkdir(parents=True, exist_ok=True)

    env = os.environ.copy()
    env["EXPO_PUBLIC_COSMIC_API_URL"] = api_url

    npx = _resolve_npx()
    cmd = [npx, "expo", "export", "-p", "web", "--output-dir", str(output_dir.resolve())]
    print(f"Building static frontend → {output_dir.relative_to(ROOT)}")
    print(f"  EXPO_PUBLIC_COSMIC_API_URL={api_url}")
    result = subprocess.run(cmd, cwd=ASTRO_APP, env=env, check=False)
    if result.returncode != 0:
        sys.exit(result.returncode)

    favicon_src = ASTRO_APP / "assets" / "images" / "favicon.png"
    if favicon_src.is_file():
        shutil.copy2(favicon_src, output_dir / "favicon.ico")

    required = ("index.html", "observatory.html", "calendar.html")
    missing = [name for name in required if not (output_dir / name).is_file()]
    if missing:
        print(f"error: export incomplete, missing: {', '.join(missing)}")
        sys.exit(1)

    print("Static frontend export complete.")


def main() -> int:
    parser = argparse.ArgumentParser(description="Build Orae Aevara static web frontend")
    parser.add_argument(
        "--api-url",
        default=os.environ.get("EXPO_PUBLIC_COSMIC_API_URL", DEFAULT_API_URL),
        help="API base URL baked into the export (default: http://127.0.0.1:8000)",
    )
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=OUTPUT_DIR,
        help="Export destination (default: frontend/dist)",
    )
    args = parser.parse_args()
    build(api_url=args.api_url, output_dir=args.output_dir.resolve())
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
