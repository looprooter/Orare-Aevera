#!/usr/bin/env python3
"""
Phase 25.C7 — Windows installer and portable bundle builder.

Outputs:
  dist/windows/OraeAevara_Setup.exe
  dist/windows/OraeAevara_Portable.zip
  dist/windows/release_manifest.json
  dist/windows/signature.txt
"""

from __future__ import annotations

import argparse
import os
import shutil
import subprocess
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

from release.build_provenance_gate import assert_build_provenance_gate, write_provenance_gate_report
from release.hash_utils import sha256_file
from release.embedded_frontend_cert import assert_embedded_frontend_certified, resolve_staged_paths
from release.installer_assets import (
    assert_certified_wasm_matches_freeze_lock,
    assert_wasm_tree_matches_certified,
    copy_release_metadata_to,
    embed_installer_assets,
    synchronize_package_wasm_metadata,
)
from release.runtime_identity import (
    assert_runtime_identity_parity,
    assert_staged_frontend_byte_parity,
    write_runtime_identity,
)
from release.installer_config import (
    load_installer_config,
    windows_output_dir,
    windows_staging_dir,
)
from release.installer_seal import verify_installer_seal
from release.manifest_verify import verify_embedded_release_assets

INNO_ISS = ROOT / "packaging" / "windows" / "OraeAevara.iss"
INNO_CANDIDATES = (
    Path(r"C:\Program Files (x86)\Inno Setup 6\ISCC.exe"),
    Path(r"C:\Program Files\Inno Setup 6\ISCC.exe"),
)


def _sha256(path: Path) -> str:
    return sha256_file(path)


def _find_inno() -> Path | None:
    for path in INNO_CANDIDATES:
        if path.is_file():
            return path
    resolved = shutil.which("ISCC") or shutil.which("iscc")
    return Path(resolved) if resolved else None


def _run(cmd: list[str], *, cwd: Path | None = None) -> None:
    print("+", " ".join(cmd))
    subprocess.run(cmd, cwd=cwd or ROOT, check=True)


def _safe_rmtree(path: Path) -> None:
    if not path.exists():
        return
    try:
        shutil.rmtree(path)
    except PermissionError:
        backup = path.with_name(path.name + "_old")
        if backup.exists():
            shutil.rmtree(backup, ignore_errors=True)
        path.rename(backup)


def build_staging(*, force_embedded: bool, stage_only: bool = False) -> Path:
    certified_hash = assert_certified_wasm_matches_freeze_lock()
    print(f"Certified WASM SHA256 (freeze lock): {certified_hash}")

    # Propagate certified WASM into mobile assets + frontend export before Tauri stage.
    _run([sys.executable, str(ROOT / "scripts" / "stage_mobile_wasm.py")])
    _run(
        [
            sys.executable,
            str(ROOT / "scripts" / "build_static_frontend.py"),
            "--runtime-mode",
            "release",
        ]
    )

    from release.install_manifest import write_embedded_install_manifest

    source_dist = ROOT / "frontend" / "dist"
    write_embedded_install_manifest(source_dist)
    print("  embedded install manifest -> frontend/dist/install_manifest.json")

    staging = windows_staging_dir()
    _safe_rmtree(staging)

    tauri_cmd = [sys.executable, str(ROOT / "scripts" / "build_tauri_release.py")]
    if stage_only:
        tauri_cmd.append("--stage-only")
    _run(tauri_cmd)

    cmd = [
        sys.executable,
        str(ROOT / "scripts" / "build_orae_aevara_package.py"),
        "--output-dir",
        str(staging),
    ]
    if force_embedded:
        cmd.append("--force-embedded")
    _run(cmd)
    _run([sys.executable, str(ROOT / "scripts" / "build_app_icon_ico.py")])
    _run(
        [
            sys.executable,
            str(ROOT / "scripts" / "build_orae_aevara_exe.py"),
            "--output",
            str(staging / "OraeAevara.exe"),
        ]
    )
    release_notes = ROOT / "docs" / "archive" / "ORAE_AEVARA_v1_0_1_RELEASE.md"
    if not release_notes.is_file():
        release_notes = ROOT / "docs" / "ORAE_AEVARA_v1_0_1_RELEASE.md"
    if release_notes.is_file():
        shutil.copy2(release_notes, staging / "RELEASE_NOTES.md")

    embed_installer_assets(staging)
    synchronize_package_wasm_metadata(staging)
    assert_wasm_tree_matches_certified(staging)

    staged_dist, staged_exe, staged_ter = resolve_staged_paths(staging)
    assert_embedded_frontend_certified(
        dist_dir=staged_dist,
        exe_path=staged_exe,
        ter_file=staged_ter,
        package_tree=staging,
    )
    source_dist = ROOT / "frontend" / "dist"
    assert_staged_frontend_byte_parity(source_dist=source_dist, package_tree=staging)
    write_runtime_identity(
        dist_dir=staged_dist,
        tauri_exe=staged_exe,
        ter_file=staged_ter,
        package_tree=staging,
    )
    assert_runtime_identity_parity(
        dist_dir=staged_dist,
        tauri_exe=staged_exe,
        package_tree=staging,
    )

    asset_result = verify_embedded_release_assets(staging)
    if asset_result.errors:
        raise RuntimeError(
            "staging release asset verification failed:\n  " + "\n  ".join(asset_result.errors)
        )

    seal_errors = verify_installer_seal(staging)
    if seal_errors:
        raise RuntimeError("installer seal verification failed:\n  " + "\n  ".join(seal_errors))

    from release.install_manifest import (
        materialize_canonical_wasm_copy,
        validate_staged_installation,
        write_install_manifest,
    )

    materialize_canonical_wasm_copy(staging)
    write_install_manifest(staging)
    install_errors = validate_staged_installation(staging)
    if install_errors:
        raise RuntimeError(
            "installation validation failed before packaging:\n  "
            + "\n  ".join(install_errors)
        )
    print("  installation validation: PASS")

    return staging


