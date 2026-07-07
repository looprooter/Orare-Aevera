#!/usr/bin/env python3
"""
Phase CLEAN-14 — minimal Tauri build and desktop tree staging.

Production build chain only: compile Tauri + copy frontend/dist + WASM.
No provenance, runtime identity, installer sealing, or package mutation.
"""

from __future__ import annotations

import os
import platform
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
TAURI_DIR = ROOT / "tauri"
TAURI_SRC = TAURI_DIR / "src-tauri"
sys.path.insert(0, str(ROOT))
from buildlib.dist_layout import ARTIFACT_DESKTOP, ARTIFACT_FRONTEND
from buildlib.release_provenance import (
    ProvenanceError,
    assert_embed_parity,
    needs_tauri_rebuild,
    read_fpr,
    read_ter,
    ter_path,
    write_ter,
)

DESKTOP_TAURI_DIR = ARTIFACT_DESKTOP


def tauri_cargo_target_dir() -> Path:
    return TAURI_SRC / "target"


def tauri_cargo_release_dir() -> Path:
    return tauri_cargo_target_dir() / "release"


def desktop_tauri_output_dir() -> Path:
    return DESKTOP_TAURI_DIR


def _resolve_npm() -> str:
    if sys.platform == "win32":
        found = shutil.which("npm") or shutil.which("npm.cmd")
        if found:
            return found
        raise RuntimeError("npm not found — required to build Tauri at release time")

    for name in ("npm", "npm.cmd"):
        found = shutil.which(name)
        if found and not found.replace("\\", "/").startswith("/mnt/c/"):
            return found
    raise RuntimeError(
        "npm not found in Linux PATH — install Node.js inside WSL (Windows npm is not usable)"
    )


def _tauri_build_env() -> dict[str, str]:
    env = os.environ.copy()
    env["ORAE_PRODUCT_RUNTIME"] = "release"
    env["ORAE_PACKAGE_ROOT"] = str(ROOT)
    env["CARGO_TARGET_DIR"] = str(TAURI_SRC / "target")
    if sys.platform == "linux":
        path_entries = [
            entry
            for entry in env.get("PATH", "").split(":")
            if entry and not entry.startswith("/mnt/c/")
        ]
        env["PATH"] = ":".join(path_entries)
    return env


def _run(cmd: list[str], *, cwd: Path | None = None, env: dict[str, str] | None = None) -> None:
    print("+", " ".join(cmd))
    subprocess.run(cmd, cwd=cwd or ROOT, check=True, env=env or os.environ.copy())


def find_tauri_cargo_binary() -> Path | None:
    target = tauri_cargo_release_dir()
    if sys.platform == "win32":
        candidates = [target / "orae-aevara.exe", target / "OraeAevara.exe"]
    else:
        candidates = [target / "orae-aevara", target / "OraeAevara"]
    for path in candidates:
        if path.is_file():
            return path
    return None


def _frontend_dist_dir() -> Path:
    return ARTIFACT_FRONTEND


def _compile_tauri_release(*, skip_npm: bool = False) -> None:
    if not TAURI_DIR.is_dir():
        raise FileNotFoundError(f"missing Tauri project: {TAURI_DIR}")

    frontend = _frontend_dist_dir() / "index.html"
    if not frontend.is_file():
        raise FileNotFoundError(
            "dist/artifacts/frontend missing — run scripts/build_static_frontend.py --runtime-mode release"
        )

    wasm_asset = frontend.parent / "assets" / "wasm" / "engine.wasm"
    if not wasm_asset.is_file():
        raise FileNotFoundError(
            "dist/artifacts/frontend/assets/wasm/engine.wasm missing — rebuild static frontend (release)"
        )

    if not skip_npm:
        npm = _resolve_npm()
        _run([npm, "install", "--no-audit", "--no-fund"], cwd=TAURI_DIR)

    npm = _resolve_npm()
    env = _tauri_build_env()
    _run(
        [npm, "--prefix", str(TAURI_DIR), "exec", "--", "tauri", "build"],
        cwd=TAURI_SRC,
        env=env,
    )


