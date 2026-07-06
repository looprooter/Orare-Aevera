"""Synchronize COSMOLOGY scientific constants into WASM transport artifacts (Phase 5J).

COSMOLOGY remains the sole authority; this module exports consumer representations
for the Rust transport layer. Extend TRANSPORT_CONSTANT_SPECS to add future constants.
"""

from __future__ import annotations

import hashlib
import json
import re
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Any

from buildlib.constants import ROOT

SCHEMA = "orae-transport-constants/v1"
GENERATED_DIR = ROOT / "wasm" / "generated"
RUST_PATH = GENERATED_DIR / "transport_constants.rs"
MANIFEST_PATH = GENERATED_DIR / "transport_constants.manifest.json"
COSMOLOGY_CONSTANTS_PATH = ROOT / "COSMOLOGY" / "utils" / "constants.py"


@dataclass(frozen=True)
class TransportConstantSpec:
    """One scientific constant exported from COSMOLOGY to WASM transport."""

    cosmology_key: str
    rust_name: str
    rust_type: str
    description: str


# Registry — add future constants here; exporter handles all entries uniformly.
TRANSPORT_CONSTANT_SPECS: tuple[TransportConstantSpec, ...] = (
    TransportConstantSpec(
        cosmology_key="MAYAN_EPOCH",
        rust_name="MAYAN_EPOCH_UNIX_MS",
        rust_type="f64",
        description="Unix milliseconds for MAYAN_EPOCH (t = 0 anchor)",
    ),
)


def _sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _sha256_file(path: Path) -> str:
    return _sha256_bytes(path.read_bytes())


def _load_cosmology_values() -> dict[str, Any]:
    from COSMOLOGY.utils.constants import MAYAN_EPOCH

    return {
        "MAYAN_EPOCH": MAYAN_EPOCH,
    }


def _format_rust_value(spec: TransportConstantSpec, value: Any) -> str:
    if spec.cosmology_key == "MAYAN_EPOCH":
        assert isinstance(value, datetime)
        unix_ms = value.timestamp() * 1000.0
        if abs(unix_ms - round(unix_ms)) > 1e-6:
            raise ValueError(f"{spec.cosmology_key} must land on whole Unix milliseconds")
        ms = int(round(unix_ms))
        grouped = f"{ms:_d}"
        return f"{grouped}.0"
    raise ValueError(f"no Rust formatter for {spec.cosmology_key}")


def _manifest_value(spec: TransportConstantSpec, value: Any) -> Any:
    if spec.cosmology_key == "MAYAN_EPOCH":
        assert isinstance(value, datetime)
        return int(round(value.timestamp() * 1000.0))
    raise ValueError(f"no manifest serializer for {spec.cosmology_key}")


def _render_rust_source(
    *,
    values: dict[str, Any],
    bundle_sha256: str,
    source_sha256: str,
) -> str:
    lines = [
        "// @generated — DO NOT EDIT",
        "// Source of truth: COSMOLOGY/utils/constants.py",
        f"// Regenerate: python scripts/build/export_transport_constants.py",
        f"// COSMOLOGY constants SHA-256: {source_sha256}",
        f"// Bundle SHA-256: {bundle_sha256}",
        "",
    ]
    for spec in TRANSPORT_CONSTANT_SPECS:
        rust_val = _format_rust_value(spec, values[spec.cosmology_key])
        lines.append(f"/// {spec.description}")
        lines.append(f"pub const {spec.rust_name}: {spec.rust_type} = {rust_val};")
        lines.append("")
    lines.append(f'pub const TRANSPORT_CONSTANTS_BUNDLE_SHA256: &str = "{bundle_sha256}";')
    lines.append("")
    return "\n".join(lines)


