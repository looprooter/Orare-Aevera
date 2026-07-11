"""
Executable Runtime Bundle assembly and shell staging (OBS-3C).

Implements RUNTIME_ARTIFACT_SPECIFICATION.md — distribution layer only.
Substrates consume ResolvedRuntimeBundle in OBS-3D; this module does not inject bundles.
"""

from __future__ import annotations

import json
import shutil
from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum
from pathlib import Path
from typing import Any

from buildlib.constants import ROOT, read_engine_version_constants
from buildlib.contract_freeze import FREEZE_LOCK_PATH
from buildlib.dist_layout import (
    ARTIFACT_COSMOLOGY_BUNDLE,
    ARTIFACT_UNIFIED,
    DESKTOP_RUNTIME_BUNDLE,
    EXPO_RUNTIME_BUNDLE,
    FRONTEND_RUNTIME_BUNDLE,
    RUNTIME_BUNDLE,
)
from buildlib.hash_utils import sha256_bytes, sha256_file, sha256_tree
from buildlib.pyodide_bundle import (
    COSMOLOGY_BUNDLE_FILENAME,
    PROVENANCE_FILENAME as COSMOLOGY_PROVENANCE_FILENAME,
    assert_cosmology_bundle_provenance,
    read_cosmology_bundle_provenance,
)
from buildlib.pyodide_runtime import (
    PROVENANCE_FILENAME as PYODIDE_PROVENANCE_FILENAME,
    PYODIDE_VERSION,
    assert_pyodide_runtime_provenance,
    stage_pyodide_runtime,
)
from buildlib.uaec import (
    AEAVARA_STATE,
    ARTIFACT_PACK,
    COSMOLOGY_BUNDLE,
    ENGINE_WASM,
    UAEC_MANIFEST,
    WASM_MANIFEST,
    assemble_unified_bundle,
)

RUNTIME_BUNDLE_SCHEMA = "orae-runtime-bundle/v1"
RESOLVED_BUNDLE_SCHEMA = "orae-resolved-runtime-bundle/v1"
BUNDLE_VERSION = "1.0"
RUNTIME_VERSION = "1.0"
BUNDLE_MANIFEST_NAME = "manifest.json"
BUNDLE_WITNESS_NAME = "bundle_manifest.sha256"
BUNDLE_WITNESS_REL = f"witnesses/{BUNDLE_WITNESS_NAME}"

CALENDAR_ENGINE = "calendar"
COSMOLOGY_ENGINE = "cosmology"


def _rel(path: Path) -> str:
    try:
        return path.relative_to(ROOT).as_posix()
    except ValueError:
        return path.as_posix()


class RuntimeBundleError(RuntimeError):
    """Hard failure - runtime bundle assembly, witness, or staging invalid."""


class ShellTarget(str, Enum):
    CANONICAL = "canonical"
    EXPO = "expo"
    WEB = "web"
    DESKTOP = "desktop"


SHELL_DESTINATIONS: dict[ShellTarget, Path] = {
    ShellTarget.CANONICAL: RUNTIME_BUNDLE,
    ShellTarget.EXPO: EXPO_RUNTIME_BUNDLE,
    ShellTarget.WEB: FRONTEND_RUNTIME_BUNDLE,
    ShellTarget.DESKTOP: DESKTOP_RUNTIME_BUNDLE,
}