def build_tauri_release(*, skip_npm: bool = False, stage_only: bool = False) -> Path:
    """Compile or reuse Tauri release binary when FPR/TER parity still holds."""
    dist_dir = _frontend_dist_dir()
    try:
        fpr = read_fpr(dist_dir=dist_dir)
    except ProvenanceError as exc:
        raise FileNotFoundError(
            "dist/artifacts/frontend/.orae-frontend-provenance.json missing — "
            "run scripts/build/build_static_frontend.py --runtime-mode release"
        ) from exc

    cargo_release = tauri_cargo_release_dir()
    exe = find_tauri_cargo_binary()
    ter: dict | None = None
    if exe is not None:
        ter_file = ter_path(cargo_release)
        if ter_file.is_file():
            try:
                ter = read_ter(ter_file)
            except ProvenanceError:
                ter = None

    rebuilt = False
    if exe is None or needs_tauri_rebuild(fpr, ter, exe):
        if stage_only:
            raise FileNotFoundError(
                "Tauri release binary missing or stale — remove --stage-only and run a full build"
            )
        print("  Tauri rebuild required (FPR/TER mismatch or missing binary)")
        _compile_tauri_release(skip_npm=skip_npm)
        exe = find_tauri_cargo_binary()
        rebuilt = True
    else:
        print(f"  Reusing Tauri binary (FPR/TER parity): {exe.relative_to(ROOT)}")

    if exe is None:
        raise FileNotFoundError(
            f"Tauri build completed but release binary not found under {cargo_release.relative_to(ROOT)}"
        )

    if rebuilt:
        ter_out = write_ter(exe, fpr, cargo_release_dir=cargo_release)
        print(f"  TER written -> {ter_out.relative_to(ROOT)}")

    assert_embed_parity(dist_dir=dist_dir, exe_path=exe, ter_file=ter_path(cargo_release))
    return exe


def _copy_file(src: Path, dest: Path) -> None:
    dest.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(src, dest)


def _copy_tree(src: Path, dest: Path) -> None:
    if dest.exists():
        shutil.rmtree(dest)
    shutil.copytree(src, dest)


def stage_desktop_tauri_tree(
    output_dir: Path | None = None,
    *,
    binary: Path | None = None,
    stage_only: bool = False,
) -> Path:
    """
    Stage minimal desktop-tauri tree: tauri binary + frontend/dist + WASM asset.
    """
    out = (output_dir or desktop_tauri_output_dir()).resolve()
    src_binary = binary or build_tauri_release(stage_only=stage_only)

    if out.exists():
        shutil.rmtree(out)
    out.mkdir(parents=True)

    tauri_dir = out / "tauri"
    tauri_dir.mkdir(parents=True)
    bin_name = "OraeAevara.exe" if sys.platform == "win32" else "OraeAevara"
    dest_bin = tauri_dir / bin_name
    _copy_file(src_binary, dest_bin)
    if sys.platform != "win32":
        dest_bin.chmod(dest_bin.stat().st_mode | 0o111)

    _copy_tree(_frontend_dist_dir(), out / "frontend" / "dist")

    from buildlib.uaec import mirror_unified_to_desktop

    mirror_unified_to_desktop(out)

    (out / "OFFLINE_ONLY.flag").write_text(
        "offline_only=1\nengine_contract=v1\nruntime=wasm\n",
        encoding="utf-8",
    )

    print(f"Desktop Tauri tree -> {out.relative_to(ROOT)}")
    return out


def bundled_tauri_binary(package_root: Path) -> Path | None:
    tauri_dir = package_root / "tauri"
    candidate = tauri_dir / ("OraeAevara.exe" if sys.platform == "win32" else "OraeAevara")
    return candidate if candidate.is_file() else None


def resolve_release_launch_binary(*, package_root: Path) -> Path | None:
    for root in (package_root, ROOT):
        found = bundled_tauri_binary(root)
        if found is not None:
            return found
    staged = desktop_tauri_output_dir() / "tauri" / (
        "OraeAevara.exe" if sys.platform == "win32" else "OraeAevara"
    )
    return staged if staged.is_file() else find_tauri_cargo_binary()
