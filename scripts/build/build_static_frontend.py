#!/usr/bin/env python3
"""
Phase 20.5 — build production static web export for Orae Aevara.

Developers only: requires Node.js, npm, and AstroApp/node_modules.
End users run the pre-built export in dist/artifacts/frontend/ via the launcher.
"""

from __future__ import annotations

import argparse
import os
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
ASTRO_APP = ROOT / "AstroApp"
sys.path.insert(0, str(ROOT))
from buildlib.dist_layout import ARTIFACT_FRONTEND

OUTPUT_DIR = ARTIFACT_FRONTEND
DEFAULT_API_URL = "http://127.0.0.1:8000"
TRACE_ENV = "ORAE_STATIC_FRONTEND_TRACE"

sys.path.insert(0, str(ROOT))
from buildlib.artifact_scan import scan_ui_bundle_strict
from buildlib.frontend_export_lock import assert_frontend_export_directory_unlocked
from buildlib.hash_utils import sha256_file


def _trace(msg: str) -> None:
    print(f"[build_static_frontend trace] {msg}", flush=True)


def _trace_wasm_hashes(output_dir: Path, stage: str) -> None:
    unhashed = output_dir / "assets" / "wasm" / "engine.wasm"
    if unhashed.is_file():
        _trace(
            f"{stage} SHA256(dist/artifacts/frontend/assets/wasm/engine.wasm) = "
            f"{sha256_file(unhashed)}"
        )
    else:
        _trace(f"{stage} SHA256(dist/artifacts/frontend/assets/wasm/engine.wasm) = MISSING")

    hashed_dir = output_dir / "assets" / "assets" / "wasm"
    if hashed_dir.is_dir():
        for path in sorted(hashed_dir.glob("engine*.wasm")):
            _trace(
                f"{stage} SHA256(dist/artifacts/frontend/assets/assets/wasm/{path.name}) = "
                f"{sha256_file(path)}"
            )
    else:
        _trace(f"{stage} SHA256(dist/artifacts/frontend/assets/assets/wasm/engine*.wasm) = MISSING_DIR")


def _resolve_npx() -> str:
    resolved = shutil.which("npx")
    if not resolved:
        print("error: npx not found on PATH. Install Node.js 18+ and run: cd AstroApp && npm install")
        sys.exit(1)
    return resolved


def build(*, api_url: str | None, runtime_mode: str, output_dir: Path) -> None:
    os.environ[TRACE_ENV] = "1"
    _trace("ENTER build()")
    _trace_wasm_hashes(output_dir, "build() entry")

    if not ASTRO_APP.is_dir():
        _trace("EARLY EXIT build(): AstroApp not found — before _stage_wasm_in_export")
        print(f"error: AstroApp not found: {ASTRO_APP}")
        sys.exit(1)
    if not (ASTRO_APP / "node_modules").is_dir():
        _trace("EARLY EXIT build(): node_modules missing — before _stage_wasm_in_export")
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
    assert_frontend_export_directory_unlocked(output_dir)
    _trace("ENTER Expo export")
    _trace_wasm_hashes(output_dir, "before Expo export")
    result = subprocess.run(cmd, cwd=ASTRO_APP, env=env, check=False)
    _trace(f"EXIT Expo export (return code {result.returncode})")
    _trace_wasm_hashes(output_dir, "after Expo export")
    if result.returncode != 0:
        _trace(
            "EARLY EXIT build(): Expo export failed — before _stage_wasm_in_export"
        )
        sys.exit(result.returncode)

    favicon_src = ASTRO_APP / "assets" / "images" / "favicon.png"
    if favicon_src.is_file():
        shutil.copy2(favicon_src, output_dir / "favicon.ico")
    _trace_wasm_hashes(output_dir, "after favicon copy")

    required = ("index.html", "observatory.html", "calendar.html")
    missing = [name for name in required if not (output_dir / name).is_file()]
    if missing:
        _trace(
            "EARLY EXIT build(): export incomplete "
            f"({', '.join(missing)}) — before _stage_wasm_in_export"
        )
        print(f"error: export incomplete, missing: {', '.join(missing)}")
        sys.exit(1)

    if runtime_mode != "dev":
        _stage_wasm_in_export(output_dir)
        _trace_wasm_hashes(output_dir, "after _stage_wasm_in_export")
        purity = scan_ui_bundle_strict(output_dir)
        if not purity.ok:
            _trace(
                "EARLY EXIT build(): release frontend purity failed — after _stage_wasm_in_export"
            )
            print("error: release frontend purity check failed:", file=sys.stderr)
            for hit in purity.forbidden_hits[:20]:
                print(f"  x {hit}", file=sys.stderr)
            sys.exit(1)
        print("  release frontend purity: PASS")
        from buildlib.dist_layout import ARTIFACT_COSMOLOGY_BUNDLE, ARTIFACT_UNIFIED
        from buildlib.pyodide_bundle import build_cosmology_bundle
        from buildlib.uaec import assemble_unified_bundle, mirror_unified_to_frontend_assets

        if not ARTIFACT_COSMOLOGY_BUNDLE.is_file():
            build_cosmology_bundle()
        if not (ARTIFACT_UNIFIED / "engine.wasm").is_file():
            assemble_unified_bundle()
        mirror_unified_to_frontend_assets(output_dir)
        # OBS-3G2-B: Expo export wiped frontend runtime_bundle — restage only.
        # Canonical dist/runtime_bundle/ is immutable after build_project assemble.
        from buildlib.runtime_bundle import ShellTarget, stage_shell_runtime_bundle

        stage_shell_runtime_bundle(ShellTarget.WEB)
        from buildlib.release_provenance import write_fpr

        fpr_out = write_fpr(output_dir, runtime_mode=runtime_mode)
        print(f"  FPR written -> {fpr_out.relative_to(ROOT)}")
    else:
        _trace("SKIP _stage_wasm_in_export: runtime_mode=dev")

    print("Static frontend export complete.")
    _trace("EXIT build()")
    _trace_wasm_hashes(output_dir, "build() exit")
    os.environ.pop(TRACE_ENV, None)


def _stage_wasm_in_export(output_dir: Path) -> None:
    """Stage canonical WASM into export tree (all engine*.wasm paths)."""
    _trace("ENTER _stage_wasm_in_export")
    sys.path.insert(0, str(ROOT))
    from buildlib.wasm_copy import (
        assert_wasm_matches_freeze_lock,
        assert_wasm_tree_matches_freeze_lock,
        synchronize_wasm_copies_under,
    )

    wasm_hash = assert_wasm_matches_freeze_lock()
    updated = synchronize_wasm_copies_under(output_dir)
    _trace("ENTER assert_wasm_tree_matches_freeze_lock")
    assert_wasm_tree_matches_freeze_lock(output_dir)
    _trace("EXIT assert_wasm_tree_matches_freeze_lock")
    print(
        f"  canonical WASM synchronized under export ({len(updated)} engine*.wasm, sha256={wasm_hash[:16]}…)"
    )

    manifest_src = ASTRO_APP / "assets" / "wasmManifest.json"
    if manifest_src.is_file():
        assets_root = output_dir / "assets"
        assets_root.mkdir(parents=True, exist_ok=True)
        shutil.copy2(manifest_src, assets_root / "wasmManifest.json")
    _trace("EXIT _stage_wasm_in_export")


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
        help="Export destination (default: dist/artifacts/frontend)",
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