@dataclass
class RuntimeBundleBuilder:
    """Assemble witnessed Runtime Bundles from canonical build artifacts."""

    bundle_root: Path = field(default_factory=lambda: RUNTIME_BUNDLE)
    unified_root: Path = field(default_factory=lambda: ARTIFACT_UNIFIED)

    def _now(self) -> str:
        return datetime.now(timezone.utc).replace(microsecond=0).isoformat()

    def _ensure_unified(self) -> Path:
        if not (self.unified_root / ENGINE_WASM).is_file():
            assemble_unified_bundle()
        return self.unified_root

    def _calendar_dir(self) -> Path:
        return self.bundle_root / "engines" / CALENDAR_ENGINE

    def _cosmology_dir(self) -> Path:
        return self.bundle_root / "engines" / COSMOLOGY_ENGINE

    def _pyodide_dir(self) -> Path:
        return self._cosmology_dir() / "pyodide"

    def _witnesses_dir(self) -> Path:
        return self.bundle_root / "witnesses"

    def assemble_bundle(self, *, rebuild: bool = True) -> dict[str, Any]:
        """Copy UAEC + cosmology members and stage Pyodide into canonical bundle tree."""
        unified = self._ensure_unified()
        if rebuild and self.bundle_root.exists():
            shutil.rmtree(self.bundle_root)

        calendar = self._calendar_dir()
        calendar.mkdir(parents=True, exist_ok=True)
        (calendar / "witnesses").mkdir(parents=True, exist_ok=True)

        cosmology = self._cosmology_dir()
        cosmology.mkdir(parents=True, exist_ok=True)

        witnesses = self._witnesses_dir()
        witnesses.mkdir(parents=True, exist_ok=True)

        # UAEC Calendar Package members
        for name in (ENGINE_WASM, WASM_MANIFEST, AEAVARA_STATE, ARTIFACT_PACK):
            shutil.copy2(unified / name, calendar / name)

        shutil.copy2(unified / COSMOLOGY_BUNDLE, cosmology / COSMOLOGY_BUNDLE_FILENAME)

        # Calendar witness copies
        if FREEZE_LOCK_PATH.is_file():
            shutil.copy2(FREEZE_LOCK_PATH, calendar / "witnesses" / FREEZE_LOCK_PATH.name)
        cosmology_prov_src = ARTIFACT_COSMOLOGY_BUNDLE.parent / COSMOLOGY_PROVENANCE_FILENAME
        if cosmology_prov_src.is_file():
            shutil.copy2(cosmology_prov_src, witnesses / COSMOLOGY_PROVENANCE_FILENAME)

        shutil.copy2(unified / UAEC_MANIFEST, witnesses / UAEC_MANIFEST)

        # Pyodide Engine Package (build-time staging)
        stage_pyodide_runtime(self._pyodide_dir())

        manifest = self.generate_manifest()
        self.bind_witnesses()
        self.verify_completeness()
        print(f"Runtime bundle -> {_rel(self.bundle_root)}")
        return manifest

    def generate_manifest(self) -> dict[str, Any]:
        """Write manifest.json describing the complete computational universe."""
        if not self.bundle_root.is_dir():
            raise RuntimeBundleError("bundle not assembled — call assemble_bundle() first")

        engine_constants = read_engine_version_constants()
        uaec_path = self._witnesses_dir() / UAEC_MANIFEST
        uaec = (
            json.loads(uaec_path.read_text(encoding="utf-8")) if uaec_path.is_file() else {}
        )
        cosmology_prov = read_cosmology_bundle_provenance()
        pyodide_prov_path = self._pyodide_dir() / PYODIDE_PROVENANCE_FILENAME
        pyodide_prov = (
            json.loads(pyodide_prov_path.read_text(encoding="utf-8"))
            if pyodide_prov_path.is_file()
            else {}
        )

        calendar_members = {
            ENGINE_WASM: sha256_file(self._calendar_dir() / ENGINE_WASM),
            WASM_MANIFEST: sha256_file(self._calendar_dir() / WASM_MANIFEST),
            AEAVARA_STATE: sha256_file(self._calendar_dir() / AEAVARA_STATE),
            ARTIFACT_PACK: sha256_file(self._calendar_dir() / ARTIFACT_PACK),
        }

        manifest: dict[str, Any] = {
            "schema": RUNTIME_BUNDLE_SCHEMA,
            "bundle_version": BUNDLE_VERSION,
            "runtime_version": RUNTIME_VERSION,
            "bundle_id": sha256_tree(self.bundle_root),
            "timestamp": self._now(),
            "engines": {
                CALENDAR_ENGINE: {
                    "engine_type": "wasm",
                    "members": list(calendar_members.keys()),
                    "file_shas": calendar_members,
                    "scientific_embedded": [ARTIFACT_PACK],
                    "witness_refs": {
                        "freeze_lock": f"engines/{CALENDAR_ENGINE}/witnesses/{FREEZE_LOCK_PATH.name}",
                        "uaec_manifest": f"witnesses/{UAEC_MANIFEST}",
                    },
                    "versions": {
                        "wasm_engine_version": engine_constants.get("wasm_engine_version"),
                        "engine_contract_version": engine_constants.get("engine_contract_version"),
                    },
                },
                COSMOLOGY_ENGINE: {
                    "engine_type": "pyodide",
                    "interpreter": {
                        "pyodide_version": PYODIDE_VERSION,
                        "root": f"engines/{COSMOLOGY_ENGINE}/pyodide",
                        "witness_ref": (
                            f"engines/{COSMOLOGY_ENGINE}/pyodide/{PYODIDE_PROVENANCE_FILENAME}"
                        ),
                        "core_files": [
                            "pyodide.js",
                            "pyodide.asm.js",
                            "pyodide.asm.wasm",
                            "python_stdlib.zip",
                            "pyodide-lock.json",
                            "pyodide.wasm",
                        ],
                    },
                    "scientific_package": {
                        "name": COSMOLOGY_BUNDLE_FILENAME,
                        "sha256": sha256_file(self._cosmology_dir() / COSMOLOGY_BUNDLE_FILENAME),
                        "witness_ref": f"witnesses/{COSMOLOGY_PROVENANCE_FILENAME}",
                    },
                },
            },
            "scientific_packages": {
                "calendar": {
                    "version": engine_constants.get("calendar_artifact_id"),
                    "embedded_in": ENGINE_WASM,
                },
                "cosmology": {
                    "version": engine_constants.get("engine_implementation_version"),
                    "package": COSMOLOGY_BUNDLE_FILENAME,
                    "bundle_sha256": cosmology_prov.get("bundle_sha256"),
                },
            },
            "substrates": {
                "wasm": {"engine": CALENDAR_ENGINE},
                "pyodide": {"engine": COSMOLOGY_ENGINE},
            },
            "witnesses": {
                "uaec_schema": uaec.get("schema"),
                "uaec_version": uaec.get("version"),
                "cosmology_provenance_schema": cosmology_prov.get("schema"),
                "pyodide_runtime_schema": pyodide_prov.get("schema"),
            },
            "capabilities": {
                CALENDAR_ENGINE: ["calendar.*"],
                COSMOLOGY_ENGINE: ["cosmology.*", "state.query"],
            },
            "integrity": {
                "sha_policy": "enforce",
                "uaec_member": True,
            },
        }

        path = self.bundle_root / BUNDLE_MANIFEST_NAME
        path.write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n", encoding="utf-8")
        return manifest

    def bind_witnesses(self) -> Path:
        """Emit bundle_manifest.sha256 covering manifest + executable members.

        Exclusion matches RuntimeBundleVerifier: skip the witness digest file itself
        at witnesses/bundle_manifest.sha256 (and bare name for safety).

        OBS-3G2-B: release.lock.json is product-layer identity (desktop/frontend assets).
        It is intentionally NOT copied into the Runtime Bundle after bind — post-bind
        tree mutation broke bundle identity (OBS-3G2-A.5/A.6).
        """
        manifest_path = self.bundle_root / BUNDLE_MANIFEST_NAME
        if not manifest_path.is_file():
            raise RuntimeBundleError("manifest missing — call generate_manifest() first")

        digest_input: list[tuple[str, bytes]] = []
        digest_input.append((BUNDLE_MANIFEST_NAME, manifest_path.read_bytes()))

        exclude = frozenset({BUNDLE_WITNESS_NAME, BUNDLE_WITNESS_REL})
        # Sort by casefolded relative POSIX path so Windows pathlib order and
        # Linux case-sensitive Path order produce identical witness digests.
        # Must match AstroApp compareBundleRelativePaths().
        for path in sorted(
            self._iter_bundle_files(),
            key=lambda p: p.relative_to(self.bundle_root).as_posix().casefold(),
        ):
            rel = path.relative_to(self.bundle_root).as_posix()
            if rel in exclude:
                continue
            digest_input.append((rel, path.read_bytes()))

        digest = sha256_bytes(
            b"".join(
                rel.encode("utf-8") + b"\0" + content + b"\0"
                for rel, content in digest_input
            )
        )
        witness_path = self._witnesses_dir() / BUNDLE_WITNESS_NAME
        witness_path.write_text(digest + "\n", encoding="utf-8")
        return witness_path

    def _iter_bundle_files(self) -> list[Path]:
        files: list[Path] = []
        for path in self.bundle_root.rglob("*"):
            if path.is_file():
                files.append(path)
        return files

    def verify_completeness(self) -> None:
        """Enforce S17, S19 - every executable member present with witness."""
        required = [
            self.bundle_root / BUNDLE_MANIFEST_NAME,
            self._calendar_dir() / ENGINE_WASM,
            self._calendar_dir() / WASM_MANIFEST,
            self._calendar_dir() / AEAVARA_STATE,
            self._calendar_dir() / ARTIFACT_PACK,
            self._cosmology_dir() / COSMOLOGY_BUNDLE_FILENAME,
            self._pyodide_dir() / "pyodide.js",
            self._pyodide_dir() / "pyodide.asm.js",
            self._pyodide_dir() / "pyodide.asm.wasm",
            self._pyodide_dir() / "python_stdlib.zip",
            self._pyodide_dir() / "pyodide-lock.json",
            self._pyodide_dir() / "pyodide.wasm",
            self._pyodide_dir() / PYODIDE_PROVENANCE_FILENAME,
            self._witnesses_dir() / UAEC_MANIFEST,
            self._witnesses_dir() / BUNDLE_WITNESS_NAME,
        ]
        missing = [p for p in required if not p.is_file()]
        if missing:
            rel = [_rel(p) for p in missing]
            raise RuntimeBundleError(f"incomplete runtime bundle — missing: {rel}")

        stdlib_dir = self._pyodide_dir() / "stdlib"
        if not stdlib_dir.is_dir() or not any(stdlib_dir.iterdir()):
            raise RuntimeBundleError("incomplete runtime bundle — pyodide stdlib missing")

        assert_cosmology_bundle_provenance()
        assert_pyodide_runtime_provenance(self._pyodide_dir())

        manifest = json.loads((self.bundle_root / BUNDLE_MANIFEST_NAME).read_text(encoding="utf-8"))
        for name, expected in manifest["engines"][CALENDAR_ENGINE]["file_shas"].items():
            live = sha256_file(self._calendar_dir() / name)
            if live != expected:
                raise RuntimeBundleError(f"calendar SHA drift for {name}")

        cos_sha = manifest["engines"][COSMOLOGY_ENGINE]["scientific_package"]["sha256"]
        live_cos = sha256_file(self._cosmology_dir() / COSMOLOGY_BUNDLE_FILENAME)
        if live_cos != cos_sha:
            raise RuntimeBundleError("cosmology bundle SHA drift vs manifest")

    def stage_shell_bundle(self, shell: ShellTarget) -> Path:
        """Copy canonical bundle to a shell-specific staging root (S18).

        OBS-3G2-B: staging never assembles. Canonical must already exist.
        """
        if not (self.bundle_root / BUNDLE_MANIFEST_NAME).is_file():
            raise RuntimeBundleError(
                f"canonical runtime bundle missing at {self.bundle_root} — "
                "assemble_bundle() before staging"
            )

        dest = SHELL_DESTINATIONS[shell]
        dest.parent.mkdir(parents=True, exist_ok=True)
        if dest.exists():
            shutil.rmtree(dest)
        shutil.copytree(self.bundle_root, dest)
        print(f"Runtime bundle staged -> {_rel(dest)} ({shell.value})")
        return dest

    def resolve_bundle(self, shell: ShellTarget) -> dict[str, Any]:
        """
        Return ResolvedRuntimeBundle descriptor for OBS-3D substrate injection.

        Distribution resolves paths; substrates must not infer topology.
        """
        root = SHELL_DESTINATIONS[shell]
        if not (root / BUNDLE_MANIFEST_NAME).is_file():
            if shell == ShellTarget.CANONICAL:
                raise RuntimeBundleError(
                    f"canonical runtime bundle missing at {root} — assemble_bundle() first"
                )
            raise RuntimeBundleError(
                f"shell bundle not staged: {root} — stage_shell_bundle({shell.value}) first"
            )

        manifest = json.loads((root / BUNDLE_MANIFEST_NAME).read_text(encoding="utf-8"))
        calendar = root / "engines" / CALENDAR_ENGINE
        cosmology = root / "engines" / COSMOLOGY_ENGINE
        pyodide = cosmology / "pyodide"

        return {
            "schema": RESOLVED_BUNDLE_SCHEMA,
            "shell": shell.value,
            "bundle_root": str(root.resolve()),
            "manifest_path": str((root / BUNDLE_MANIFEST_NAME).resolve()),
            "bundle_witness": str((root / "witnesses" / BUNDLE_WITNESS_NAME).resolve()),
            "engines": {
                CALENDAR_ENGINE: {
                    "wasm": str((calendar / ENGINE_WASM).resolve()),
                    "wasm_manifest": str((calendar / WASM_MANIFEST).resolve()),
                    "aevara_state": str((calendar / AEAVARA_STATE).resolve()),
                    "artifact_pack": str((calendar / ARTIFACT_PACK).resolve()),
                },
                COSMOLOGY_ENGINE: {
                    "pyodide_index_dir": str(pyodide.resolve()),
                    "pyodide_js": str((pyodide / "pyodide.js").resolve()),
                    "pyodide_wasm": str((pyodide / "pyodide.wasm").resolve()),
                    "stdlib_dir": str((pyodide / "stdlib").resolve()),
                    "wheels_dir": str((pyodide / "wheels").resolve()),
                    "cosmology_bundle": str((cosmology / COSMOLOGY_BUNDLE_FILENAME).resolve()),
                },
            },
            "manifest": manifest,
        }


