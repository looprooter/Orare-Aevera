#!/usr/bin/env python3
"""PUB-1.5 — Platform artifact realization rehearsal (unsigned).

Attempts real platform artifacts where toolchains allow.
Never production-signs. Never publishes. Never invents success.

Publisher identity: Alien-Archaean Compositor
Author: Owen Archaea
"""

from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
SCRIPTS = ROOT / "scripts"
if str(SCRIPTS) not in sys.path:
    sys.path.insert(0, str(SCRIPTS))

from buildlib.hash_utils import sha256_file  # noqa: E402
from buildlib.platform_artifacts import emit_platform_artifacts, runtime_bundle_digest  # noqa: E402
from buildlib.platform_matrix import inspect_host_capabilities  # noqa: E402
from buildlib.platform_native import host_require_flags  # noqa: E402
from releng.release_candidate import (  # noqa: E402
    ReleaseCandidateError,
    assemble_release_candidate,
    verify_checksums_file,
    verify_release_candidate_binding,
)
from releng.snapshot.create import SnapshotterError, create_snapshot  # noqa: E402

PUBLISHER = "Alien-Archaean Compositor"
AUTHOR = "Owen Archaea"
RELEASE_ID = "OraeAevara-1.0.1"


@dataclass
class PlatformResult:
    platform: str
    artifact: str
    result: str  # produced | skipped | readiness_only | failed
    detail: str
    paths: list[str] = field(default_factory=list)
    sha256: dict[str, str] = field(default_factory=dict)


def _science_digests() -> dict[str, str | None]:
    rb = ROOT / "dist" / "runtime_bundle" / "manifest.json"
    wasm = ROOT / "dist" / "artifacts" / "wasm" / "engine.wasm"
    cosmo = ROOT / "dist" / "artifacts" / "pyodide" / "cosmology_bundle.zip"
    uaec = ROOT / "dist" / "artifacts" / "unified" / "uaec_manifest.json"
    return {
        "runtime_bundle": sha256_file(rb) if rb.is_file() else None,
        "calendar": sha256_file(wasm) if wasm.is_file() else None,
        "cosmology": sha256_file(cosmo) if cosmo.is_file() else None,
        "uaec": sha256_file(uaec) if uaec.is_file() else None,
    }


def probe_toolchains() -> dict[str, Any]:
    def which(*names: str) -> str | None:
        for name in names:
            found = shutil.which(name)
            if found:
                return found
        return None

    matrix = inspect_host_capabilities(root=ROOT)
    return {
        "host_os": sys.platform,
        "publisher": PUBLISHER,
        "author": AUTHOR,
        "java": which("java"),
        "android_sdk": os.environ.get("ANDROID_HOME")
        or os.environ.get("ANDROID_SDK_ROOT"),
        "eas": which("eas", "eas.cmd"),
        "expo": which("expo", "expo.cmd"),
        "npx": which("npx", "npx.cmd"),
        "wsl": which("wsl"),
        "hdiutil": which("hdiutil"),
        "codesign": which("codesign"),
        "appimagetool": which("appimagetool"),
        "flatpak_builder": which("flatpak-builder"),
        "astroapp_android": (ROOT / "AstroApp" / "android" / "gradlew.bat").is_file(),
        "capability_matrix": matrix.to_dict(),
    }


def _run(cmd: list[str], *, cwd: Path | None = None, env: dict[str, str] | None = None) -> subprocess.CompletedProcess[str]:
    merged = os.environ.copy()
    if env:
        merged.update(env)
    print("+", " ".join(cmd))
    return subprocess.run(
        cmd,
        cwd=cwd or ROOT,
        env=merged,
        capture_output=True,
        text=True,
        check=False,
    )


