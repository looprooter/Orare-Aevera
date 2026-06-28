#!/usr/bin/env python3
"""
Build Orae Aevara WASM engine (Phase 25.C4).

Pipeline:
  1. Generate golden canonical outputs from Python reference engine
  2. cargo build --target wasm32-unknown-unknown --release
  3. Copy artifact to dist/wasm/engine.wasm
  4. Register SHA-256 hash in engine/engine_version.py
"""

from __future__ import annotations

import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
GOLDEN_DIR = ROOT / "wasm" / "golden"
GOLDEN_PATH = GOLDEN_DIR / "canonical_outputs.json"
VECTORS_PATH = ROOT / "tests" / "engine_contract" / "v1_vectors.json"
DIST_DIR = ROOT / "dist" / "wasm"
DIST_WASM = DIST_DIR / "engine.wasm"
CARGO_TOML = ROOT / "wasm" / "Cargo.toml"
ENGINE_VERSION = ROOT / "engine" / "engine_version.py"
WASM_ENGINE_VERSION = "1.0.0"


def _generate_golden_outputs() -> dict[str, str]:
    sys.path.insert(0, str(ROOT))
    os.environ.setdefault("ORACLE_CALENDAR_MODE", "artifact")
    os.environ["ORAE_PRODUCT_RUNTIME"] = "release"

    from engine.contract_v1 import parse_contract_input
    from engine.json_serializer import canonicalize_json
    from engine.runtime_interface import ReleaseEngineRuntime

    runtime = ReleaseEngineRuntime()
    golden: dict[str, str] = {}

    vectors = json.loads(VECTORS_PATH.read_text(encoding="utf-8"))["vectors"]
    for vector in vectors:
        raw = json.dumps(vector["input"])
        req = parse_contract_input(raw)
        key = canonicalize_json(req)
        if key in golden:
            continue
        resp = runtime.query(req)
        golden[key] = canonicalize_json(resp)
        print(f"  golden: {vector['id']} ({len(golden[key])} bytes)")

    return golden


def _write_golden(golden: dict[str, str]) -> None:
    GOLDEN_DIR.mkdir(parents=True, exist_ok=True)
    GOLDEN_PATH.write_text(
        json.dumps(golden, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    print(f"Wrote {GOLDEN_PATH} ({len(golden)} entries)")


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
    golden = _generate_golden_outputs()
    _write_golden(golden)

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
    return DIST_WASM


def main() -> int:
    import argparse

    parser = argparse.ArgumentParser(description="Build Orae Aevara WASM engine")
    parser.add_argument(
        "--skip-cargo",
        action="store_true",
        help="Only regenerate golden + hash from existing dist/wasm/engine.wasm",
    )
    args = parser.parse_args()
    try:
        build(skip_cargo=args.skip_cargo)
    except subprocess.CalledProcessError as exc:
        print(f"Build failed: {exc}", file=sys.stderr)
        return 1
    except FileNotFoundError as exc:
        print(str(exc), file=sys.stderr)
        return 1
    print("WASM_BUILD_OK")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
