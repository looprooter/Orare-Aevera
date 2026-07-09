/**
 * R-5C.4 / R-5C.10 — Runtime ABI semantic certification tests.
 * Run: npx tsx tests/test_runtime_abi_semantics.ts (from AstroApp/)
 */

import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";

import { BackendRegistry } from "../src/engine/runtime/backendRegistryCore";
import type {
  BackendAdapter,
  BackendExecuteRequest,
  BackendHealth,
  BackendLocalState,
} from "../src/engine/runtime/backends/types";
import { RuntimeKernel } from "../src/engine/runtime/kernel/RuntimeKernelCore";

const HERE = path.dirname(fileURLToPath(import.meta.url));
const SRC = path.resolve(HERE, "../src");

function assert(condition: boolean, message: string): void {
  if (!condition) {
    throw new Error(message);
  }
}

function readSrc(rel: string): string {
  return fs.readFileSync(path.join(SRC, rel), "utf8");
}

function createTrackingBackend(
  id: "calendar" | "cosmology",
): BackendAdapter & {
  initCount: number;
  execCount: number;
  healthCount: number;
  setForcedState(state: BackendLocalState): void;
} {
  const tracker = {
    initCount: 0,
    execCount: 0,
    healthCount: 0,
    forcedState: "uninitialized" as BackendLocalState,
  };

  return {
    id,
    setForcedState(state: BackendLocalState) {
      tracker.forcedState = state;
    },
    async initialize() {
      tracker.initCount += 1;
      tracker.forcedState = "ready";
    },
    async execute(request: BackendExecuteRequest) {
      tracker.execCount += 1;
      return JSON.stringify({ status: "ok", result: { op: request.op }, ok: true });
    },
    async health(): Promise<BackendHealth> {
      tracker.healthCount += 1;
      return tracker.forcedState === "ready"
        ? { status: "ok" }
        : { status: "degraded", detail: `${id} not ready` };
    },
    status() {
      return { id, state: tracker.forcedState };
    },
    async shutdown() {
      tracker.forcedState = "uninitialized";
    },
    get initCount() {
      return tracker.initCount;
    },
    get execCount() {
      return tracker.execCount;
    },
    get healthCount() {
      return tracker.healthCount;
    },
  };
}

function testStatusIsSynchronousPassive(): void {
  const registry = new BackendRegistry();
  const calendar = createTrackingBackend("calendar");
  const cosmology = createTrackingBackend("cosmology");
  registry.register(calendar);
  registry.register(cosmology);
  const kernel = new RuntimeKernel(registry);

  const before = { cal: calendar.initCount, cos: cosmology.initCount };
  const status = kernel.status();
  const after = { cal: calendar.initCount, cos: cosmology.initCount };

  assert(status.state === "uninitialized", "cold kernel reports uninitialized");
  assert(before.cal === after.cal && before.cos === after.cos, "status() must not initialize backends");
  assert(status.backends.calendar.state === "uninitialized", "calendar structural state exposed");
}

async function testHealthIsPassive(): Promise<void> {
  const registry = new BackendRegistry();
  const calendar = createTrackingBackend("calendar");
  const cosmology = createTrackingBackend("cosmology");
  registry.register(calendar);
  registry.register(cosmology);
  const kernel = new RuntimeKernel(registry);

  const before = { cal: calendar.initCount, cos: cosmology.initCount };
  await kernel.health();
  const after = { cal: calendar.initCount, cos: cosmology.initCount };

  assert(before.cal === after.cal && before.cos === after.cos, "health() must not initialize backends");
  assert(calendar.healthCount === 1 && cosmology.healthCount === 1, "health() queries backend health only");
}

async function testTruthCollectionIsLifecycleNeutral(): Promise<void> {
  const registry = new BackendRegistry();
  const calendar = createTrackingBackend("calendar");
  const cosmology = createTrackingBackend("cosmology");
  registry.register(calendar);
  registry.register(cosmology);
  const kernel = new RuntimeKernel(registry);

  const before = { cal: calendar.initCount, cos: cosmology.initCount };
  const status = kernel.status();
  const health = await kernel.health();
  const after = { cal: calendar.initCount, cos: cosmology.initCount };

  assert(before.cal === after.cal && before.cos === after.cos, "truth collection must not init");
  assert(status.state === "uninitialized", "truth status is structural");
  assert(health.state === "uninitialized", "truth health reflects kernel state");
}

function testPublicBarrelExportsTier1Only(): void {
  const publicSrc = readSrc("engine/runtime/public.ts");

  const requiredExports = [
    "getRuntimeKernel",
    "createRuntimeKernel",
    "RuntimeKernel",
    "collectRuntimeTruth",
    "collectRuntimeAttestation",
    "projectRuntimeAttestation",
    "projectCapabilities",
    "projectEngineReady",
    "projectOracleExecuting",
    "projectUaecHealth",
    "projectContractHealthEnvelope",
    "BackendAdapter",
  ];
  for (const symbol of requiredExports) {
    assert(publicSrc.includes(symbol), `public barrel must export ${symbol}`);
  }

  const forbiddenInBarrel = [
    "export { resetRuntimeKernelForTests",
    "export { RuntimeKernelCore",
    "export { getBackendRegistry",
    "export { BackendRegistry",
    "export { operationDispatcher",
    "export { calendarBackend",
    "export { cosmologyBackend",
    "export { resolveEngineQuery",
    "export { wasmLoader",
  ];
  for (const symbol of forbiddenInBarrel) {
    assert(!publicSrc.includes(symbol), `public barrel must not reference ${symbol}`);
  }
}

function testExecutionChainSimplified(): void {
  const facade = readSrc("engine/facade.ts");
  const client = readSrc("engine/runtimeContractClient.ts");

  assert(facade.includes("getRuntimeContractClient"), "facade uses RuntimeContractClient");
  assert(!facade.includes("queryEngine"), "facade must not use queryEngine");
  assert(!facade.includes("getEngine"), "facade must not use getEngine");
  assert(client.includes("getRuntimeKernel().executeQuery"), "contract client calls kernel directly");
  assert(!client.includes("resolveEngineQuery"), "contract client must not use resolveEngineQuery");
}

async function main(): Promise<void> {
  testStatusIsSynchronousPassive();
  await testHealthIsPassive();
  await testTruthCollectionIsLifecycleNeutral();
  testPublicBarrelExportsTier1Only();
  testExecutionChainSimplified();
  console.log("RUNTIME_ABI_SEMANTICS_OK");
}

main().catch((err) => {
  console.error(err);
  process.exit(1);
});