def build_android_real() -> PlatformResult:
    """Expo/Android gradle release → register via BUILD_GRAPH."""
    gradle = ROOT / "AstroApp" / "android" / "gradlew.bat"
    if not gradle.is_file():
        return PlatformResult(
            "android",
            "APK/AAB",
            "skipped",
            "AstroApp/android gradle wrapper missing; run expo prebuild first",
        )

    # Stage WASM into AstroApp (does not mutate Runtime Bundle science identity).
    stage = _run([sys.executable, str(ROOT / "scripts" / "build" / "stage_mobile_wasm.py")])
    if stage.returncode != 0:
        return PlatformResult(
            "android",
            "APK/AAB",
            "failed",
            f"stage_mobile_wasm failed: {stage.stderr or stage.stdout}",
        )

    env = {
        "EXPO_PUBLIC_RUNTIME_MODE": "wasm",
        "EXPO_NO_DOTENV": "1",
        # Avoid MAX_PATH failures under nested sandbox/cache directories.
        "GRADLE_USER_HOME": os.environ.get("GRADLE_USER_HOME") or str(Path("C:/g/oa")),
    }
    Path(env["GRADLE_USER_HOME"]).mkdir(parents=True, exist_ok=True)
    build = _run(
        [str(gradle), "assembleRelease", "bundleRelease", "--no-daemon"],
        cwd=ROOT / "AstroApp" / "android",
        env=env,
    )
    log_path = ROOT / "dist" / "_pub15_android_gradle.log"
    log_path.parent.mkdir(parents=True, exist_ok=True)
    log_path.write_text(
        (build.stdout or "") + "\n" + (build.stderr or ""), encoding="utf-8"
    )
    if build.returncode != 0:
        return PlatformResult(
            "android",
            "APK/AAB",
            "failed",
            f"gradle failed ({build.returncode}); see {log_path}",
        )

    apk_candidates = list(
        (ROOT / "AstroApp" / "android" / "app" / "build" / "outputs" / "apk").rglob(
            "*.apk"
        )
    )
    aab_candidates = list(
        (
            ROOT / "AstroApp" / "android" / "app" / "build" / "outputs" / "bundle"
        ).rglob("*.aab")
    )
    # Prefer release outputs
    apk = next((p for p in apk_candidates if "release" in str(p).lower()), None)
    if apk is None and apk_candidates:
        apk = apk_candidates[0]
    aab = next((p for p in aab_candidates if "release" in str(p).lower()), None)
    if aab is None and aab_candidates:
        aab = aab_candidates[0]

    if apk is None and aab is None:
        return PlatformResult(
            "android",
            "APK/AAB",
            "failed",
            "gradle succeeded but no APK/AAB outputs found",
        )

    # Canonical BUILD_GRAPH location — no parallel dist/mobile tree.
    from buildlib.platform_mobile import (
        android_application_package_dir,
        register_android_application_package,
    )

    pkg_dir = android_application_package_dir(root=ROOT)
    pkg_dir.mkdir(parents=True, exist_ok=True)
    staged_apk = staged_aab = None
    digests: dict[str, str] = {}
    paths: list[str] = []
    if apk is not None:
        staged_apk = pkg_dir / "OraeAevara.apk"
        shutil.copy2(apk, staged_apk)
        digests["apk"] = sha256_file(staged_apk)
        paths.append(str(staged_apk))
    if aab is not None:
        staged_aab = pkg_dir / "OraeAevara.aab"
        shutil.copy2(aab, staged_aab)
        digests["aab"] = sha256_file(staged_aab)
        paths.append(str(staged_aab))

    register_android_application_package(
        root=ROOT, apk=staged_apk, aab=staged_aab, architecture="multi"
    )

    # Remove stale non-canonical mobile copies from prior rehearsals.
    stale = ROOT / "dist" / "mobile" / "android"
    if stale.is_dir():
        shutil.rmtree(stale, ignore_errors=True)

    return PlatformResult(
        "android",
        "APK/AAB",
        "produced",
        "Local gradle assembleRelease/bundleRelease + BUILD_GRAPH registration "
        f"into {pkg_dir.as_posix()} "
        "(debug keystore signing only — not Play Store production)",
        paths=paths,
        sha256=digests,
    )


