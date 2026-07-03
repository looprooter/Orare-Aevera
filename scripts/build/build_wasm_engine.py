#!/usr/bin/env python3
"""Expand build_wasm_engine golden generation via scripts/golden_coverage.py."""

from __future__ import annotations

import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
GOLDEN_DIR = ROOT / "wasm" / "golden"
GOLDEN_PATH = GOLDEN_DIR / "canonical_outputs.json"
sys.path.insert(0, str(ROOT))
from buildlib.dist_layout import ARTIFACT_WASM, ARTIFACT_WASM_ENGINE

DIST_DIR = ARTIFACT_WASM
DIST_WASM = ARTIFACT_WASM_ENGINE
ENGINE_VERSION = ROOT / "engine" / "engine_version.py"
WASM_ENGINE_VERSION = "1.0.0"


def _generate_golden_outputs() -> dict[str, str]:
    sys.path.insert(0, str(ROOT / "scripts" / "dev"))
    from golden_coverage import generate_golden_outputs

    golden, report = generate_golden_outputs()
    if not report["complete"]:
        missing = ", ".join(op for op in report["missing_ui_ops"])
        raise RuntimeError(f"UI golden coverage incomplete — missing ops: {missing}")
    return golden


def _write_golden(golden: dict[str, str]) -> None:
    GOLDEN_DIR.mkdir(parents=True, exist_ok=True)
    payload = json.dumps(golden, indent=2, sort_keys=True) + "\n"
    tmp = GOLDEN_PATH.with_suffix(".json.tmp")
    tmp.write_text(payload, encoding="utf-8")
    tmp.replace(GOLDEN_PATH)
    print(f"Wrote {GOLDEN_PATH} ({len(golden)} entries)")


def _write_golden_lookup_manifest(golden: dict[str, str]) -> None:
    manifest_path = ROOT / "AstroApp" / "assets" / "wasmManifest.json"
    payload: dict[str, object] = {}
    if manifest_path.is_file():
        payload = json.loads(manifest_path.read_text(encoding="utf-8"))
    payload["golden_lookup_keys"] = sorted(golden.keys())
    manifest_path.parent.mkdir(parents=True, exist_ok=True)
    manifest_path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    print(f"Updated golden_lookup_keys in {manifest_path.relative_to(ROOT)}")


def _cargo_build() -> Path:
    target = "wasm32-unknown-unknown"
    check = subprocess.run(
        ["rustup", "target", "list", "--installed"],
        capture_output=True,
        text=True,
        check=False,
    )
    if target not in check.stdout:
        subprocess.run(["rustup", "target", "add", target], check=True)

    env = os.environ.copy()
    env.setdefault("CARGO_TARGET_DIR", str(ROOT / "wasm" / "target"))

    print("Building WASM via cargo...")
    subprocess.run(
        ["cargo", "build", "--release", "--target", target],
        cwd=ROOT / "wasm",
        env=env,
        check=True,
    )
    candidates = [
        ROOT / "wasm" / "target" / target / "release" / "orae_engine_wasm.wasm",
        ROOT
        / "wasm"
        / "target"
        / target
        / "release"
        / "deps"
        / "orae_engine_wasm.wasm",
    ]
    for artifact in candidates:
        if artifact.is_file():
            return artifact
    raise FileNotFoundError(
        "missing cargo wasm artifact — expected one of: "
        + ", ".join(str(p) for p in candidates)
    )


def _optimize_wasm(src: Path, dst: Path) -> None:
    DIST_DIR.mkdir(parents=True, exist_ok=True)
    if shutil.which("wasm-opt"):
        print("Running wasm-opt...")
        subprocess.run(
            ["wasm-opt", "-Oz", str(src), "-o", str(dst)],
            check=True,
        )
    else:
        shutil.copy2(src, dst)
        print("wasm-opt not found — copied release artifact unchanged")


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    digest.update(path.read_bytes())
    return digest.hexdigest()


def _update_engine_version_hash(digest: str) -> None:
    text = ENGINE_VERSION.read_text(encoding="utf-8")
    if "WASM_ENGINE_VERSION" not in text:
        insert = (
            f'\nWASM_ENGINE_VERSION = "{WASM_ENGINE_VERSION}"\n'
            f'WASM_ENGINE_SHA256: str | None = "{digest}"\n'
        )
        text = text.rstrip() + insert
    else:
        text = re.sub(
            r'WASM_ENGINE_SHA256: str \| None = "[^"]*"',
            f'WASM_ENGINE_SHA256: str | None = "{digest}"',
            text,
        )
        text = re.sub(
            r'WASM_ENGINE_SHA256 = "[^"]*"',
            f'WASM_ENGINE_SHA256: str | None = "{digest}"',
            text,
        )
        if f'WASM_ENGINE_SHA256: str | None = "{digest}"' not in text:
            text = re.sub(
                r"WASM_ENGINE_SHA256: str \| None = None",
                f'WASM_ENGINE_SHA256: str | None = "{digest}"',
                text,
            )
    ENGINE_VERSION.write_text(text, encoding="utf-8")
    print(f"Registered WASM hash in {ENGINE_VERSION}")


def build(*, skip_cargo: bool = False) -> Path:
    print("=== Orae Aevara WASM build (C4) ===")
    sys.path.insert(0, str(ROOT))
    from scripts.pack_wasm_calendar_artifact import pack as pack_calendar_artifact

    pack_calendar_artifact()
    golden = _generate_golden_outputs()
    _write_golden(golden)
    _write_golden_lookup_manifest(golden)

    if skip_cargo:
        if not DIST_WASM.is_file():
            raise FileNotFoundError(
                f"--skip-cargo set but {DIST_WASM} missing; run full build first"
            )
        print(f"Skipping cargo — using existing {DIST_WASM}")
    else:
        artifact = _cargo_build()
        _optimize_wasm(artifact, DIST_WASM)

    digest = _sha256(DIST_WASM)
    _update_engine_version_hash(digest)
    print(f"WASM artifact: {DIST_WASM} ({DIST_WASM.stat().st_size} bytes)")
    print(f"SHA-256: {digest}")

    sys.path.insert(0, str(ROOT / "scripts" / "build"))
    from stage_mobile_wasm import stage as stage_mobile_wasm

    stage_mobile_wasm()

    import importlib

    import engine.engine_version as engine_version_mod

    importlib.reload(engine_version_mod)
    sys.path.insert(0, str(ROOT / "scripts" / "dev"))
    from update_contract_freeze import main as update_freeze

    if update_freeze() != 0:
        raise RuntimeError("contract freeze lock update failed")

    from generate_aevara_state import main as generate_aevara_state

    if generate_aevara_state() != 0:
        raise RuntimeError("aevara temporal state lock generation failed")

    return DIST_WASM


def main() -> int:
    import argparse

    parser = argparse.ArgumentParser(description="Build Orae Aevara WASM engine")
    parser.add_argument(
        "--skip-cargo",
        action="store_true",
        help="Only regenerate golden + hash from existing dist/artifacts/wasm/engine.wasm",
    )
    args = parser.parse_args()
    try:
        build(skip_cargo=args.skip_cargo)
    except subprocess.CalledProcessError as exc:
        print(f"Build failed: {exc}", file=sys.stderr)
        return 1
    except (FileNotFoundError, RuntimeError) as exc:
        print(str(exc), file=sys.stderr)
        return 1
    print("WASM_BUILD_OK")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
