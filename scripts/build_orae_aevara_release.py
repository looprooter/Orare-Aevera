#!/usr/bin/env python3
"""
Phase 20.7 — build Orae Aevara v1.0.1 release bundle.

Produces:
  dist/OraeAevara_v1.0.1/
    OraeAevara_Setup.exe      (when Inno Setup is available)
    OraeAevara_Portable.zip
    RELEASE_NOTES.md
    LICENSE.txt
    SHA256SUMS.txt
"""

from __future__ import annotations

import argparse
import hashlib
import shutil
import subprocess
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PRODUCT_VERSION = "1.0.1"
STAGING_DIR = ROOT / "dist" / "OraeAevara_staging"
RELEASE_DIR = ROOT / "dist" / f"OraeAevara_v{PRODUCT_VERSION}"
INNO_ISS = ROOT / "packaging" / "windows" / "OraeAevara.iss"
INNO_CANDIDATES = (
    Path(r"C:\Program Files (x86)\Inno Setup 6\ISCC.exe"),
    Path(r"C:\Program Files\Inno Setup 6\ISCC.exe"),
)


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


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
        # Windows file locks — rename aside and continue.
        backup = path.with_name(path.name + "_old")
        if backup.exists():
            shutil.rmtree(backup, ignore_errors=True)
        path.rename(backup)


def build_staging(*, force_embedded: bool) -> Path:
    _safe_rmtree(STAGING_DIR)
    cmd = [
        sys.executable,
        str(ROOT / "scripts" / "build_orae_aevara_package.py"),
        "--output-dir",
        str(STAGING_DIR),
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
            str(STAGING_DIR / "OraeAevara.exe"),
        ]
    )
    shutil.copy2(ROOT / "docs" / "ORAE_AEVARA_v1_0_1_RELEASE.md", STAGING_DIR / "RELEASE_NOTES.md")
    return STAGING_DIR


def build_portable_zip(staging: Path, output_zip: Path) -> None:
    output_zip.parent.mkdir(parents=True, exist_ok=True)
    if output_zip.exists():
        output_zip.unlink()
    with zipfile.ZipFile(output_zip, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=6) as zf:
        for path in sorted(staging.rglob("*")):
            if path.is_file():
                zf.write(path, path.relative_to(staging).as_posix())
    print(f"Portable ZIP: {output_zip}")


def build_installer() -> Path | None:
    iscc = _find_inno()
    if iscc is None:
        print("warning: Inno Setup (ISCC.exe) not found — skipping OraeAevara_Setup.exe")
        print("         Install Inno Setup 6: https://jrsoftware.org/isinfo.php")
        return None
    RELEASE_DIR.mkdir(parents=True, exist_ok=True)
    _run([str(iscc), str(INNO_ISS)], cwd=INNO_ISS.parent)
    setup = RELEASE_DIR / "OraeAevara_Setup.exe"
    return setup if setup.is_file() else None


def assemble_release_bundle(*, portable_zip: Path, setup_exe: Path | None) -> Path:
    RELEASE_DIR.mkdir(parents=True, exist_ok=True)
    shutil.copy2(ROOT / "docs" / "ORAE_AEVARA_v1_0_1_RELEASE.md", RELEASE_DIR / "RELEASE_NOTES.md")
    shutil.copy2(ROOT / "LICENSE.txt", RELEASE_DIR / "LICENSE.txt")
    if portable_zip.is_file():
        dest = RELEASE_DIR / portable_zip.name
        if portable_zip.resolve() != dest.resolve():
            shutil.copy2(portable_zip, dest)
    if setup_exe and setup_exe.is_file():
        dest = RELEASE_DIR / setup_exe.name
        if setup_exe.resolve() != dest.resolve():
            shutil.copy2(setup_exe, dest)

    checksum_lines: list[str] = []
    for path in sorted(RELEASE_DIR.iterdir()):
        if path.is_file() and path.name != "SHA256SUMS.txt":
            checksum_lines.append(f"{_sha256(path)}  {path.name}")
    (RELEASE_DIR / "SHA256SUMS.txt").write_text("\n".join(checksum_lines) + "\n", encoding="utf-8")
    print(f"Release bundle: {RELEASE_DIR}")
    return RELEASE_DIR


def main() -> int:
    parser = argparse.ArgumentParser(description="Build Orae Aevara v1.0.1 release bundle")
    parser.add_argument("--force-embedded", action="store_true")
    parser.add_argument("--skip-installer", action="store_true")
    args = parser.parse_args()

    staging = build_staging(force_embedded=args.force_embedded)
    portable_zip = RELEASE_DIR / "OraeAevara_Portable.zip"
    build_portable_zip(staging, portable_zip)

    setup_exe = None
    if not args.skip_installer:
        setup_exe = build_installer()

    assemble_release_bundle(portable_zip=portable_zip, setup_exe=setup_exe)

    print("\nRelease build complete.")
    if setup_exe is None and not args.skip_installer:
        print("Install Inno Setup 6 and re-run to produce OraeAevara_Setup.exe")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