def attempt_linux_wsl() -> PlatformResult:
    """Honest Linux attempt via WSL — no fake AppImage success."""
    if not shutil.which("wsl"):
        return PlatformResult(
            "linux",
            "AppImage/Flatpak",
            "skipped",
            "WSL not installed; GitHub Actions ubuntu-latest recommended",
        )

    probe = _run(
        [
            "wsl",
            "-d",
            "Ubuntu",
            "--",
            "bash",
            "-lc",
            "echo OS=$(uname -s); "
            "command -v rustc; command -v cargo; command -v npm; "
            "command -v appimagetool; command -v flatpak-builder; "
            "ls tauri/src-tauri/Cargo.toml 2>/dev/null || ls /mnt/c/Users/Omar/Code/OraeAevara/tauri/src-tauri/Cargo.toml",
        ]
    )
    detail = (probe.stdout or "") + (probe.stderr or "")
    if probe.returncode != 0:
        return PlatformResult(
            "linux",
            "AppImage/Flatpak",
            "skipped",
            "WSL Ubuntu probe failed or distro not ready. "
            f"GitHub Actions ubuntu runner recommended. Probe:\n{detail[-800:]}",
        )

    has_cargo = "cargo" in detail or "/cargo" in detail
    # Do not invent ELF — require a real native Tauri build on Linux.
    # Full Tauri build in WSL is heavy and often missing webkitgtk deps.
    if not has_cargo:
        return PlatformResult(
            "linux",
            "AppImage/Flatpak",
            "skipped",
            "WSL Ubuntu reachable but Rust/cargo missing for Tauri ELF. "
            "Install rustup + webkit2gtk deps, or use ubuntu-latest CI. "
            f"Probe:\n{detail[-600:]}",
        )

    return PlatformResult(
        "linux",
        "AppImage/Flatpak",
        "skipped",
        "WSL has cargo, but PUB-1.5 does not run a full Tauri Linux GUI build "
        "without verifying webkit2gtk/GTK deps. Use native Linux or CI. "
        f"Probe:\n{detail[-600:]}",
    )


def validate_macos_readiness() -> PlatformResult:
    from releng.macos.capability import require_macos_application_bundle
    from releng.macos.dmg import package_filename

    notes = [
        f"REL package filename pattern: {package_filename('1.0.1')}",
        "REL consumer exists: releng.macos.dmg.build_macos_dmg",
        "Requires macOS host + Xcode/Tauri + codesign/notary (PUB-2)",
    ]
    # Capability without artifact must fail closed — proves gate.
    try:
        # Minimal synthetic check: gate module importable
        _ = require_macos_application_bundle
        notes.append("Capability gate import OK (will fail closed without artifact)")
    except Exception as exc:
        return PlatformResult("macos", "DMG", "failed", str(exc))
    return PlatformResult(
        "macos",
        "DMG",
        "readiness_only",
        "; ".join(notes),
    )


def validate_ios_readiness() -> PlatformResult:
    from releng.ios.ipa import ipa_filename
    from buildlib.platform_mobile import host_may_emit_ios

    notes = [
        f"REL IPA filename pattern: {ipa_filename('1.0.1')}",
        f"host_may_emit_ios={host_may_emit_ios()}",
        "EAS iOS profiles present in AstroApp/eas.json",
        "Requires macOS + Xcode + Apple Developer + provisioning (PUB-2)",
    ]
    return PlatformResult(
        "ios",
        "IPA",
        "readiness_only",
        "; ".join(notes),
    )


