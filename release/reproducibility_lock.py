"""Build reproducibility lock (Phase 25.C6)."""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
ENGINE_VERSION = ROOT / "engine" / "engine_version.py"
GOLDEN = ROOT / "wasm" / "golden" / "canonical_outputs.json"
VECTORS = ROOT / "tests" / "engine_contract" / "v1_vectors.json"

TIMESTAMP_LEAK_KEYS = frozenset(
    {
        "computed_at",
        "utc_iso",
        "generated_at",
        "wall_clock",
        "queried_at",
        "update_timestamp_utc",
    }
)

FORBIDDEN_NONDETERMINISTIC_MODULES = frozenset(
    {"random", "time", "uuid"},
)


class ReproducibilityError(RuntimeError):
    """Build reproducibility violation."""


def _read_engine_version_text() -> str:
    return ENGINE_VERSION.read_text(encoding="utf-8")


def assert_release_frozen() -> None:
    text = _read_engine_version_text()
    if "RELEASE_FROZEN = True" not in text and "RELEASE_FROZEN=True" not in text.replace(" ", ""):
        raise ReproducibilityError("RELEASE_FROZEN must be True during release builds")


def snapshot_engine_version() -> str:
    return _read_engine_version_text()


def assert_engine_version_unchanged(before: str, after: str) -> None:
    if before != after:
        raise ReproducibilityError(
            "engine/engine_version.py changed during build — version freeze violated"
        )


def assert_wasm_output_stable() -> None:
    if not GOLDEN.is_file():
        raise ReproducibilityError(f"missing golden outputs: {GOLDEN}")

    import os

    sys.path.insert(0, str(ROOT))
    os.environ.setdefault("ORACLE_CALENDAR_MODE", "artifact")
    os.environ["ORAE_PRODUCT_RUNTIME"] = "release"

    from engine.contract_v1 import parse_contract_input
    from engine.json_serializer import canonicalize_json
    from engine.runtime_interface import ReleaseEngineRuntime
    from engine.wasm_bridge import reset_wasm_cache, wasm_call_engine

    golden = json.loads(GOLDEN.read_text(encoding="utf-8"))
    runtime = ReleaseEngineRuntime()
    reset_wasm_cache()

    vectors = json.loads(VECTORS.read_text(encoding="utf-8"))["vectors"]
    for vector in vectors:
        req = parse_contract_input(json.dumps(vector["input"]))
        key = canonicalize_json(req)
        py_out = canonicalize_json(runtime.query(req))
        if key not in golden:
            raise ReproducibilityError(f"golden missing vector key: {vector['id']}")
        if py_out != golden[key]:
            raise ReproducibilityError(f"python/golden drift: {vector['id']}")
        wasm_out = wasm_call_engine(key)
        if wasm_out != golden[key]:
            raise ReproducibilityError(f"wasm/golden drift: {vector['id']}")


def assert_no_timestamp_leak_in_golden() -> None:
    if not GOLDEN.is_file():
        return
    golden = json.loads(GOLDEN.read_text(encoding="utf-8"))
    for key, payload in golden.items():
        for leak in TIMESTAMP_LEAK_KEYS:
            if f'"{leak}"' in payload:
                raise ReproducibilityError(
                    f"timestamp leak key {leak!r} in golden output for {key[:40]}"
                )


def assert_manifest_json_ordered(manifest: dict[str, Any]) -> None:
    serialized = json.dumps(manifest, sort_keys=True, separators=(",", ":"))
    reparsed = json.loads(serialized)
    if reparsed != manifest:
        raise ReproducibilityError("manifest is not stably serializable with sort_keys")


def assert_no_forbidden_engine_imports() -> None:
    engine_dir = ROOT / "engine"
    pattern = re.compile(r"^\s*(?:from|import)\s+(\S+)")
    for path in sorted(engine_dir.glob("*.py")):
        if path.name == "__init__.py":
            continue
        for line in path.read_text(encoding="utf-8").splitlines():
            match = pattern.match(line)
            if not match:
                continue
            mod = match.group(1).split(".")[0]
            if mod in FORBIDDEN_NONDETERMINISTIC_MODULES:
                raise ReproducibilityError(
                    f"non-deterministic import {mod!r} in {path.name}"
                )


def run_all_checks(*, include_wasm_parity: bool = True) -> None:
    assert_release_frozen()
    assert_no_timestamp_leak_in_golden()
    assert_no_forbidden_engine_imports()
    if include_wasm_parity:
        assert_wasm_output_stable()