def build_portable_zip(staging: Path, output_zip: Path) -> Path:
    output_zip.parent.mkdir(parents=True, exist_ok=True)
    if output_zip.exists():
        output_zip.unlink()
    with zipfile.ZipFile(output_zip, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=6) as zf:
        for path in sorted(staging.rglob("*")):
            if path.is_file():
                zf.write(path, path.relative_to(staging).as_posix())
    print(f"Portable ZIP: {output_zip}")
    return output_zip


def build_installer_exe(*, config_version: str, staging: Path, output_dir: Path) -> Path | None:
    iscc = _find_inno()
    if iscc is None:
        print("warning: Inno Setup (ISCC.exe) not found — skipping OraeAevara_Setup.exe")
        print("         Install Inno Setup 6: https://jrsoftware.org/isinfo.php")
        return None

    output_dir.mkdir(parents=True, exist_ok=True)
    iss_parent = INNO_ISS.parent
    staging_rel = Path(os_path_rel(staging, iss_parent))
    output_rel = Path(os_path_rel(output_dir, iss_parent))

    _run(
        [
            str(iscc),
            f"/DMyAppVersion={config_version}",
            f"/DOutputDirRel={output_rel.as_posix()}",
            f"/DStagingDirRel={staging_rel.as_posix()}",
            str(INNO_ISS.name),
        ],
        cwd=iss_parent,
    )
    setup = output_dir / "OraeAevara_Setup.exe"
    return setup if setup.is_file() else None


def os_path_rel(path: Path, base: Path) -> str:
    return Path(os.path.relpath(path.resolve(), base.resolve())).as_posix()


def build_windows_installer(*, force_embedded: bool = False, skip_installer: bool = False, stage_only: bool = False) -> Path:
    config = load_installer_config()
    output_dir = windows_output_dir()
    output_dir.mkdir(parents=True, exist_ok=True)

    staging = build_staging(force_embedded=force_embedded, stage_only=stage_only)
    portable = build_portable_zip(staging, output_dir / config.windows_portable_name())

    setup_exe = None
    if not skip_installer:
        staged_dist, staged_exe, _staged_ter = resolve_staged_paths(staging)
        source_dist = ROOT / "frontend" / "dist"
        gate_report = assert_build_provenance_gate(
            dist_dir=source_dist,
            tauri_exe=staged_exe,
            package_tree=staging,
        )
        report_path = ROOT / "dist" / "ci" / "phase_10_9q_provenance_gate_report.json"
        write_provenance_gate_report(report_path, gate_report)
        print(f"  build provenance gate: PASS -> {report_path.relative_to(ROOT)}")
        setup_exe = build_installer_exe(
            config_version=config.version,
            staging=staging,
            output_dir=output_dir,
        )

    copy_release_metadata_to(output_dir)

    checksum_lines: list[str] = []
    for path in sorted(output_dir.iterdir()):
        if path.is_file() and path.name != "SHA256SUMS.txt":
            checksum_lines.append(f"{_sha256(path)}  {path.name}")
    (output_dir / "SHA256SUMS.txt").write_text("\n".join(checksum_lines) + "\n", encoding="utf-8")

    print(f"\nWindows release artifacts -> {output_dir.relative_to(ROOT)}")
    if setup_exe:
        print(f"  Setup: {setup_exe.name}")
    print(f"  Portable: {portable.name}")
    return output_dir


def main() -> int:
    parser = argparse.ArgumentParser(description="Build Orae Aevara Windows installer bundle")
    parser.add_argument("--force-embedded", action="store_true")
    parser.add_argument("--skip-installer", action="store_true")
    parser.add_argument(
        "--stage-only",
        action="store_true",
        help=(
            "Reuse validated Tauri binary when provenance matches; "
            "fails if frontend export requires recompile"
        ),
    )
    args = parser.parse_args()
    try:
        build_windows_installer(
            force_embedded=args.force_embedded,
            skip_installer=args.skip_installer,
            stage_only=args.stage_only,
        )
    except Exception as exc:  # noqa: BLE001
        print(f"Windows installer build failed: {exc}", file=sys.stderr)
        return 1
    print("BUILD_WINDOWS_INSTALLER_OK")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
