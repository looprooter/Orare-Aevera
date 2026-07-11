/**
 * OBS-3E / 3EA — Certified offline runtime harness tests (Node).
 * Run: npx tsx tests/offline/test_offline_runtime.ts (from AstroApp/)
 */

import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";

import {
  assertCertifiedOfflineClean,
  bootstrapCertifiedOffline,
  CERTIFIED_OFFLINE_ATOMIC_T,
  classifyForbiddenCertifiedFetch,
  clearOfflineCertificationViolationsForTests,
  getOfflineCertificationViolations,
  installCertifiedOfflineFetchGuard,
  OFFLINE_CERTIFICATION_VIOLATION,
  probeCalendarSnapshot,
  probeCosmologyState,
  resetOfflineCertificationRuntime,
  uninstallCertifiedOfflineFetchGuardForTests,
} from "../../src/runtime/bootstrap/OfflineCertification";
import { resolveExpoBundleRoot } from "../../src/runtime/bootstrap/ResolvedRuntimeBundle";
import { RuntimeDeterminismError } from "../../src/runtime/runtimeDeterminismError";

const HERE = path.dirname(fileURLToPath(import.meta.url));
const REPO_ROOT = path.resolve(HERE, "../../..");
const EXPO_BUNDLE_ROOT = resolveExpoBundleRoot({ repoRoot: REPO_ROOT });

function assert(condition: boolean, message: string): void {
  if (!condition) {
    throw new Error(message);
  }
}

async function test_forbidden_fetch_classifier(): Promise<void> {
  assert(classifyForbiddenCertifiedFetch("https://cdn.jsdelivr.net/pyodide/")?.kind === "cdn_jsdelivr", "cdn");
  assert(
    classifyForbiddenCertifiedFetch("/artifacts/pyodide/cosmology_bundle.zip")?.kind === "artifacts_pyodide",
    "artifacts pyodide",
  );
  assert(
    classifyForbiddenCertifiedFetch("/assets/wasm/engine.wasm")?.kind === "assets_wasm",
    "assets wasm",
  );
  assert(
    classifyForbiddenCertifiedFetch("https://example.com/data")?.kind === "external_network",
    "external",
  );
}

async function test_network_guard_blocks_external_fetch(): Promise<void> {
  clearOfflineCertificationViolationsForTests();
  installCertifiedOfflineFetchGuard({ blockAllNetwork: true });

  let blocked = false;
  try {
    await fetch("https://cdn.jsdelivr.net/pyodide/v0.27.7/full/");
  } catch (error) {
    blocked = error instanceof RuntimeDeterminismError;
  }

  assert(getOfflineCertificationViolations().length > 0, "violations recorded");
  uninstallCertifiedOfflineFetchGuardForTests();
  assert(blocked, "external fetch must be blocked");
}

async function test_certified_offline_bootstrap_expo(): Promise<void> {
  await resetOfflineCertificationRuntime();
  const bundle = await bootstrapCertifiedOffline({ shell: "expo", repoRoot: REPO_ROOT });
  assert(bundle.shell === "expo", "expo shell");
  assert(bundle.manifest.bundle_id.length > 0, "bundle id");

  const calendar = await probeCalendarSnapshot(CERTIFIED_OFFLINE_ATOMIC_T);
  assert(typeof calendar.mayan_atomic_s === "number", "calendar snapshot");

  const cosmic = await probeCosmologyState(CERTIFIED_OFFLINE_ATOMIC_T);
  assert(cosmic.sun !== undefined, "cosmic sun");
  assert(cosmic.moon !== undefined, "cosmic moon");
  assert(cosmic.planets !== undefined, "cosmic planets");

  assertCertifiedOfflineClean();
}

async function test_certified_offline_semantic_violation(): Promise<void> {
  installCertifiedOfflineFetchGuard({ blockAllNetwork: true });
  let message = "";
  try {
    await fetch("https://cdn.jsdelivr.net/pyodide/v0.27.7/full/");
  } catch (error) {
    message = error instanceof Error ? error.message : String(error);
  } finally {
    uninstallCertifiedOfflineFetchGuardForTests();
  }
  assert(message.includes(OFFLINE_CERTIFICATION_VIOLATION), "semantic violation message");
}

async function main(): Promise<void> {
  console.log("Offline runtime certification harness (OBS-3E / 3EA)...\n");
  if (!fs.existsSync(path.join(EXPO_BUNDLE_ROOT, "manifest.json"))) {
    console.error(`SKIP: staged bundle missing at ${EXPO_BUNDLE_ROOT}`);
    process.exit(1);
  }

  const tests: Array<[string, () => Promise<void>]> = [
    ["forbidden fetch classifier", test_forbidden_fetch_classifier],
    ["network guard blocks external fetch", test_network_guard_blocks_external_fetch],
    ["certified offline bootstrap (expo)", test_certified_offline_bootstrap_expo],
    ["semantic offline violation message", test_certified_offline_semantic_violation],
  ];

  for (const [name, fn] of tests) {
    process.stdout.write(`  ${name}... `);
    await fn();
    console.log("OK");
  }

  console.log(`\nAll ${tests.length} offline harness tests passed.`);
}

main().catch((error: unknown) => {
  console.error(error);
  process.exit(1);
});
