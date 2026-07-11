/**
 * OBS-3DB — ResolvedRuntimeBundle contract tests (Node).
 * Run: npx tsx tests/test_resolved_runtime_bundle.ts (from AstroApp/)
 */

import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";

import {
  RESOLVED_RUNTIME_BUNDLE_SCHEMA,
  RUNTIME_BUNDLE_MANIFEST_SCHEMA,
  buildResolvedRuntimeBundle,
  joinBundlePath,
  loadResolvedRuntimeBundle,
  loadRuntimeBundleManifest,
  resolveExpoBundle,
  resolveExpoBundleRoot,
  resolveWitnessPaths,
  validateResolvedRuntimeBundle,
} from "../src/runtime/bootstrap";

const HERE = path.dirname(fileURLToPath(import.meta.url));
const REPO_ROOT = path.resolve(HERE, "../..");
const EXPO_BUNDLE_ROOT = resolveExpoBundleRoot({ repoRoot: REPO_ROOT });

function assert(condition: boolean, message: string): void {
  if (!condition) {
    throw new Error(message);
  }
}

async function test_load_manifest(): Promise<void> {
  const manifest = await loadRuntimeBundleManifest(EXPO_BUNDLE_ROOT);
  assert(manifest.schema === RUNTIME_BUNDLE_MANIFEST_SCHEMA, "manifest schema");
  assert(manifest.engines.calendar.engine_type === "wasm", "calendar engine");
  assert(manifest.engines.cosmology.engine_type === "pyodide", "cosmology engine");
}

async function test_build_resolved_matches_python_layout(): Promise<void> {
  const manifest = await loadRuntimeBundleManifest(EXPO_BUNDLE_ROOT);
  const bundle = buildResolvedRuntimeBundle({
    bundleRoot: EXPO_BUNDLE_ROOT,
    shell: "expo",
    manifest,
  });

  assert(bundle.schema === RESOLVED_RUNTIME_BUNDLE_SCHEMA, "resolved schema");
  assert(bundle.shell === "expo", "shell");
  assert(fs.existsSync(bundle.engines.calendar.wasm), "calendar wasm exists");
  assert(fs.existsSync(bundle.engines.cosmology.pyodide_js), "pyodide.js exists");
  assert(fs.existsSync(bundle.engines.cosmology.cosmology_bundle), "cosmology zip exists");
  assert(
    bundle.engines.calendar.wasm.endsWith(path.join("engines", "calendar", "engine.wasm")),
    "wasm path suffix",
  );
  assert(
    bundle.engines.cosmology.pyodide_index_dir.endsWith(
      path.join("engines", "cosmology", "pyodide"),
    ),
    "pyodide index dir suffix",
  );
}

async function test_load_resolved_runtime_bundle(): Promise<void> {
  const bundle = await loadResolvedRuntimeBundle({
    bundleRoot: EXPO_BUNDLE_ROOT,
    shell: "canonical",
  });
  validateResolvedRuntimeBundle(bundle);
}

async function test_witness_paths(): Promise<void> {
  const bundle = await resolveExpoBundle({ repoRoot: REPO_ROOT });
  const witnesses = resolveWitnessPaths(bundle);
  assert(fs.existsSync(witnesses.bundle_manifest_sha256), "bundle witness file");
  assert(fs.existsSync(witnesses.uaec_manifest), "uaec manifest");
  assert(fs.existsSync(witnesses.pyodide_runtime_provenance), "pyodide provenance");
}

async function test_join_bundle_path_url(): Promise<void> {
  const joined = joinBundlePath("https://example.com/assets/runtime_bundle", "manifest.json");
  assert(joined === "https://example.com/assets/runtime_bundle/manifest.json", joined);
}

async function test_validation_rejects_bad_schema(): Promise<void> {
  let threw = false;
  try {
    validateResolvedRuntimeBundle({ schema: "bad" });
  } catch {
    threw = true;
  }
  assert(threw, "invalid bundle must throw");
}

async function main(): Promise<void> {
  console.log("ResolvedRuntimeBundle contract (OBS-3DB)...\n");
  if (!fs.existsSync(path.join(EXPO_BUNDLE_ROOT, "manifest.json"))) {
    console.error(
      `SKIP: staged bundle missing at ${EXPO_BUNDLE_ROOT} — run assemble_runtime_bundle.py first`,
    );
    process.exit(1);
  }
  await test_load_manifest();
  await test_build_resolved_matches_python_layout();
  await test_load_resolved_runtime_bundle();
  await test_witness_paths();
  await test_join_bundle_path_url();
  await test_validation_rejects_bad_schema();
  console.log("\nRESOLVED_RUNTIME_BUNDLE_OK");
}

main().catch((error) => {
  console.error("\nResolvedRuntimeBundle FAILED:", error);
  process.exit(1);
});
