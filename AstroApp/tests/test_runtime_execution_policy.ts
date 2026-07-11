/**
 * OBS-3DD — Runtime execution policy tests (Node).
 * Run: npx tsx tests/test_runtime_execution_policy.ts (from AstroApp/)
 */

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
  resetCalendarBackendForTests,
} from "../src/engine/runtime/backends/calendarBackend";
import {
  cosmologyBackend,
  resetCosmologyBackendForTests,
} from "../src/engine/runtime/backends/cosmologyBackend";
import {
  CERTIFIED_BUNDLE_REQUIRED_MESSAGE,
  DISCOVERY_FORBIDDEN_MESSAGE,
  resetRuntimeExecutionPolicyForTests,
  resolveExpoBundle,
  resolveExpoBundleRoot,
  setRuntimeExecutionPolicyForTests,
} from "../src/runtime/bootstrap";
import { RuntimeDeterminismError } from "../src/runtime/runtimeDeterminismError";
import { resetCosmologySubstrateForTests } from "../../wasm/pyodide_bridge/substrate";
import { PYODIDE_INDEX_URL } from "../../wasm/pyodide_bridge/types";

const HERE = path.dirname(fileURLToPath(import.meta.url));
const REPO_ROOT = path.resolve(HERE, "../..");
const LEGACY_WASM_PATH = path.join(REPO_ROOT, "AstroApp/assets/wasm/engine.wasm");
const CERTIFIED_T = 631_152_000;

function assert(condition: boolean, message: string): void {
  if (!condition) {
    throw new Error(message);
  }
}

function assertThrowsSemantic(messageSubstring: string, fn: () => Promise<void>): Promise<void> {
  return fn().then(
    () => {
      throw new Error(`expected semantic failure containing: ${messageSubstring}`);
    },
    (error: unknown) => {
      const text = error instanceof Error ? error.message : String(error);
      assert(text.includes(messageSubstring), `expected "${messageSubstring}" in: ${text}`);
    },
  );
}

async function test_certified_calendar_requires_bundle(): Promise<void> {
  resetEngineArtifactsCacheForTests();
  setRuntimeExecutionPolicyForTests("certified");

  await assertThrowsSemantic(CERTIFIED_BUNDLE_REQUIRED_MESSAGE, async () => {
    await resolveEngineArtifacts();
  });
}

async function test_certified_calendar_never_discovers(): Promise<void> {
  resetEngineArtifactsCacheForTests();
  setRuntimeExecutionPolicyForTests("certified");
  const bundle = await resolveExpoBundle({ repoRoot: REPO_ROOT });
  const originalFetch = globalThis.fetch;

  let discoveryAttempted = false;
  globalThis.fetch = async (input: RequestInfo | URL, init?: RequestInit) => {
    const url = String(input);
    if (
      url.includes(UAEC_PATHS.wasm) ||
      url.includes(UAEC_PATHS.manifest) ||
      url.includes(UAEC_PATHS.state)
    ) {
      discoveryAttempted = true;
    }
    return originalFetch(input, init);
  };

  try {
    await resolveEngineArtifacts({ runtimeBundle: bundle });
    assert(!discoveryAttempted, "certified bundle path must not touch UAEC discovery");
  } finally {
    globalThis.fetch = originalFetch;
  }
}

async function test_certified_cosmology_requires_bundle(): Promise<void> {
  await resetCosmologyBackendForTests();
  setRuntimeExecutionPolicyForTests("certified");

  await assertThrowsSemantic(CERTIFIED_BUNDLE_REQUIRED_MESSAGE, async () => {
    await cosmologyBackend.initialize();
  });
}

async function test_certified_cosmology_with_bundle_executes(): Promise<void> {
  await resetCosmologyBackendForTests();
  setRuntimeExecutionPolicyForTests("certified");
  const bundle = await resolveExpoBundle({ repoRoot: REPO_ROOT });

  await cosmologyBackend.initialize({ runtimeBundle: bundle });
  const raw = await cosmologyBackend.execute({
    op: "cosmology.state",
    params: { t: CERTIFIED_T },
  });
  const envelope = JSON.parse(raw) as { status: string };
  assert(envelope.status === "ok", `cosmology.state failed: ${raw}`);
}

