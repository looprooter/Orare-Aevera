/**
 * OBS-3DC2 — Cosmology runtime bundle injection tests (Node).
 * Run: npx tsx tests/test_cosmology_runtime_bundle_injection.ts (from AstroApp/)
 */

import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";

import {
  cosmologyBackend,
  getInjectedCosmologyRuntimeBundleForTests,
  getInjectedCosmologyRuntimePackageForTests,
  resetCosmologyBackendForTests,
} from "../src/engine/runtime/backends/cosmologyBackend";
import { resolveExpoBundle, resolveExpoBundleRoot } from "../src/runtime/bootstrap";
import { resetCosmologySubstrateForTests } from "../../wasm/pyodide_bridge/substrate";
import { PYODIDE_INDEX_URL } from "../../wasm/pyodide_bridge/types";

const HERE = path.dirname(fileURLToPath(import.meta.url));
const REPO_ROOT = path.resolve(HERE, "../..");
const EXPO_BUNDLE_ROOT = resolveExpoBundleRoot({ repoRoot: REPO_ROOT });
const CERTIFIED_T = 631_152_000;

function assert(condition: boolean, message: string): void {
  if (!condition) {
    throw new Error(message);
  }
}

async function test_bundle_paths_exist(): Promise<void> {
  const bundle = await resolveExpoBundle({ repoRoot: REPO_ROOT });
  const cosmology = bundle.engines.cosmology;

  assert(fs.existsSync(cosmology.pyodide_js), "pyodide.js");
  assert(fs.existsSync(cosmology.pyodide_wasm), "pyodide.asm.wasm");
  assert(fs.existsSync(cosmology.python_stdlib_zip), "python_stdlib.zip");
  assert(fs.existsSync(cosmology.cosmology_bundle), "cosmology_bundle.zip");
  assert(fs.existsSync(cosmology.pyodide_index_dir), "pyodide_index_dir");
  assert(cosmology.pyodide_wasm.endsWith("pyodide.asm.wasm"), "wasm handle is canonical asm");
  assert(!("stdlib_dir" in cosmology), "stdlib_dir handle retired");
  assert(!("wheels_dir" in cosmology), "wheels_dir handle retired");
}

async function test_bundle_priority_skips_discovery(): Promise<void> {
  await resetCosmologyBackendForTests();
  const bundle = await resolveExpoBundle({ repoRoot: REPO_ROOT });
  const originalFetch = globalThis.fetch;

  let blockedDiscovery = false;
  globalThis.fetch = async (input: RequestInfo | URL, init?: RequestInit) => {
    const url = String(input);
    if (
      url.includes("cdn.jsdelivr.net") ||
      url.includes("/artifacts/pyodide/") ||
      url.startsWith(PYODIDE_INDEX_URL)
    ) {
      blockedDiscovery = true;
      throw new Error("Legacy Pyodide discovery must not run when runtimeBundle is provided");
    }
    return originalFetch(input, init);
  };

  try {
    await cosmologyBackend.initialize({ runtimeBundle: bundle });
    const raw = await cosmologyBackend.execute({
      op: "cosmology.state",
      params: { t: CERTIFIED_T },
    });
    const envelope = JSON.parse(raw) as { status: string };
    assert(envelope.status === "ok", `cosmology.state failed: ${raw}`);
    assert(!blockedDiscovery, "CDN /artifacts/pyodide discovery must not run with bundle");
  } finally {
    globalThis.fetch = originalFetch;
  }
}

async function test_backend_initialize_and_execute(): Promise<void> {
  await resetCosmologyBackendForTests();
  const bundle = await resolveExpoBundle({ repoRoot: REPO_ROOT });

  await cosmologyBackend.initialize({ runtimeBundle: bundle });
  assert(
    getInjectedCosmologyRuntimeBundleForTests()?.manifest.bundle_id === bundle.manifest.bundle_id,
    "backend must remember injected bundle",
  );

  const pkg = getInjectedCosmologyRuntimePackageForTests();
  assert(pkg !== null, "substrate must receive runtime package");
  assert(pkg!.js === bundle.engines.cosmology.pyodide_js, "package js handle");
  assert(pkg!.cosmologyBundle === bundle.engines.cosmology.cosmology_bundle, "package zip handle");

  const raw = await cosmologyBackend.execute({
    op: "cosmology.state",
    params: { t: CERTIFIED_T },
  });
  const envelope = JSON.parse(raw) as {
    status: string;
    result?: { sun?: unknown; moon?: unknown; planets?: unknown };
  };
  assert(envelope.status === "ok", `cosmology.state failed: ${raw}`);
  assert(envelope.result?.sun !== undefined, "sun");
  assert(envelope.result?.moon !== undefined, "moon");
  assert(envelope.result?.planets !== undefined, "planets");
}

async function test_legacy_repo_walk_unchanged(): Promise<void> {
  await resetCosmologySubstrateForTests();
  const { computeCosmology } = await import("../../wasm/pyodide_bridge/cosmology_runner");
  const { resetPyodideRuntime } = await import("../../wasm/pyodide_bridge/runtime");
  const { EPOCH_ID } = await import("../../wasm/pyodide_bridge/types");

  await resetPyodideRuntime();
  const result = await computeCosmology(CERTIFIED_T);
  assert("sun" in result, "legacy path: missing sun");
  assert(result.epoch === EPOCH_ID, `legacy path: epoch must be ${EPOCH_ID}`);
}

async function main(): Promise<void> {
  console.log("Cosmology runtime bundle injection (OBS-3DC2)...\n");
  if (!fs.existsSync(path.join(EXPO_BUNDLE_ROOT, "manifest.json"))) {
    console.error(
      `SKIP: staged bundle missing at ${EXPO_BUNDLE_ROOT} — run assemble_runtime_bundle.py first`,
    );
    process.exit(1);
  }

  await test_bundle_paths_exist();
  await test_bundle_priority_skips_discovery();
  await test_backend_initialize_and_execute();
  await test_legacy_repo_walk_unchanged();

  console.log("\nCOSMOLOGY_RUNTIME_BUNDLE_INJECTION_OK");
}

main().catch((error) => {
  console.error("\nCosmology runtime bundle injection FAILED:", error);
  process.exit(1);
});