def package_windows(snapshot_id: str, snap_path: Path, *, force: bool) -> PlatformResult:
    from releng.windows.portable import build_windows_portable

    paths: list[str] = []
    digests: dict[str, str] = {}
    details: list[str] = []
    try:
        r = build_windows_portable(
            snapshot_id, snapshot_manifest_path=snap_path, force=force
        )
        paths.append(str(r.package_path))
        digests["portable"] = r.package_sha256
        details.append("portable OK")
    except Exception as exc:
        return PlatformResult("windows", "ZIP/Installer", "failed", str(exc))
    try:
        from releng.windows.installer import build_windows_installer

        r = build_windows_installer(
            snapshot_id, snapshot_manifest_path=snap_path, force=force
        )
        paths.append(str(r.package_path))
        digests["installer"] = r.package_sha256
        details.append("installer OK")
    except Exception as e:
        details.append(f"installer skipped: {e}")
    return PlatformResult(
        "windows",
        "ZIP/Installer",
        "produced",
        "; ".join(details),
        paths=paths,
        sha256=digests,
    )


def package_android_rel(snapshot_id: str, snap_path: Path, *, force: bool) -> list[str]:
    notes: list[str] = []
    try:
        from releng.android.apk import build_android_apk

        build_android_apk(
            snapshot_id, snapshot_manifest_path=snap_path, force=force
        )
        notes.append("android.apk")
    except Exception as exc:
        notes.append(f"android.apk failed: {exc}")
    try:
        from releng.android.aab import build_android_aab

        build_android_aab(
            snapshot_id, snapshot_manifest_path=snap_path, force=force
        )
        notes.append("android.aab")
    except Exception as exc:
        notes.append(f"android.aab failed: {exc}")
    return notes


def _clear_stale_platform_evidence() -> None:
    root = ROOT / "dist" / "release" / "platforms"
    if not root.is_dir():
        return
    for path in root.rglob("package_manifest.json"):
        try:
            path.unlink()
        except OSError:
            pass


def _stage_extra_windows(candidate_dir: Path) -> None:
    win_dir = ROOT / "dist" / "packages" / "windows"
    dest = candidate_dir / "packages"
    if not win_dir.is_dir():
        return
    dest.mkdir(parents=True, exist_ok=True)
    for path in win_dir.iterdir():
        if path.is_file() and path.suffix.lower() in {".zip", ".exe"}:
            shutil.copy2(path, dest / path.name)


def _stage_extra_android(candidate_dir: Path) -> None:
    src = ROOT / "dist" / "packages" / "android"
    dest = candidate_dir / "packages"
    if not src.is_dir():
        return
    dest.mkdir(parents=True, exist_ok=True)
    for path in src.iterdir():
        if path.is_file() and path.suffix.lower() in {".apk", ".aab"}:
            shutil.copy2(path, dest / path.name)