async function test_development_calendar_discovery_succeeds(): Promise<void> {
  resetEngineArtifactsCacheForTests();
  setRuntimeExecutionPolicyForTests("development");
  assert(fs.existsSync(LEGACY_WASM_PATH), `legacy wasm missing at ${LEGACY_WASM_PATH}`);

  const artifacts = await resolveEngineArtifacts({ wasmPath: LEGACY_WASM_PATH });
  assert(artifacts.engineWasm.byteLength > 0, "development wasmPath must load");
}

async function test_development_cosmology_discovery_succeeds(): Promise<void> {
  await resetCosmologySubstrateForTests();
  setRuntimeExecutionPolicyForTests("development");
  const { computeCosmology } = await import("../../wasm/pyodide_bridge/cosmology_runner");
  const { resetPyodideRuntime } = await import("../../wasm/pyodide_bridge/runtime");

  await resetPyodideRuntime();
  const result = await computeCosmology(CERTIFIED_T);
  assert("sun" in result, "development discovery must execute cosmology");
}

async function test_testing_default_allows_legacy_pyodide(): Promise<void> {
  resetRuntimeExecutionPolicyForTests();
  await resetCosmologySubstrateForTests();
  const { computeCosmology } = await import("../../wasm/pyodide_bridge/cosmology_runner");
  const { resetPyodideRuntime } = await import("../../wasm/pyodide_bridge/runtime");

  await resetPyodideRuntime();
  const result = await computeCosmology(CERTIFIED_T);
  assert("sun" in result, "testing policy must allow legacy cosmology path");
}

async function test_discovery_forbidden_without_package(): Promise<void> {
  const { loadPyodideInstance } = await import("../../wasm/pyodide_bridge/platform/loadPyodide");

  await assertThrowsSemantic(DISCOVERY_FORBIDDEN_MESSAGE, async () => {
    await loadPyodideInstance({ allowArtifactDiscovery: false });
  });
}

async function test_certified_cosmology_blocks_cdn_when_no_bundle(): Promise<void> {
  await resetCosmologyBackendForTests();
  setRuntimeExecutionPolicyForTests("certified");

  await assertThrowsSemantic(CERTIFIED_BUNDLE_REQUIRED_MESSAGE, async () => {
    const originalFetch = globalThis.fetch;
    globalThis.fetch = async () => {
      throw new Error(`CDN must not be reached: ${PYODIDE_INDEX_URL}`);
    };
    try {
      await cosmologyBackend.initialize();
    } finally {
      globalThis.fetch = originalFetch;
    }
  });
}

async function test_certified_calendar_backend_requires_bundle(): Promise<void> {
  await resetCalendarBackendForTests();
  setRuntimeExecutionPolicyForTests("certified");

  await assertThrowsSemantic(CERTIFIED_BUNDLE_REQUIRED_MESSAGE, async () => {
    await calendarBackend.initialize();
  });
}

async function main(): Promise<void> {
  console.log("Runtime execution policy (OBS-3DD)...\n");
  const bundleRoot = resolveExpoBundleRoot({ repoRoot: REPO_ROOT });
  if (!fs.existsSync(path.join(bundleRoot, "manifest.json"))) {
    console.error(`SKIP: staged bundle missing at ${bundleRoot}`);
    process.exit(1);
  }

  try {
    await test_certified_calendar_requires_bundle();
    await test_certified_calendar_never_discovers();
    await test_certified_cosmology_requires_bundle();
    await test_certified_cosmology_with_bundle_executes();
    await test_development_calendar_discovery_succeeds();
    await test_development_cosmology_discovery_succeeds();
    await test_testing_default_allows_legacy_pyodide();
    await test_discovery_forbidden_without_package();
    await test_certified_cosmology_blocks_cdn_when_no_bundle();
    await test_certified_calendar_backend_requires_bundle();
    console.log("\nRUNTIME_EXECUTION_POLICY_OK");
  } finally {
    resetRuntimeExecutionPolicyForTests();
    await resetCalendarBackendForTests();
    await resetCosmologyBackendForTests();
    resetEngineArtifactsCacheForTests();
  }
}

main().catch((error) => {
  if (error instanceof RuntimeDeterminismError) {
    console.error("\nRuntime execution policy FAILED:", error.message);
  } else {
    console.error("\nRuntime execution policy FAILED:", error);
  }
  process.exit(1);
});