def assemble_runtime_bundle(*, rebuild: bool = True) -> Path:
    """Convenience entry — assemble canonical bundle at dist/runtime_bundle/."""
    RuntimeBundleBuilder().assemble_bundle(rebuild=rebuild)
    return RUNTIME_BUNDLE


def stage_all_shell_bundles() -> dict[str, Path]:
    """Stage Expo, web, and desktop from an existing canonical Runtime Bundle.

    OBS-3G2-B: stage-only — never assembles, rebinds, or mutates canonical.
    """
    builder = RuntimeBundleBuilder()
    if not (builder.bundle_root / BUNDLE_MANIFEST_NAME).is_file():
        raise RuntimeBundleError(
            f"canonical runtime bundle missing at {builder.bundle_root} — "
            "call assemble_runtime_bundle() before staging"
        )
    staged = {
        "canonical": builder.bundle_root,
        ShellTarget.EXPO.value: builder.stage_shell_bundle(ShellTarget.EXPO),
        ShellTarget.WEB.value: builder.stage_shell_bundle(ShellTarget.WEB),
        ShellTarget.DESKTOP.value: builder.stage_shell_bundle(ShellTarget.DESKTOP),
    }
    return staged


def stage_shell_runtime_bundle(shell: ShellTarget | str) -> Path:
    """Stage one shell from the immutable canonical Runtime Bundle."""
    target = ShellTarget(shell) if isinstance(shell, str) else shell
    return RuntimeBundleBuilder().stage_shell_bundle(target)


def bundle_content_tree_hash(bundle_root: Path | None = None) -> str:
    """Deterministic content hash for parity tests (S20)."""
    root = bundle_root or RUNTIME_BUNDLE
    if not root.is_dir():
        raise RuntimeBundleError(f"bundle not found: {root}")
    return sha256_tree(root)


def assert_shell_bundle_parity() -> None:
    """Verify Expo, web, and desktop staged bundles match canonical semantics (S20)."""
    canonical = bundle_content_tree_hash(RUNTIME_BUNDLE)
    for shell in (ShellTarget.EXPO, ShellTarget.WEB, ShellTarget.DESKTOP):
        dest = SHELL_DESTINATIONS[shell]
        if not dest.is_dir():
            raise RuntimeBundleError(f"shell bundle not staged: {dest}")
        if bundle_content_tree_hash(dest) != canonical:
            raise RuntimeBundleError(f"shell bundle parity failure: {shell.value}")