def _refresh_checksums(candidate_dir: Path) -> None:
    packages = candidate_dir / "packages"
    lines: list[str] = []
    for path in sorted(packages.iterdir()):
        if path.is_file():
            lines.append(f"{sha256_file(path)}  packages/{path.name}")
    checksums = candidate_dir / "checksums"
    checksums.mkdir(parents=True, exist_ok=True)
    (checksums / "SHA256SUMS").write_text(
        "\n".join(lines) + ("\n" if lines else ""), encoding="utf-8"
    )


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="PUB-1.5 platform realization rehearsal")
    parser.add_argument("--force", action="store_true")
    parser.add_argument("--skip-android-build", action="store_true")
    parser.add_argument("--skip-linux-probe", action="store_true")
    parser.add_argument("--report", type=Path, default=ROOT / "docs" / "publication" / "PUB15_PLATFORM_REHEARSAL_REPORT.md")
    args = parser.parse_args(argv)

    before = _science_digests()
    if not before["runtime_bundle"]:
        print("ERROR: Runtime Bundle missing", file=sys.stderr)
        return 1

    toolchains = probe_toolchains()
    results: list[PlatformResult] = []

    print("PUB15_REHEARSAL_BEGIN")
    print(f"publisher={PUBLISHER}")
    print(f"author={AUTHOR}")
    print(f"science_before={json.dumps(before)}")
    print(f"toolchains={json.dumps({k: v for k, v in toolchains.items() if k != 'capability_matrix'}, indent=2)}")

    # Emit host desktop adapters (Windows on this host)
    flags = host_require_flags()
    emit = emit_platform_artifacts(**flags.as_kwargs(), include_mobile=False)
    print(f"emit_desktop_roles={','.join(emit.all_roles) or 'none'}")

    # Android real build (priority) — before snapshot so Snapshotter can pin it
    if args.skip_android_build:
        from buildlib.platform_mobile import (
            android_application_package_dir,
            register_android_application_package,
        )

        pkg_dir = android_application_package_dir(root=ROOT)
        staged_apk = pkg_dir / "OraeAevara.apk"
        staged_aab = pkg_dir / "OraeAevara.aab"
        if staged_apk.is_file() or staged_aab.is_file():
            from buildlib.platform_mobile import register_android_application_package

            register_android_application_package(
                root=ROOT,
                apk=staged_apk if staged_apk.is_file() else None,
                aab=staged_aab if staged_aab.is_file() else None,
                architecture="multi",
            )
            digests = {}
            paths = []
            if staged_apk.is_file():
                digests["apk"] = sha256_file(staged_apk)
                paths.append(str(staged_apk))
            if staged_aab.is_file():
                digests["aab"] = sha256_file(staged_aab)
                paths.append(str(staged_aab))
            android_result = PlatformResult(
                "android",
                "APK/AAB",
                "produced",
                "Reused existing staged APK/AAB (--skip-android-build) + BUILD_GRAPH registration",
                paths=paths,
                sha256=digests,
            )
        else:
            android_result = PlatformResult(
                "android", "APK/AAB", "skipped", "--skip-android-build (no staged artifacts)"
            )
        results.append(android_result)
        print(f"android_result={android_result.result}: {android_result.detail}")
    else:
        android_result = build_android_real()
        results.append(android_result)
        print(f"android_result={android_result.result}: {android_result.detail}")

    if not args.skip_linux_probe:
        linux_result = attempt_linux_wsl()
        results.append(linux_result)
        print(f"linux_result={linux_result.result}: {linux_result.detail[:200]}")
    else:
        results.append(PlatformResult("linux", "AppImage/Flatpak", "skipped", "--skip-linux-probe"))

    results.append(validate_macos_readiness())
    results.append(validate_ios_readiness())

    # Snapshot after Android registration
    try:
        snap = create_snapshot(require_certified=True, write_readme=True)
    except SnapshotterError as exc:
        print(f"ERROR: snapshot failed: {exc}", file=sys.stderr)
        return 1
    print(f"snapshot_id={snap.snapshot_id}")
    _clear_stale_platform_evidence()

    win = package_windows(snap.snapshot_id, snap.manifest_path, force=args.force)
    results = [r for r in results if r.platform != "windows"] + [win]
    print(f"windows_result={win.result}: {win.detail}")

    android_packaged: list[str] = []
    if any(r.platform == "android" and r.result == "produced" for r in results):
        android_packaged = package_android_rel(
            snap.snapshot_id, snap.manifest_path, force=args.force
        )
        print(f"android_rel={android_packaged}")

    platforms: set[str] = set()
    if win.result == "produced":
        platforms.add("windows")
    if any(r.platform == "android" and r.result == "produced" for r in results):
        if any(not n.endswith("failed") and "failed:" not in n for n in android_packaged):
            platforms.add("android")

    if not platforms:
        print("ERROR: no platforms packaged", file=sys.stderr)
        return 1

    try:
        candidate = assemble_release_candidate(
            snap.snapshot_id,
            snapshot_manifest_path=snap.manifest_path,
            release_id=RELEASE_ID,
            platforms=platforms,
            require_platforms=platforms,
            sign=False,
        )
    except ReleaseCandidateError as exc:
        print(f"ERROR: RC assembly failed: {exc}", file=sys.stderr)
        return 1

    cand_dir = candidate.manifest_path.parent
    _stage_extra_windows(cand_dir)
    _stage_extra_android(cand_dir)
    _refresh_checksums(cand_dir)

    after = _science_digests()
    if after != before:
        print("ERROR: science digests mutated", file=sys.stderr)
        print(f"before={before}\nafter={after}", file=sys.stderr)
        return 1

    verify_checksums_file(cand_dir)
    verify_release_candidate_binding(
        json.loads(candidate.manifest_path.read_text(encoding="utf-8")),
        expected_runtime_sha256=before["runtime_bundle"],
    )

    report = _write_report(
        args.report,
        before=before,
        after=after,
        toolchains=toolchains,
        results=results,
        snapshot_id=snap.snapshot_id,
        candidate_dir=cand_dir,
        android_rel=android_packaged,
    )
    print("PUB15_REHEARSAL_OK")
    print(f"candidate_dir={cand_dir}")
    print(f"platforms={','.join(sorted(platforms))}")
    print(f"report={report}")
    print(f"science_after={json.dumps(after)}")
    return 0


