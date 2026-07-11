/**
 * Mirrors buildlib/runtime_bundle_contract.py for TypeScript invariants.
 * OBS-3G2 Phase 5 — canonical layout only (no compatibility aliases).
 */

export const PYODIDE_INDEX_REQUIRED = [
  "pyodide.js",
  "pyodide.asm.js",
  "pyodide.asm.wasm",
  "python_stdlib.zip",
  "pyodide-lock.json",
] as const;

/** Retired Phase 2–4 compatibility artifacts — must be absent. */
export const PYODIDE_FORBIDDEN_FILES = ["pyodide.wasm", "wheels/pyodide-lock.json"] as const;
export const PYODIDE_FORBIDDEN_DIRS = ["stdlib", "wheels"] as const;

export const REQUIRED_BUNDLE_FILES = [
  "manifest.json",
  "engines/calendar/engine.wasm",
  "engines/calendar/wasmManifest.json",
  "engines/calendar/aevara_state.json",
  "engines/calendar/artifact_pack.json",
  "engines/cosmology/cosmology_bundle.zip",
  ...PYODIDE_INDEX_REQUIRED.map((n) => `engines/cosmology/pyodide/${n}`),
  "engines/cosmology/pyodide/pyodide_runtime_provenance.json",
  "witnesses/uaec_manifest.json",
  "witnesses/bundle_manifest.sha256",
] as const;

export const REQUIRED_BUNDLE_DIRS = [
  "engines/calendar",
  "engines/cosmology",
  "engines/cosmology/pyodide",
  "witnesses",
] as const;

export const EXPECTED_CORE_FILES = [...PYODIDE_INDEX_REQUIRED] as const;
