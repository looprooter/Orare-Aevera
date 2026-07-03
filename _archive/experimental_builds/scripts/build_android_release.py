#!/usr/bin/env python3
"""Phase 25.C7 — Android APK + AAB release build orchestrator."""

from __future__ import annotations

import argparse
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ASTRO_APP = ROOT / "AstroApp"
sys.path.insert(0, str(ROOT))

from release.installer_assets import copy_release_metadata_to
from release.installer_config import android_output_dir, load_installer_config

_EXPO_PROJECT_ID_RE = re.compile(
    r"^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$",
    re.IGNORECASE,
)


def _find_eas_cli() -> str | None:
    for name in ("eas", "eas.cmd", "eas.bat", "eas.exe"):
        found = shutil.which(name)
        if found:
            return found
    return None


def verify_expo_app_config() -> list[str]:
    """Ensure AstroApp is linked to Expo with a valid project UUID."""
    errors: list[str] = []
    app_path = ASTRO_APP / "app.json"
    if not app_path.is_file():
        return ["missing AstroApp/app.json"]
    expo = json.loads(app_path.read_text(encoding="utf-8")).get("expo", {})
    project_id = expo.get("extra", {}).get("eas", {}).get("projectId", "")
    if not _EXPO_PROJECT_ID_RE.match(str(project_id)):
        errors.append(f"extra.eas.projectId must be a valid Expo UUID (got {project_id!r})")
    owner = expo.get("owner")
    if not owner:
        errors.append("expo.owner must be set for EAS cloud builds")
    slug = expo.get("slug")
    if not slug:
        errors.append("expo.slug must be set for EAS cloud builds")
    return errors


def _run(cmd: list[str], *, cwd: Path | None = None, optional: bool = False) -> bool:
    print("+", " ".join(cmd))
    result = subprocess.run(cmd, cwd=cwd or ROOT, check=False)
    if result.returncode != 0:
        if optional:
            print(f"  ! optional step failed (exit {result.returncode})")
            return False
        raise subprocess.CalledProcessError(result.returncode, cmd)
    return True


def verify_eas_config() -> list[str]:
    errors: list[str] = []
    eas_path = ASTRO_APP / "eas.json"
    if not eas_path.is_file():
        return ["missing AstroApp/eas.json"]
    eas = json.loads(eas_path.read_text(encoding="utf-8"))
    for profile in ("preview", "production"):
        env = eas.get("build", {}).get(profile, {}).get("env", {})
        if env.get("EXPO_PUBLIC_RUNTIME_MODE") != "wasm":
            errors.append(f"eas.json profile {profile} must set EXPO_PUBLIC_RUNTIME_MODE=wasm")
        prebuild = eas.get("build", {}).get(profile, {}).get("prebuildCommand", "")
        if "stage_mobile_wasm.py" not in prebuild:
            errors.append(f"eas.json profile {profile} must run stage_mobile_wasm.py in prebuildCommand")
    prod_android = eas.get("build", {}).get("production", {}).get("android", {})
    if prod_android.get("buildType") != "app-bundle":
        errors.append("eas.json production profile must use android.buildType=app-bundle")
    return errors


def verify_mobile_wasm_staged() -> list[str]:
    errors: list[str] = []
    wasm = ASTRO_APP / "assets" / "wasm" / "engine.wasm"
    manifest = ASTRO_APP / "assets" / "wasmManifest.json"
    if not wasm.is_file():
        errors.append(f"missing {wasm.relative_to(ROOT)}")
    if not manifest.is_file():
        errors.append(f"missing {manifest.relative_to(ROOT)}")
    return errors


def _find_eas_artifact(pattern: str, search_dirs: list[Path]) -> Path | None:
    for directory in search_dirs:
        if not directory.is_dir():
            continue
        matches = sorted(directory.rglob(pattern), key=lambda p: p.stat().st_mtime, reverse=True)
        if matches:
            return matches[0]
    return None


def build_android_release(*, allow_missing_eas: bool = False, local: bool = False) -> Path:
    config = load_installer_config()
    output_dir = android_output_dir()
    output_dir.mkdir(parents=True, exist_ok=True)

    errors = verify_expo_app_config() + verify_eas_config()
    if errors:
        raise RuntimeError("Android EAS configuration invalid:\n  " + "\n  ".join(errors))

    _run([sys.executable, str(ROOT / "scripts" / "stage_mobile_wasm.py")])

    staging_errors = verify_mobile_wasm_staged()
    if staging_errors:
        raise RuntimeError("Mobile WASM staging failed:\n  " + "\n  ".join(staging_errors))

    eas_bin = _find_eas_cli()
    apk_dest = output_dir / config.android_apk_name()
    aab_dest = output_dir / config.android_aab_name()

    if eas_bin:
        preview_cmd = [
            eas_bin,
            "build",
            "-p",
            "android",
            "--profile",
            "preview",
            "--non-interactive",
        ]
        prod_cmd = [
            eas_bin,
            "build",
            "-p",
            "android",
            "--profile",
            "production",
            "--non-interactive",
        ]
        if local:
            preview_cmd.append("--local")
            prod_cmd.append("--local")

        apk_ok = _run(preview_cmd, cwd=ASTRO_APP, optional=allow_missing_eas)
        aab_ok = _run(prod_cmd, cwd=ASTRO_APP, optional=allow_missing_eas)

        search_dirs = [
            ASTRO_APP,
            ROOT / "dist",
            Path.home() / ".expo" / "android-build",
        ]
        if apk_ok:
            found_apk = _find_eas_artifact("*.apk", search_dirs)
            if found_apk:
                shutil.copy2(found_apk, apk_dest)
                print(f"APK -> {apk_dest.relative_to(ROOT)}")
        if aab_ok:
            found_aab = _find_eas_artifact("*.aab", search_dirs)
            if found_aab:
                shutil.copy2(found_aab, aab_dest)
                print(f"AAB -> {aab_dest.relative_to(ROOT)}")
    else:
        print("warning: eas CLI not found — writing release metadata only")

    copy_release_metadata_to(output_dir)
    shutil.copy2(ASTRO_APP / "assets" / "wasm" / "engine.wasm", output_dir / "engine.wasm")
    shutil.copy2(ASTRO_APP / "assets" / "wasmManifest.json", output_dir / "wasmManifest.json")

    if not apk_dest.is_file() and not aab_dest.is_file() and not allow_missing_eas:
        raise RuntimeError(
            "No Android APK/AAB produced — install EAS CLI and authenticate, "
            "or pass --allow-missing-eas for metadata-only staging"
        )

    print(f"\nAndroid release bundle -> {output_dir.relative_to(ROOT)}")
    return output_dir


def main() -> int:
    parser = argparse.ArgumentParser(description="Build Orae Aevara Android release artifacts")
    parser.add_argument(
        "--allow-missing-eas",
        action="store_true",
        help="Do not fail when EAS CLI/build is unavailable",
    )
    parser.add_argument("--local", action="store_true", help="Use eas build --local when available")
    args = parser.parse_args()
    try:
        build_android_release(allow_missing_eas=args.allow_missing_eas, local=args.local)
    except Exception as exc:  # noqa: BLE001
        print(f"Android release build failed: {exc}", file=sys.stderr)
        return 1
    print("BUILD_ANDROID_RELEASE_OK")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
