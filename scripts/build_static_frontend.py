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

sys.path.insert(0, str(ROOT))
from release.artifact_scan import scan_ui_bundle_strict


def _resolve_npx() -> str:
    resolved = shutil.which("npx")
    if not resolved:
        print("error: npx not found on PATH. Install Node.js 18+ and run: cd AstroApp && npm install")
        sys.exit(1)
    return resolved


def build(*, api_url: str | None, runtime_mode: str, output_dir: Path) -> None:
    if not ASTRO_APP.is_dir():
        print(f"error: AstroApp not found: {ASTRO_APP}")
        sys.exit(1)
    if not (ASTRO_APP / "node_modules").is_dir():
        print("error: Node dependencies missing. Run: cd AstroApp && npm install")
        sys.exit(1)

    output_dir.mkdir(parents=True, exist_ok=True)

    env = os.environ.copy()
    env["EXPO_PUBLIC_RUNTIME_MODE"] = runtime_mode
    env["NODE_ENV"] = "production"
    if runtime_mode == "dev":
        env["EXPO_PUBLIC_COSMIC_API_URL"] = api_url or DEFAULT_API_URL
        print(f"  EXPO_PUBLIC_COSMIC_API_URL={env['EXPO_PUBLIC_COSMIC_API_URL']}")
    else:
        env.pop("EXPO_PUBLIC_COSMIC_API_URL", None)
        env.pop("EXPO_PUBLIC_API_URL", None)
        env["EXPO_NO_DOTENV"] = "1"
        print("  release export — no API URL baked in (WASM engine only)")
    print(f"  EXPO_PUBLIC_RUNTIME_MODE={runtime_mode}")
    npx = _resolve_npx()
    cmd = [
        npx,
        "expo",
        "export",
        "-p",
        "web",
        "--clear",
        "--output-dir",
        str(output_dir.resolve()),
    ]
    print(f"Building static frontend -> {output_dir.relative_to(ROOT)}")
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

    if runtime_mode != "dev":
        _stage_wasm_in_export(output_dir)
        purity = scan_ui_bundle_strict(output_dir)
        if not purity.ok:
            print("error: release frontend purity check failed:", file=sys.stderr)
            for hit in purity.forbidden_hits[:20]:
                print(f"  x {hit}", file=sys.stderr)
            sys.exit(1)
        print("  release frontend purity: PASS")

    from release.frontend_provenance import write_fpr

    fpr_out = write_fpr(output_dir, runtime_mode=runtime_mode)
    print(f"  frontend provenance -> {fpr_out.relative_to(ROOT)}")

    print("Static frontend export complete.")


def _stage_wasm_in_export(output_dir: Path) -> None:
    """Copy engine.wasm into static export for Tauri/desktop WASM runtime (Phase 26C P0)."""
    src_wasm = ROOT / "dist" / "wasm" / "engine.wasm"
    if not src_wasm.is_file():
        src_wasm = ASTRO_APP / "assets" / "wasm" / "engine.wasm"
    if not src_wasm.is_file():
        print(
            "error: engine.wasm missing — run scripts/build_wasm_engine.py "
            "and scripts/stage_mobile_wasm.py"
        )
        sys.exit(1)

    wasm_dir = output_dir / "assets" / "wasm"
    wasm_dir.mkdir(parents=True, exist_ok=True)
    shutil.copy2(src_wasm, wasm_dir / "engine.wasm")
    print(f"  staged WASM -> {wasm_dir.relative_to(ROOT)}/engine.wasm")

    manifest_src = ASTRO_APP / "assets" / "wasmManifest.json"
    if manifest_src.is_file():
        assets_root = output_dir / "assets"
        assets_root.mkdir(parents=True, exist_ok=True)
        shutil.copy2(manifest_src, assets_root / "wasmManifest.json")


def main() -> int:
    parser = argparse.ArgumentParser(description="Build Orae Aevara static web frontend")
    parser.add_argument(
        "--runtime-mode",
        choices=("dev", "release"),
        default=os.environ.get("EXPO_PUBLIC_RUNTIME_MODE", "release"),
        help="dev bakes FastAPI URL; release uses WASM engine only (default: release)",
    )
    parser.add_argument(
        "--api-url",
        default=os.environ.get("EXPO_PUBLIC_COSMIC_API_URL", DEFAULT_API_URL),
        help="Dev-only API URL (ignored when --runtime-mode=release)",
    )
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=OUTPUT_DIR,
        help="Export destination (default: frontend/dist)",
    )
    args = parser.parse_args()
    build(
        api_url=args.api_url if args.runtime_mode == "dev" else None,
        runtime_mode=args.runtime_mode,
        output_dir=args.output_dir.resolve(),
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
