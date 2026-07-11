/**
 * OBS-3E / 3EC — Expo native offline certification (Node packaged assets).
 * Run: npx tsx tests/offline/test_offline_expo.ts (from AstroApp/)
 */

import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";

import {
  assertCertifiedOfflineClean,
  bootstrapCertifiedOffline,
  CERTIFIED_OFFLINE_ATOMIC_T,
  bundleRootHasManifest,
  probeCalendarSnapshot,
  probeCosmologyState,
  resolveCertifiedBundleRoot,
} from "../../src/runtime/bootstrap/OfflineCertification";
import { resolveExpoBundleRoot } from "../../src/runtime/bootstrap/ResolvedRuntimeBundle";
import {
  getInjectedCalendarRuntimeBundleForTests,
} from "../../src/engine/runtime/backends/calendarBackend";
import {
  getInjectedCosmologyRuntimeBundleForTests,
  getInjectedCosmologyRuntimePackageForTests,
} from "../../src/engine/runtime/backends/cosmologyBackend";

const HERE = path.dirname(fileURLToPath(import.meta.url));
const REPO_ROOT = path.resolve(HERE, "../../..");
const EXPO_BUNDLE_ROOT = resolveExpoBundleRoot({ repoRoot: REPO_ROOT });

function assert(condition: boolean, message: string): void {
  if (!condition) {
    throw new Error(message);
  }
}

async function test_expo_packaged_assets_only(): Promise<void> {
  assert(bundleRootHasManifest(EXPO_BUNDLE_ROOT), "expo bundle manifest");

  const bundle = await bootstrapCertifiedOffline({ shell: "expo", repoRoot: REPO_ROOT });
  assert(bundle.bundle_root.includes("runtime_bundle"), "filesystem bundle root");

  const calendarBundle = getInjectedCalendarRuntimeBundleForTests();
  const cosmologyBundle = getInjectedCosmologyRuntimeBundleForTests();
  assert(calendarBundle?.manifest.bundle_id === bundle.manifest.bundle_id, "calendar injection");
  assert(cosmologyBundle?.manifest.bundle_id === bundle.manifest.bundle_id, "cosmology injection");

  const pkg = getInjectedCosmologyRuntimePackageForTests();
  assert(pkg !== null, "pyodide runtime package");
  assert(fs.existsSync(pkg!.js), "local pyodide.js");
  assert(fs.existsSync(pkg!.cosmologyBundle), "local cosmology zip");

  assert(fs.existsSync(bundle.engines.calendar.wasm), "calendar wasm handle");
  assert(fs.existsSync(bundle.engines.cosmology.pyodide_wasm), "pyodide wasm handle");

  await probeCalendarSnapshot(CERTIFIED_OFFLINE_ATOMIC_T);
  await probeCosmologyState(CERTIFIED_OFFLINE_ATOMIC_T);
  assertCertifiedOfflineClean();
}

async function test_expo_bundle_layout(): Promise<void> {
  const root = resolveCertifiedBundleRoot({ shell: "expo", repoRoot: REPO_ROOT });
  const required = [
    "manifest.json",
    "witnesses/bundle_manifest.sha256",
    "engines/calendar/engine.wasm",
    "engines/calendar/wasmManifest.json",
    "engines/cosmology/cosmology_bundle.zip",
    "engines/cosmology/pyodide/pyodide.js",
    "engines/cosmology/pyodide/pyodide.asm.js",
    "engines/cosmology/pyodide/pyodide.asm.wasm",
    "engines/cosmology/pyodide/python_stdlib.zip",
    "engines/cosmology/pyodide/pyodide-lock.json",
    "engines/cosmology/pyodide/pyodide_runtime_provenance.json",
  ];
  for (const rel of required) {
    assert(fs.existsSync(path.join(root, rel)), `missing ${rel}`);
  }
  const forbidden = [
    "engines/cosmology/pyodide/pyodide.wasm",
    "engines/cosmology/pyodide/stdlib",
    "engines/cosmology/pyodide/wheels",
  ];
  for (const rel of forbidden) {
    assert(!fs.existsSync(path.join(root, rel)), `retired compat present: ${rel}`);
  }
}

async function main(): Promise<void> {
  console.log("Expo native offline certification (OBS-3E / 3EC)...\n");
  if (!fs.existsSync(path.join(EXPO_BUNDLE_ROOT, "manifest.json"))) {
    console.error(`SKIP: staged bundle missing at ${EXPO_BUNDLE_ROOT}`);
    process.exit(1);
  }

  const tests: Array<[string, () => Promise<void>]> = [
    ["expo bundle layout", test_expo_bundle_layout],
    ["expo packaged assets only bootstrap", test_expo_packaged_assets_only],
  ];

  for (const [name, fn] of tests) {
    process.stdout.write(`  ${name}... `);
    await fn();
    console.log("OK");
  }

  console.log(`\nAll ${tests.length} Expo offline certification tests passed.`);
}

main().catch((error: unknown) => {
  console.error(error);
  process.exit(1);
});