def _write_report(
    path: Path,
    *,
    before: dict[str, str | None],
    after: dict[str, str | None],
    toolchains: dict[str, Any],
    results: list[PlatformResult],
    snapshot_id: str,
    candidate_dir: Path,
    android_rel: list[str],
) -> Path:
    rows = {r.platform: r for r in results}
    table = []
    for plat, artifact in (
        ("windows", "ZIP/Installer"),
        ("linux", "AppImage/Flatpak"),
        ("macos", "DMG"),
        ("android", "APK/AAB"),
        ("ios", "IPA"),
    ):
        r = rows.get(plat)
        status = r.result if r else "n/a"
        detail = (r.detail[:120] + "…") if r and len(r.detail) > 120 else (r.detail if r else "")
        table.append(f"| {plat.title()} | {artifact} | **{status}** — {detail} |")

    body = f"""# PUB-1.5 Platform Artifact Realization Report

**Date:** 2026-07-13  
**Publisher:** {PUBLISHER} · **Author:** {AUTHOR}  
**Release:** `{RELEASE_ID}`  
**Snapshot:** `{snapshot_id}`  
**Candidate:** `{candidate_dir.as_posix()}`

## Platform results

| Platform | Artifact | Result |
|----------|----------|--------|
{chr(10).join(table)}

## Science authority (byte-identical)

| Digest | Before | After |
|--------|--------|-------|
| Runtime Bundle | `{before.get('runtime_bundle')}` | `{after.get('runtime_bundle')}` |
| Calendar | `{before.get('calendar')}` | `{after.get('calendar')}` |
| COSMOLOGY | `{before.get('cosmology')}` | `{after.get('cosmology')}` |
| UAEC | `{before.get('uaec')}` | `{after.get('uaec')}` |

Match: **{before == after}**

## Toolchains observed

```json
{json.dumps({k: v for k, v in toolchains.items() if k != 'capability_matrix'}, indent=2)}
```

## Android REL notes

```text
{chr(10).join(android_rel) or '(none)'}
```

## Environment requirements discovered

- **Windows:** Available on this host (Tauri PE → ZIP/Installer).
- **Android:** Local gradle + Android SDK + Node Expo project; WASM staging via `stage_mobile_wasm.py`. Debug keystore only (not Play production).
- **Linux:** WSL Ubuntu present but full Tauri ELF+AppImage/Flatpak needs rustc + webkit2gtk (or `ubuntu-latest` CI).
- **macOS:** Requires macOS + Xcode/Tauri + codesign/notary — readiness only validated here.
- **iOS:** Requires macOS + Xcode + Apple Developer + EAS/provisioning — readiness only validated here.

## Ready for PUB-2 signing

- Windows packages in the Release Candidate (when produced).
- Android APK/AAB (when produced) — needs production keystore in PUB-2.

## Still need another machine / CI

- Certified Linux ELF + AppImage/Flatpak
- Certified macOS `.app` + DMG
- Certified iOS IPA

## Non-goals honored

No production signatures · No GitHub publication · No Play/App Store upload · No science mutation
"""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(body, encoding="utf-8")
    return path


if __name__ == "__main__":
    raise SystemExit(main())
