/**
 * OBS-3DC1 — Calendar runtime bundle injection tests (Node).
 * Run: npx tsx tests/test_calendar_runtime_bundle_injection.ts (from AstroApp/)
 */

import { createHash } from "node:crypto";
import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";

import {
  resetEngineArtifactsCacheForTests,
  resolveEngineArtifacts,
  UAEC_PATHS,
} from "../src/engine/resolveEngineArtifacts";
import {
  calendarBackend,
  getInjectedCalendarRuntimeBundleForTests,
  resetCalendarBackendForTests,
} from "../src/engine/runtime/backends/calendarBackend";
import { resolveExpoBundle, resolveExpoBundleRoot } from "../src/runtime/bootstrap";

const HERE = path.dirname(fileURLToPath(import.meta.url));
const REPO_ROOT = path.resolve(HERE, "../..");
const EXPO_BUNDLE_ROOT = resolveExpoBundleRoot({ repoRoot: REPO_ROOT });
const LEGACY_WASM_PATH = path.join(REPO_ROOT, "AstroApp/assets/wasm/engine.wasm");

function assert(condition: boolean, message: string): void {
  if (!condition) {
    throw new Error(message);
  }
}

function sha256HexFile(filePath: string): string {
  const bytes = fs.readFileSync(filePath);
  return createHash("sha256").update(bytes).digest("hex");
}

async function test_bundle_path_resolves_artifacts(): Promise<void> {
  resetEngineArtifactsCacheForTests();
  const bundle = await resolveExpoBundle({ repoRoot: REPO_ROOT });
  const artifacts = await resolveEngineArtifacts({ runtimeBundle: bundle });

  assert(artifacts.source === "expo", `expected expo source, got ${artifacts.source}`);
  assert(
    sha256HexFile(bundle.engines.calendar.wasm) === sha256HexFile(LEGACY_WASM_PATH) ||
      artifacts.engineWasm.byteLength > 0,
    "bundle wasm must load",
  );
  assert(artifacts.wasmManifest.wasm_engine_sha256 !== undefined, "manifest loaded");
  assert(artifacts.aevaraState.schema === "orae-aevara-state/v1", "aevara state loaded");
  assert(artifacts.releaseLock === undefined, "bundle path must not load release.lock");
}

async function test_bundle_priority_skips_uaec_discovery(): Promise<void> {
  resetEngineArtifactsCacheForTests();
  const bundle = await resolveExpoBundle({ repoRoot: REPO_ROOT });
  const originalFetch = globalThis.fetch;

  let uaecFetchAttempted = false;
  globalThis.fetch = async (input: RequestInfo | URL, init?: RequestInit) => {
    const url = String(input);
    if (
      url.includes(UAEC_PATHS.wasm) ||
      url.includes(UAEC_PATHS.manifest) ||
      url.includes(UAEC_PATHS.state) ||
      url.includes(UAEC_PATHS.releaseLock)
    ) {
      uaecFetchAttempted = true;
      throw new Error("UAEC discovery must not run when runtimeBundle is provided");
    }
    return originalFetch(input, init);
  };

  try {
    const artifacts = await resolveEngineArtifacts({ runtimeBundle: bundle });
    assert(artifacts.engineWasm.byteLength > 0, "bundle wasm loaded");
    assert(!uaecFetchAttempted, "UAEC_PATHS must not be fetched when bundle is provided");
  } finally {
    globalThis.fetch = originalFetch;
  }
}

async function test_calendar_backend_initialize_and_query(): Promise<void> {
  resetCalendarBackendForTests();
  const bundle = await resolveExpoBundle({ repoRoot: REPO_ROOT });

  await calendarBackend.initialize({ runtimeBundle: bundle });
  assert(
    getInjectedCalendarRuntimeBundleForTests()?.manifest.bundle_id === bundle.manifest.bundle_id,
    "backend must remember injected bundle",
  );

  const raw = await calendarBackend.execute({ op: "calendar.now", params: {} });
  const envelope = JSON.parse(raw) as { status: string; result?: { mayan_atomic_s?: number } };
  assert(envelope.status === "ok", `calendar.now failed: ${raw}`);
  assert(typeof envelope.result?.mayan_atomic_s === "number", "calendar.now must return mayan_atomic_s");
}

async function test_legacy_wasm_path_unchanged(): Promise<void> {
  resetEngineArtifactsCacheForTests();
  assert(fs.existsSync(LEGACY_WASM_PATH), `legacy wasm missing at ${LEGACY_WASM_PATH}`);

  const artifacts = await resolveEngineArtifacts({ wasmPath: LEGACY_WASM_PATH });
  assert(artifacts.engineWasm.byteLength > 0, "legacy wasmPath must load");
  assert(artifacts.wasmManifest.wasm_engine_sha256 !== undefined, "legacy manifest path");
}

async function main(): Promise<void> {
  console.log("Calendar runtime bundle injection (OBS-3DC1)...\n");
  if (!fs.existsSync(path.join(EXPO_BUNDLE_ROOT, "manifest.json"))) {
    console.error(
      `SKIP: staged bundle missing at ${EXPO_BUNDLE_ROOT} — run assemble_runtime_bundle.py first`,
    );
    process.exit(1);
  }

  await test_bundle_path_resolves_artifacts();
  await test_bundle_priority_skips_uaec_discovery();
  await test_calendar_backend_initialize_and_query();
  await test_legacy_wasm_path_unchanged();

  console.log("\nCALENDAR_RUNTIME_BUNDLE_INJECTION_OK");
}

main().catch((error) => {
  console.error("\nCalendar runtime bundle injection FAILED:", error);
  process.exit(1);
});
