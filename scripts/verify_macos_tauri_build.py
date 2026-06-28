#!/usr/bin/env python3
"""
Phase 26C P0 — verify macOS Tauri .app bundle (WASM-only, no Python engine subprocess).

Usage:
    python scripts/verify_macos_tauri_build.py dist/OraeAevara_v1.0.1_macos
"""

from __future__ import annotations

import argparse
import plistlib
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
EXPECTED_BUNDLE_ID = "com.oraeaevara.desktop"
FORBIDDEN_UI_PATTERNS = (
    re.compile(r"http://127\.0\.0\.1:8000", re.I),
    re.compile(r"http://localhost:8000", re.I),
    re.compile(r"EXPO_PUBLIC_COSMIC_API_URL", re.I),
    re.compile(r"EXPO_PUBLIC_API_URL", re.I),
    re.compile(r"\bfastapi\b", re.I),
    re.compile(r"\buvicorn\b", re.I),
)
FORBIDDEN_BINARY_PATTERNS = (
    re.compile(r"engine\.query", re.I),
    re.compile(r"-m\s+engine", re.I),
    re.compile(r"ProcessBuilder", re.I),
)


def _fail(errors: list[str]) -> int:
    print("macOS Tauri verification FAILED:\n")
    for err in errors:
        print(f"  x {err}")
    return 1


def _find_app_bundle(dist_dir: Path) -> Path:
    apps = sorted(dist_dir.glob("*.app"))
    if not apps:
        raise FileNotFoundError(f"no .app bundle in {dist_dir}")
    return apps[0]


def _read_plist(path: Path) -> dict:
    data = path.read_bytes()
    return plistlib.loads(data)


def _scan_text(path: Path, *, limit: int = 2_000_000) -> str:
    try:
        raw = path.read_bytes()[:limit]
    except OSError:
        return ""
    return raw.decode("utf-8", errors="ignore")


def verify(dist_dir: Path) -> list[str]:
    errors: list[str] = []
    if not dist_dir.is_dir():
        return [f"distribution directory not found: {dist_dir}"]

    try:
        app = _find_app_bundle(dist_dir)
    except FileNotFoundError as exc:
        return [str(exc)]

    contents = app / "Contents"
    macos_dir = contents / "MacOS"
    resources = contents / "Resources"
    info_plist = contents / "Info.plist"

    if not info_plist.is_file():
        errors.append(f"missing Info.plist in {app.name}")
    else:
        try:
            info = _read_plist(info_plist)
            bundle_id = info.get("CFBundleIdentifier", "")
            if bundle_id != EXPECTED_BUNDLE_ID:
                errors.append(
                    f"CFBundleIdentifier expected {EXPECTED_BUNDLE_ID!r}, got {bundle_id!r}"
                )
            name = info.get("CFBundleName") or info.get("CFBundleDisplayName")
            if name and "Orae Aevara" not in str(name):
                errors.append(f"unexpected bundle name: {name!r}")
        except Exception as exc:  # noqa: BLE001
            errors.append(f"failed to parse Info.plist: {exc}")

    binaries = list(macos_dir.glob("*")) if macos_dir.is_dir() else []
    binaries = [p for p in binaries if p.is_file()]
    if not binaries:
        errors.append(f"no Tauri binary under {macos_dir}")
    else:
        for binary in binaries:
            text = _scan_text(binary)
            for pat in FORBIDDEN_BINARY_PATTERNS:
                if pat.search(text):
                    errors.append(
                        f"Tauri binary must not contain Python engine marker {pat.pattern!r}: "
                        f"{binary.name}"
                    )

    wasm_candidates = list(resources.rglob("engine.wasm")) if resources.is_dir() else []
    if not wasm_candidates:
        errors.append("engine.wasm not found in .app Resources (rebuild static frontend)")

    ui_hits: list[str] = []
    search_roots = [resources, app]
    found_html = False
    for root in search_roots:
        if not root.exists():
            continue
        for html in root.rglob("*.html"):
            found_html = True
            if html.name not in ("index.html", "observatory.html", "calendar.html"):
                continue
        for js in root.rglob("*.js"):
            text = _scan_text(js)
            for pat in FORBIDDEN_UI_PATTERNS:
                if pat.search(text):
                    ui_hits.append(f"{js.relative_to(app)} matches {pat.pattern}")
                    break

    if not found_html:
        errors.append("frontend HTML assets not found inside .app bundle")
    if ui_hits:
        errors.append(
            "bundled UI contains dev/HTTP references (rebuild with --runtime-mode release):\n    "
            + "\n    ".join(ui_hits[:8])
        )

    dmg_files = list(dist_dir.glob("*.dmg"))
    if dmg_files:
        print(f"  ok optional DMG present: {dmg_files[0].name}")

    return errors


def main() -> int:
    parser = argparse.ArgumentParser(description="Verify macOS Tauri WASM-only bundle")
    parser.add_argument(
        "dist_dir",
        type=Path,
        nargs="?",
        default=ROOT / "dist" / "OraeAevara_v1.0.1_macos",
        help="Directory containing Orae Aevara.app (default: dist/OraeAevara_v1.0.1_macos)",
    )
    args = parser.parse_args()
    dist_dir = args.dist_dir.resolve()

    try:
        label = str(dist_dir.relative_to(ROOT))
    except ValueError:
        label = str(dist_dir)
    print(f"Verifying macOS Tauri bundle in {label}...")
    errors = verify(dist_dir)
    if errors:
        return _fail(errors)

    print("MACOS_TAURI_OK")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