def _build_manifest(*, source_sha256: str, rust_sha256: str, values: dict[str, Any]) -> dict[str, Any]:
    constants: dict[str, Any] = {}
    for spec in TRANSPORT_CONSTANT_SPECS:
        constants[spec.rust_name] = {
            "cosmology_key": spec.cosmology_key,
            "value": _manifest_value(spec, values[spec.cosmology_key]),
            "rust_type": spec.rust_type,
        }
    return {
        "schema": SCHEMA,
        "source": "COSMOLOGY/utils/constants.py",
        "source_sha256": source_sha256,
        "generated_rust": "wasm/generated/transport_constants.rs",
        "generated_rust_sha256": rust_sha256,
        "constants": constants,
    }


def export_transport_constants(*, verify_only: bool = False) -> dict[str, Any]:
    """Export or verify WASM transport constants from COSMOLOGY."""
    if not COSMOLOGY_CONSTANTS_PATH.is_file():
        raise FileNotFoundError(f"missing COSMOLOGY constants: {COSMOLOGY_CONSTANTS_PATH}")

    source_sha256 = _sha256_file(COSMOLOGY_CONSTANTS_PATH)
    cosmology_values = _load_cosmology_values()

    for spec in TRANSPORT_CONSTANT_SPECS:
        if spec.cosmology_key not in cosmology_values:
            raise KeyError(f"COSMOLOGY missing {spec.cosmology_key} for transport export")

    # Render with placeholder bundle hash, then finalize.
    placeholder = _render_rust_source(
        values=cosmology_values,
        bundle_sha256="0" * 64,
        source_sha256=source_sha256,
    )
    bundle_sha256 = _sha256_bytes(placeholder.encode("utf-8"))
    rust_source = _render_rust_source(
        values=cosmology_values,
        bundle_sha256=bundle_sha256,
        source_sha256=source_sha256,
    )
    rust_sha256 = _sha256_bytes(rust_source.encode("utf-8"))
    manifest = _build_manifest(
        source_sha256=source_sha256,
        rust_sha256=rust_sha256,
        values=cosmology_values,
    )

    if verify_only:
        if not RUST_PATH.is_file() or not MANIFEST_PATH.is_file():
            raise RuntimeError(
                "transport constants not generated — run: "
                "python scripts/build/export_transport_constants.py"
            )
        on_disk_rust = RUST_PATH.read_bytes().decode("utf-8")
        on_disk_manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
        if on_disk_rust != rust_source:
            raise RuntimeError(
                "wasm/generated/transport_constants.rs is stale — "
                "re-run export_transport_constants.py"
            )
        if on_disk_manifest != manifest:
            raise RuntimeError(
                "wasm/generated/transport_constants.manifest.json is stale — "
                "re-run export_transport_constants.py"
            )
        return manifest

    GENERATED_DIR.mkdir(parents=True, exist_ok=True)
    rust_bytes = rust_source.encode("utf-8")
    if b"\r" in rust_bytes:
        raise RuntimeError("generated Rust source must use LF line endings only")
    tmp_rust = RUST_PATH.with_suffix(".rs.tmp")
    tmp_rust.write_bytes(rust_bytes)
    tmp_rust.replace(RUST_PATH)

    manifest_payload = json.dumps(manifest, indent=2, sort_keys=True) + "\n"
    tmp_manifest = MANIFEST_PATH.with_suffix(".json.tmp")
    tmp_manifest.write_bytes(manifest_payload.encode("utf-8"))
    tmp_manifest.replace(MANIFEST_PATH)

    return manifest


def assert_engine_time_consumes_generated() -> None:
    """Rust transport must not define scientific epoch constants by hand."""
    engine_time = (ROOT / "wasm" / "src" / "engine_time.rs").read_text(encoding="utf-8")
    if re.search(r"const\s+MAYAN_EPOCH_UNIX_MS\b", engine_time):
        raise RuntimeError(
            "wasm/src/engine_time.rs must not define MAYAN_EPOCH_UNIX_MS — "
            "consume wasm/generated/transport_constants.rs instead"
        )
    if "generated/transport_constants.rs" not in engine_time:
        raise RuntimeError(
            "wasm/src/engine_time.rs must include generated/transport_constants.rs"
        )
