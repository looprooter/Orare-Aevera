#!/usr/bin/env python3
"""
Phase 25.2 / 26B — verify Android release build is offline-first (WASM only).

Run before EAS production/preview builds::

    poetry run python scripts/verify_android_offline_mode.py
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ASTRO_APP = ROOT / "AstroApp"
STAGE_LEGACY = ASTRO_APP / "assets" / "orae-engine-stage"
WASM_ASSET = ASTRO_APP / "assets" / "wasm" / "engine.wasm"
WASM_MANIFEST = ASTRO_APP / "assets" / "wasmManifest.json"
CORE_TS = ASTRO_APP / "src" / "engine" / "core.ts"
WASM_RUNTIME_TS = ASTRO_APP / "src" / "engine" / "wasmMobileRuntime.ts"
DEV_TS = ASTRO_APP / "src" / "engine" / "devTransport.ts"
EAS_JSON = ASTRO_APP / "eas.json"
APP_CONFIG = ASTRO_APP / "app.config.js"
DIST = ROOT / "frontend" / "dist"
KOTLIN_MODULE = (
    ASTRO_APP
    / "modules"
    / "orae-engine"
    / "android"
    / "src"
    / "main"
    / "java"
    / "expo"
    / "modules"
    / "oraeengine"
    / "OraeEngineModule.kt"
)

NETWORK_PATTERNS = (
    re.compile(r"EXPO_PUBLIC_API_URL", re.I),
    re.compile(r"EXPO_PUBLIC_COSMIC_API_URL", re.I),
    re.compile(r"http://127\.0\.0\.1:8000", re.I),
    re.compile(r"http://localhost:8000", re.I),
    re.compile(r"http://10\.0\.2\.2:8000", re.I),
)


def _fail(errors: list[str]) -> int:
    print("Android offline verification FAILED:\n")
    for err in errors:
        print(f"  x {err}")
    return 1


def _ok(msg: str) -> None:
    print(f"  ok {msg}")


def verify_eas_release_env(errors: list[str]) -> None:
    if not EAS_JSON.is_file():
        errors.append("missing AstroApp/eas.json")
        return
    data = json.loads(EAS_JSON.read_text(encoding="utf-8"))
    for profile in ("preview", "production"):
        env = data.get("build", {}).get(profile, {}).get("env", {})
        mode = env.get("EXPO_PUBLIC_RUNTIME_MODE")
        if mode != "wasm":
            errors.append(f"eas.json build.{profile} must set EXPO_PUBLIC_RUNTIME_MODE=wasm")
        else:
            _ok(f"eas.json {profile} -> wasm mode")
        if "EXPO_PUBLIC_API_URL" in env or "EXPO_PUBLIC_COSMIC_API_URL" in env:
            errors.append(f"eas.json build.{profile} must not bake API URL")


def verify_core_wasm_only(errors: list[str]) -> None:
    if not CORE_TS.is_file():
        errors.append("missing core.ts")
        return
    text = CORE_TS.read_text(encoding="utf-8")
    if "createEmbeddedEngine" in text:
        errors.append("core.ts must not import embeddedTransport / createEmbeddedEngine")
    if "createWasmMobileEngine" not in text:
        errors.append("core.ts must route production to createWasmMobileEngine")
    else:
        _ok("core.ts uses WASM-only production runtime")


def verify_dev_transport_isolated(errors: list[str]) -> None:
    if not DEV_TS.is_file():
        errors.append("missing devTransport.ts")
        return
    text = DEV_TS.read_text(encoding="utf-8")
    if "createDevEngine()" not in text or "isDevRuntime()" not in text:
        errors.append("devTransport.ts must gate on isDevRuntime()")
    else:
        _ok("dev transport gated to dev mode")


def verify_app_config_release(errors: list[str]) -> None:
    if not APP_CONFIG.is_file():
        errors.append("missing app.config.js")
        return
    text = APP_CONFIG.read_text(encoding="utf-8")
    if "EXPO_PUBLIC_RUNTIME_MODE" not in text:
        errors.append("app.config.js must read EXPO_PUBLIC_RUNTIME_MODE")
    if "offline" not in text and '=== "release"' not in text:
        errors.append("app.config.js must null API URL for offline runtime modes")
    else:
        _ok("app.config.js strips API URL in offline modes")


def verify_wasm_asset(errors: list[str]) -> None:
    if not WASM_RUNTIME_TS.is_file():
        errors.append("missing wasmMobileRuntime.ts")
        return
    text = WASM_RUNTIME_TS.read_text(encoding="utf-8")
    for token in ("fetch(", "getApiBaseUrl", "DevHttpTransport"):
        if token in text:
            errors.append(f"wasmMobileRuntime.ts must not contain {token!r}")
    if WASM_ASSET.is_file() and WASM_MANIFEST.is_file():
        _ok("WASM engine asset + manifest staged for mobile bundle")
    else:
        if not WASM_ASSET.is_file():
            errors.append(
                f"missing {WASM_ASSET.relative_to(ROOT)} — run scripts/stage_mobile_wasm.py"
            )
        if not WASM_MANIFEST.is_file():
            errors.append(f"missing {WASM_MANIFEST.relative_to(ROOT)}")


def verify_no_python_engine_staging(errors: list[str]) -> None:
    if STAGE_LEGACY.is_dir():
        errors.append(
            f"legacy Python engine stage must be removed: {STAGE_LEGACY.relative_to(ROOT)}"
        )
    else:
        _ok("no legacy orae-engine-stage Python bundle")

    if KOTLIN_MODULE.is_file():
        text = KOTLIN_MODULE.read_text(encoding="utf-8")
        if "engine.query" in text or "ProcessBuilder" in text:
            errors.append("OraeEngineModule.kt must not spawn Python subprocess")
        elif "ENGINE_DEPRECATED" in text or "Phase 26B" in text:
            _ok("Android native module rejects Python engine path")
        else:
            errors.append("OraeEngineModule.kt must hard-disable Python engine")


def verify_static_export_offline(errors: list[str]) -> None:
    js_glob = list(DIST.rglob("*.js")) if DIST.is_dir() else []
    if not js_glob:
        print("  ! no frontend/dist JS bundle — skip static export scan")
        return
    hits: list[str] = []
    for js in js_glob[:30]:
        text = js.read_text(encoding="utf-8", errors="ignore")
        for pat in NETWORK_PATTERNS:
            if pat.search(text):
                hits.append(f"{js.relative_to(ROOT)} matches {pat.pattern}")
                break
    if hits:
        errors.append(
            "release static export bakes dev API URLs — rebuild with:\n    "
            "poetry run python scripts/build_static_frontend.py --runtime-mode release\n    "
            + "\n    ".join(hits[:5])
        )
    else:
        _ok("static export has no baked dev API URLs")


def main() -> int:
    print("Verifying Android offline release configuration (WASM-only)...\n")
    errors: list[str] = []
    verify_eas_release_env(errors)
    verify_core_wasm_only(errors)
    verify_dev_transport_isolated(errors)
    verify_app_config_release(errors)
    verify_wasm_asset(errors)
    verify_no_python_engine_staging(errors)
    verify_static_export_offline(errors)
    print()
    if errors:
        return _fail(errors)
    print("Android offline verification passed.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
