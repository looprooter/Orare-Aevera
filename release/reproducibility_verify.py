"""Phase 26D.2 — release artifact reproducibility verification."""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from release.artifact_signer import canonical_manifest_bytes, sign_manifest
from release.constants import ROOT, release_tree_root
from release.manifest_builder import build_manifest
from release.reproducibility_lock import (
    TIMESTAMP_LEAK_KEYS,
    assert_manifest_json_ordered,
    assert_no_timestamp_leak_in_golden,
    assert_no_forbidden_engine_imports,
    assert_release_frozen,
)
from release.wasmtime_guard import require_wasmtime as ensure_wasmtime

ALLOWED_TIMESTAMP_KEYS = frozenset({"generated_at"})
METADATA_SUFFIXES = frozenset({".json", ".txt", ".flag"})


@dataclass
class ReproducibilityResult:
    ok: bool
    errors: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)

    def merge(self, other: ReproducibilityResult) -> None:
        self.errors.extend(other.errors)
        self.warnings.extend(other.warnings)
        if not other.ok:
            self.ok = False


def _scan_metadata_timestamps(path: Path) -> list[str]:
    if path.suffix not in METADATA_SUFFIXES:
        return []
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError, UnicodeDecodeError):
        return []

    leaks: list[str] = []
    for key in TIMESTAMP_LEAK_KEYS:
        if key in payload and key not in ALLOWED_TIMESTAMP_KEYS:
            leaks.append(f"{path.name}: unexpected timestamp key {key!r}")
    return leaks


def verify_manifest_rebuild_stable() -> ReproducibilityResult:
    """Identical manifest produced from unchanged source artifacts."""
    result = ReproducibilityResult(ok=True)
    first = build_manifest()
    second = build_manifest()
    if first != second:
        result.errors.append("build_manifest() is not stable across consecutive calls")
    try:
        assert_manifest_json_ordered(first)
    except Exception as exc:  # noqa: BLE001
        result.errors.append(str(exc))

    canonical = canonical_manifest_bytes(first)
    if json.loads(canonical.decode("utf-8")) != first:
        result.errors.append("manifest canonical JSON round-trip mismatch")

    result.ok = not result.errors
    return result


def verify_staged_manifest_matches_rebuild(release_root: Path) -> ReproducibilityResult:
    from release.manifest_verify import verify_staged_rebuild_match

    manifest = verify_staged_rebuild_match(release_root)
    result = ReproducibilityResult(ok=manifest.ok, errors=list(manifest.errors), warnings=list(manifest.warnings))
    return result


def verify_release_metadata_determinism(release_root: Path) -> ReproducibilityResult:
    """Ensure release metadata files avoid disallowed timestamp leaks."""
    result = ReproducibilityResult(ok=True)
    for path in sorted(release_root.rglob("*")):
        if not path.is_file() or path.suffix not in METADATA_SUFFIXES:
            continue
        for leak in _scan_metadata_timestamps(path):
            result.errors.append(f"{release_root.name}/{leak}")
    result.ok = not result.errors
    return result


def verify_engine_reproducibility_guards(
    *,
    include_wasm_parity: bool = False,
    require_wasmtime: bool = False,
) -> ReproducibilityResult:
    """Run engine-level reproducibility guards (optional wasm parity when wasmtime present)."""
    result = ReproducibilityResult(ok=True)
    if require_wasmtime or include_wasm_parity:
        try:
            ensure_wasmtime(context="reproducibility verification")
        except RuntimeError as exc:
            result.errors.append(str(exc))
            result.ok = False
            return result
    try:
        assert_release_frozen()
        assert_no_timestamp_leak_in_golden()
        assert_no_forbidden_engine_imports()
        if include_wasm_parity or require_wasmtime:
            from release.reproducibility_lock import assert_wasm_output_stable

            assert_wasm_output_stable()
    except Exception as exc:  # noqa: BLE001
        result.errors.append(str(exc))
    result.ok = not result.errors
    return result


def verify_release_reproducibility(
    release_root: Path | None = None,
    *,
    include_wasm_parity: bool = False,
    require_wasmtime: bool = False,
) -> ReproducibilityResult:
    """Full reproducibility verification for release certification."""
    root = release_root or release_tree_root()
    combined = ReproducibilityResult(ok=True)
    combined.merge(verify_manifest_rebuild_stable())
    if root.is_dir():
        combined.merge(verify_staged_manifest_matches_rebuild(root))
        combined.merge(verify_release_metadata_determinism(root))
    else:
        if require_wasmtime:
            combined.errors.append("release tree not staged — required for sealed reproducibility")
        else:
            combined.warnings.append("release tree not staged — skipped staged manifest compare")
    combined.merge(
        verify_engine_reproducibility_guards(
            include_wasm_parity=include_wasm_parity,
            require_wasmtime=require_wasmtime,
        )
    )
    combined.ok = not combined.errors
    return combined
