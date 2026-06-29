#!/usr/bin/env python3
"""Phase 25.C7 — iOS IPA release build pipeline (Expo EAS + WASM bundling)."""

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
from release.installer_config import ios_output_dir, load_installer_config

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
    ios_cfg = expo.get("ios", {})
    if not ios_cfg.get("bundleIdentifier"):
        errors.append("expo.ios.bundleIdentifier must be set for iOS EAS builds")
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


def verify_eas_ios_config() -> list[str]:
    errors: list[str] = []
    eas_path = ASTRO_APP / "eas.json"
    if not eas_path.is_file():
        return ["missing AstroApp/eas.json"]
    eas = json.loads(eas_path.read_text(encoding="utf-8"))
    prod = eas.get("build", {}).get("production", {})
    env = prod.get("env", {})
    if env.get("EXPO_PUBLIC_RUNTIME_MODE") != "wasm":
        errors.append("eas.json production profile must set EXPO_PUBLIC_RUNTIME_MODE=wasm")
    prebuild = prod.get("prebuildCommand", "")
    if "stage_mobile_wasm.py" not in prebuild:
        errors.append("eas.json production profile must run stage_mobile_wasm.py")
    ios_cfg = prod.get("ios")
    if ios_cfg is None:
        errors.append("eas.json production profile must define ios build settings")
    return errors


def verify_offline_guard_ios() -> list[str]:
    path = ASTRO_APP / "src" / "engine" / "offlineGuardIOS.ts"
    if not path.is_file():
        return ["missing AstroApp/src/engine/offlineGuardIOS.ts"]
    text = path.read_text(encoding="utf-8")
    required = ("installOfflineFetchGuard", "isWasmRuntime", "enforceIOSOfflineRuntime")
    missing = [token for token in required if token not in text]
    if missing:
        return [f"offlineGuardIOS.ts missing: {', '.join(missing)}"]
    return []


def _find_ipa(search_dirs: list[Path]) -> Path | None:
    for directory in search_dirs:
        if not directory.is_dir():
            continue
        matches = sorted(directory.rglob("*.ipa"), key=lambda p: p.stat().st_mtime, reverse=True)
        if matches:
            return matches[0]
    return None


def build_ios_release(*, allow_missing_eas: bool = False, local: bool = False) -> Path:
    config = load_installer_config()
    output_dir = ios_output_dir()
    output_dir.mkdir(parents=True, exist_ok=True)

    errors = verify_expo_app_config() + verify_eas_ios_config() + verify_offline_guard_ios()
    if errors:
        raise RuntimeError("iOS release configuration invalid:\n  " + "\n  ".join(errors))

    _run([sys.executable, str(ROOT / "scripts" / "stage_mobile_wasm.py")])

    ipa_dest = output_dir / config.ios_ipa_name()
    eas_bin = _find_eas_cli()

    if eas_bin:
        cmd = [
            eas_bin,
            "build",
            "-p",
            "ios",
            "--profile",
            "production",
            "--non-interactive",
        ]
        if local:
            cmd.append("--local")
        build_ok = _run(cmd, cwd=ASTRO_APP, optional=allow_missing_eas)
        if build_ok:
            found = _find_ipa([ASTRO_APP, ROOT / "dist", Path.home() / ".expo" / "ios-build"])
            if found:
                shutil.copy2(found, ipa_dest)
                print(f"IPA -> {ipa_dest.relative_to(ROOT)}")
    else:
        print("warning: eas CLI not found — writing iOS release metadata only")

    copy_release_metadata_to(output_dir)
    shutil.copy2(ASTRO_APP / "assets" / "wasm" / "engine.wasm", output_dir / "engine.wasm")
    shutil.copy2(ASTRO_APP / "assets" / "wasmManifest.json", output_dir / "wasmManifest.json")

    pipeline_doc = output_dir / "IOS_BUILD_PIPELINE.md"
    pipeline_doc.write_text(
        "\n".join(
            [
                "# Orae Aevara iOS Release Pipeline (Phase 25.C7)",
                "",
                "1. `poetry run python scripts/stage_mobile_wasm.py`",
                "2. `cd AstroApp && eas build -p ios --profile production`",
                "3. Artifact: `dist/ios/OraeAevara-v{version}.ipa`",
                "",
                "Runtime: EXPO_PUBLIC_RUNTIME_MODE=wasm (offline WASM engine only)",
                "",
            ]
        ).format(version=config.version),
        encoding="utf-8",
    )

    if not ipa_dest.is_file() and not allow_missing_eas:
        raise RuntimeError(
            "No iOS IPA produced — run on macOS with EAS CLI authenticated, "
            "or pass --allow-missing-eas for pipeline validation only"
        )

    print(f"\niOS release bundle -> {output_dir.relative_to(ROOT)}")
    return output_dir


def main() -> int:
    parser = argparse.ArgumentParser(description="Build Orae Aevara iOS release IPA")
    parser.add_argument(
        "--allow-missing-eas",
        action="store_true",
        help="Validate pipeline without requiring EAS build output",
    )
    parser.add_argument("--local", action="store_true", help="Use eas build --local when available")
    args = parser.parse_args()
    try:
        build_ios_release(allow_missing_eas=args.allow_missing_eas)
    except Exception as exc:  # noqa: BLE001
        print(f"iOS release build failed: {exc}", file=sys.stderr)
        return 1
    print("BUILD_IOS_RELEASE_OK")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
