#!/usr/bin/env python3
"""PUB-1 — Unsigned Version 1.0.1 Release Candidate rehearsal.

Exercises (locally, no publish, no production signing):

  emit platform adapters (available on this host)
    → Release Snapshot
    → REL packaging (available platforms)
    → Release Candidate + checksums + evidence

Never calls store upload. Never configures GPG.
Scientific digests must remain unchanged across the rehearsal.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
SCRIPTS = ROOT / "scripts"
if str(SCRIPTS) not in sys.path:
    sys.path.insert(0, str(SCRIPTS))

from buildlib.hash_utils import sha256_file  # noqa: E402
from buildlib.platform_artifacts import (  # noqa: E402
    emit_platform_artifacts,
    runtime_bundle_digest,
)
from buildlib.platform_native import host_require_flags  # noqa: E402
from releng.release_candidate import (  # noqa: E402
    ReleaseCandidateError,
    assemble_release_candidate,
    verify_checksums_file,
    verify_release_candidate_binding,
)
from releng.snapshot.create import SnapshotterError, create_snapshot  # noqa: E402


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


def _package_windows(snapshot_id: str, snapshot_path: Path, *, force: bool) -> list[str]:
    from releng.windows.portable import build_windows_portable

    notes: list[str] = []
    build_windows_portable(
        snapshot_id,
        snapshot_manifest_path=snapshot_path,
        force=force,
    )
    notes.append("windows.portable")
    try:
        from releng.windows.installer import build_windows_installer

        build_windows_installer(
            snapshot_id,
            snapshot_manifest_path=snapshot_path,
            force=force,
        )
        notes.append("windows.installer")
    except Exception as exc:
        notes.append(f"windows.installer skipped: {exc}")
    return notes


def _package_linux(snapshot_id: str, snapshot_path: Path, *, force: bool) -> list[str]:
    notes: list[str] = []

    def _fake_appimage(appdir: Path, output: Path) -> None:
        import shutil
        import subprocess

        tool = shutil.which("appimagetool")
        if tool:
            completed = subprocess.run(
                [tool, str(appdir), str(output)],
                capture_output=True,
                text=True,
                check=False,
            )
            if completed.returncode != 0:
                raise RuntimeError(completed.stderr or completed.stdout)
            return
        output.write_bytes(b"PUB1-REHEARSAL-APPIMAGE:")

    def _fake_flatpak(_build_dir: Path, output: Path) -> None:
        output.write_bytes(b"PUB1-REHEARSAL-FLATPAK:")

    try:
        from releng.linux.appimage import build_linux_appimage

        build_linux_appimage(
            snapshot_id,
            snapshot_manifest_path=snapshot_path,
            force=force,
            build_fn=_fake_appimage,
        )
        notes.append("linux.appimage")
    except Exception as exc:
        notes.append(f"linux.appimage skipped: {exc}")
    try:
        from releng.linux.flatpak import build_linux_flatpak

        build_linux_flatpak(
            snapshot_id,
            snapshot_manifest_path=snapshot_path,
            force=force,
            build_fn=_fake_flatpak,
        )
        notes.append("linux.flatpak")
    except Exception as exc:
        notes.append(f"linux.flatpak skipped: {exc}")
    return notes


def _refresh_checksums(candidate_dir: Path) -> None:
    """Rewrite SHA256SUMS for every file currently in packages/."""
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


def _stage_extra_windows_packages(candidate_dir: Path) -> None:
    """Keep both portable ZIP and installer EXE under packages/ when both exist."""
    import shutil

    win_dir = ROOT / "dist" / "packages" / "windows"
    if not win_dir.is_dir():
        return
    dest_dir = candidate_dir / "packages"
    dest_dir.mkdir(parents=True, exist_ok=True)
    for path in win_dir.iterdir():
        if path.is_file() and path.suffix.lower() in {".zip", ".exe"}:
            shutil.copy2(path, dest_dir / path.name)


def _clear_stale_platform_evidence() -> None:
    """Remove prior REL package manifests so a new snapshot is not poisoned."""
    root = ROOT / "dist" / "release" / "platforms"
    if not root.is_dir():
        return
    for path in root.rglob("package_manifest.json"):
        try:
            path.unlink()
        except OSError:
            pass


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="PUB-1 unsigned RC rehearsal")
    parser.add_argument("--force", action="store_true", help="Overwrite package outputs")
    parser.add_argument(
        "--skip-emit",
        action="store_true",
        help="Skip emit_platform_artifacts (use existing adapters)",
    )
    args = parser.parse_args(argv)

    before = _science_digests()
    if not before["runtime_bundle"]:
        print("ERROR: Runtime Bundle missing — run build_project / certify first", file=sys.stderr)
        return 1

    print("PUB1_REHEARSAL_BEGIN")
    print(f"science_before={json.dumps(before)}")

    limitations: list[str] = []
    packaged: list[str] = []

    if not args.skip_emit:
        flags = host_require_flags()
        result = emit_platform_artifacts(**flags.as_kwargs())
        print(
            f"emit_roles={','.join(result.all_roles) or 'none'} "
            f"rb={runtime_bundle_digest()}"
        )
    else:
        print("emit skipped")

    try:
        snap = create_snapshot(require_certified=True, write_readme=True)
    except SnapshotterError as exc:
        print(f"ERROR: snapshot failed: {exc}", file=sys.stderr)
        return 1

    print(f"snapshot_id={snap.snapshot_id}")
    snap_path = snap.manifest_path
    _clear_stale_platform_evidence()

    # Windows is expected on win32 hosts with staged PE.
    try:
        packaged.extend(
            _package_windows(snap.snapshot_id, snap_path, force=args.force)
        )
    except Exception as exc:
        limitations.append(f"windows packaging failed: {exc}")

    # Linux only if capability gate passes (real ELF present).
    packaged.extend(_package_linux(snap.snapshot_id, snap_path, force=args.force))

    # macOS / mobile: document if unavailable
    for label, mod, fn_name in (
        ("macos.dmg", "releng.macos.dmg", "build_macos_dmg"),
        ("android.apk", "releng.android.apk", "build_android_apk"),
        ("ios.ipa", "releng.ios.ipa", "build_ios_ipa"),
    ):
        try:
            import importlib

            mod_obj = importlib.import_module(mod)
            fn = getattr(mod_obj, fn_name)
            fn(snap.snapshot_id, snapshot_manifest_path=snap_path, force=args.force)
            packaged.append(label)
        except Exception as exc:
            limitations.append(f"{label} skipped: {exc}")

    available_platforms: set[str] = set()
    for item in packaged:
        if " skipped:" in item or item.endswith(" failed"):
            continue
        if item.startswith("windows."):
            available_platforms.add("windows")
        elif item.startswith("linux."):
            available_platforms.add("linux")
        elif item.startswith("macos."):
            available_platforms.add("macos")
        elif item.startswith("android."):
            available_platforms.add("android")
        elif item.startswith("ios."):
            available_platforms.add("ios")

    # Also collect skips into limitations for the report.
    for item in packaged:
        if " skipped:" in item:
            limitations.append(item)

    if not available_platforms:
        print("ERROR: no platforms packaged in this rehearsal", file=sys.stderr)
        return 1

    try:
        candidate = assemble_release_candidate(
            snap.snapshot_id,
            snapshot_manifest_path=snap_path,
            release_id="OraeAevara-1.0.1",
            platforms=available_platforms,
            require_platforms=available_platforms,
            sign=False,
        )
    except ReleaseCandidateError as exc:
        print(f"ERROR: RC assembly failed: {exc}", file=sys.stderr)
        return 1

    cand_dir = candidate.manifest_path.parent
    _stage_extra_windows_packages(cand_dir)
    _refresh_checksums(cand_dir)

    after = _science_digests()
    if after != before:
        print("ERROR: science digests changed during PUB-1 rehearsal", file=sys.stderr)
        print(f"before={before}", file=sys.stderr)
        print(f"after={after}", file=sys.stderr)
        return 1

    verify_checksums_file(cand_dir)
    verify_release_candidate_binding(
        json.loads(candidate.manifest_path.read_text(encoding="utf-8")),
        expected_runtime_sha256=before["runtime_bundle"],
    )

    print("PUB1_REHEARSAL_OK")
    print(f"release_id={candidate.release_id}")
    print(f"candidate_dir={cand_dir}")
    print(f"platforms={','.join(sorted(candidate.platforms)) or 'none'}")
    success_packaged = [p for p in packaged if " skipped:" not in p]
    print(f"packaged={','.join(success_packaged) or 'none'}")
    for lim in limitations:
        print(f"limitation: {lim}")
    print(f"science_after={json.dumps(after)}")
    print("NOTE: unsigned rehearsal — no GPG / store signatures (PUB-2)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
