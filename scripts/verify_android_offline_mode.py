#!/usr/bin/env python3
"""
Phase 25.2 — verify Android release build is offline-first.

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
STAGE = ASTRO_APP / "assets" / "orae-engine-stage"
WASM_ASSET = ASTRO_APP / "assets" / "wasm" / "engine.wasm"
WASM_RUNTIME_TS = ASTRO_APP / "src" / "engine" / "wasmMobileRuntime.ts"
EMBEDDED_TS = ASTRO_APP / "src" / "engine" / "embeddedTransport.ts"
DEV_TS = ASTRO_APP / "src" / "engine" / "devTransport.ts"
EAS_JSON = ASTRO_APP / "eas.json"
APP_CONFIG = ASTRO_APP / "app.config.js"
DIST = ROOT / "frontend" / "dist"

NETWORK_PATTERNS = (
    re.compile(r"EXPO_PUBLIC_API_URL", re.I),
    re.compile(r"EXPO_PUBLIC_COSMIC_API_URL", re.I),
    re.compile(r"http://127\.0\.0\.1:8000", re.I),
    re.compile(r"http://localhost:8000", re.I),
    re.compile(r"http://10\.0\.2\.2:8000", re.I),
)

FORBIDDEN_IN_EMBEDDED = (
    "fetch(",
    "getApiBaseUrl",
    "DevHttpTransport",
    "http://",
    "localhost",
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
        if mode not in ("release", "wasm"):
            errors.append(
                f"eas.json build.{profile} must set EXPO_PUBLIC_RUNTIME_MODE=wasm or release"
            )
        else:
            _ok(f"eas.json {profile} -> {mode} mode")
        if "EXPO_PUBLIC_API_URL" in env or "EXPO_PUBLIC_COSMIC_API_URL" in env:
            errors.append(f"eas.json build.{profile} must not bake API URL")


def verify_embedded_transport(errors: list[str]) -> None:
    if not EMBEDDED_TS.is_file():
        errors.append("missing embeddedTransport.ts")
        return
    text = EMBEDDED_TS.read_text(encoding="utf-8")
    for token in FORBIDDEN_IN_EMBEDDED:
        if token in text:
            errors.append(f"embeddedTransport.ts must not contain {token!r}")
    if "createEmbeddedEngine" not in text:
        errors.append("embeddedTransport.ts missing createEmbeddedEngine")
    else:
        _ok("embedded transport has no HTTP fallback tokens")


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
    if WASM_ASSET.is_file():
        _ok("WASM engine asset staged for mobile bundle")
    else:
        errors.append(
            f"missing {WASM_ASSET.relative_to(ROOT)} — run scripts/stage_mobile_wasm.py"
        )


def verify_engine_staging(errors: list[str]) -> None:
    required = ("engine", "CALENDAR", "COSMOLOGY", "DATA")
    if not STAGE.is_dir():
        errors.append(
            f"missing staged engine assets at {STAGE.relative_to(ROOT)} — "
            "run scripts/stage_mobile_engine.py"
        )
        return
    missing = [name for name in required if not (STAGE / name).is_dir()]
    if missing:
        errors.append(f"incomplete engine stage, missing: {', '.join(missing)}")
    else:
        _ok("engine assets staged for Android bundle")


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
    print("Verifying Android offline release configuration...\n")
    errors: list[str] = []
    verify_eas_release_env(errors)
    verify_embedded_transport(errors)
    verify_dev_transport_isolated(errors)
    verify_app_config_release(errors)
    verify_wasm_asset(errors)
    verify_engine_staging(errors)
    verify_static_export_offline(errors)
    print()
    if errors:
        return _fail(errors)
    print("Android offline verification passed.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
