/**
 * R-1 — Metro `require` map for Certified Runtime Bundle members.
 *
 * All members resolve as Metro assets (see metro.config.js) so witness digests
 * hash the original bytes — never re-stringified JSON objects.
 */

/* eslint-disable @typescript-eslint/no-require-imports */

export const EXPO_RUNTIME_BUNDLE_ROOT = "@/assets/runtime_bundle";

/** Relative POSIX path → Metro asset module id. */
export const EXPO_RUNTIME_BUNDLE_ASSETS: Record<string, number> = {
  "manifest.json": require("@/assets/runtime_bundle/manifest.json"),
  "engines/calendar/engine.wasm": require("@/assets/runtime_bundle/engines/calendar/engine.wasm"),
  "engines/calendar/wasmManifest.json": require("@/assets/runtime_bundle/engines/calendar/wasmManifest.json"),
  "engines/calendar/aevara_state.json": require("@/assets/runtime_bundle/engines/calendar/aevara_state.json"),
  "engines/calendar/artifact_pack.json": require("@/assets/runtime_bundle/engines/calendar/artifact_pack.json"),
  "engines/calendar/witnesses/contract.freeze.lock.json": require("@/assets/runtime_bundle/engines/calendar/witnesses/contract.freeze.lock.json"),
  "engines/cosmology/cosmology_bundle.zip": require("@/assets/runtime_bundle/engines/cosmology/cosmology_bundle.zip"),
  "engines/cosmology/pyodide/pyodide.js": require("@/assets/runtime_bundle/engines/cosmology/pyodide/pyodide.js.asset"),
  "engines/cosmology/pyodide/pyodide.asm.js": require("@/assets/runtime_bundle/engines/cosmology/pyodide/pyodide.asm.js.asset"),
  "engines/cosmology/pyodide/pyodide.asm.wasm": require("@/assets/runtime_bundle/engines/cosmology/pyodide/pyodide.asm.wasm"),
  "engines/cosmology/pyodide/python_stdlib.zip": require("@/assets/runtime_bundle/engines/cosmology/pyodide/python_stdlib.zip"),
  "engines/cosmology/pyodide/pyodide-lock.json": require("@/assets/runtime_bundle/engines/cosmology/pyodide/pyodide-lock.json"),
  "engines/cosmology/pyodide/pyodide_runtime_provenance.json": require("@/assets/runtime_bundle/engines/cosmology/pyodide/pyodide_runtime_provenance.json"),
  "witnesses/.orae-cosmology-bundle-provenance.json": require("@/assets/runtime_bundle/witnesses/.orae-cosmology-bundle-provenance.json"),
  "witnesses/bundle_manifest.sha256": require("@/assets/runtime_bundle/witnesses/bundle_manifest.sha256"),
  "witnesses/uaec_manifest.json": require("@/assets/runtime_bundle/witnesses/uaec_manifest.json"),
};

export function listExpoRuntimeBundleAssetRels(): string[] {
  return Object.keys(EXPO_RUNTIME_BUNDLE_ASSETS).sort((a, b) => {
    const aKey = a.toLowerCase();
    const bKey = b.toLowerCase();
    if (aKey < bKey) return -1;
    if (aKey > bKey) return 1;
    if (a < b) return -1;
    if (a > b) return 1;
    return 0;
  });
}
