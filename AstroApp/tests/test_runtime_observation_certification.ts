/**
 * R-4D — Runtime observation freeze certification tests.
 * Run: npx tsx tests/test_runtime_observation_certification.ts (from AstroApp/)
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
import { projectRuntimeAttestation } from "../src/engine/runtime/truth/projectAttestation";
import { projectCapabilities } from "../src/engine/runtime/truth/projectCapabilities";
import {
  projectEngineReady,
  projectOracleExecuting,
} from "../src/engine/runtime/truth/projectReadiness";
import { projectUaecHealth } from "../src/engine/runtime/truth/projectUaecHealth";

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

function assertNoForbiddenObservationProbes(fileRel: string, allowedPatterns: string[] = []): void {
  const content = readSrc(fileRel);
  const forbidden = [
    "loadWasmEngine",
    "callWasmEngine",
    "getPyodideRuntime",
    "resolveEngineArtifacts(",
  ];
  for (const token of forbidden) {
    if (content.includes(token) && !allowedPatterns.some((p) => content.includes(p))) {
      throw new Error(`${fileRel} contains forbidden observation probe: ${token}`);
    }
  }
}

function createTrackingBackend(
  id: "calendar" | "cosmology",
): BackendAdapter & {
  initCount: number;
  execCount: number;
  setForcedState(state: BackendLocalState): void;
} {
  const tracker = { initCount: 0, execCount: 0, forcedState: "uninitialized" as BackendLocalState };

  return {
    id,
    get initCount() {
      return tracker.initCount;
    },
    get execCount() {
      return tracker.execCount;
    },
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
  };
}

async function certifyObservationPassive(): Promise<void> {
  console.log("R-4D.2 — Passive observation...");

  assertNoForbiddenObservationProbes("engine/runtime/truth/collectRuntimeTruth.ts");
  assertNoForbiddenObservationProbes("engine/runtime/truth/projectAttestation.ts");
  assertNoForbiddenObservationProbes("engine/runtime/truth/projectUaecHealth.ts");
  assertNoForbiddenObservationProbes("engine/runtime/truth/projectReadiness.ts");
  assertNoForbiddenObservationProbes("engine/runtime/truth/projectCapabilities.ts");
  assertNoForbiddenObservationProbes("engine/uaecHealth.ts");

  const attestation = readSrc("engine/attestation/runtimeAttestation.ts");
  assert(!attestation.includes("loadWasmEngine"), "attestation must not load WASM");
  assert(!attestation.includes("callWasmEngine"), "attestation must not call WASM");
  assert(!attestation.includes("getPyodideRuntime"), "attestation must not touch Pyodide");
  assert(!attestation.includes("resolveEngineArtifacts("), "attestation must not resolve artifacts");
  assert(attestation.includes("collectRuntimeTruth"), "attestation consumes kernel truth");

  const truthProvider = readSrc("context/RuntimeTruthProvider.tsx");
  assert(truthProvider.includes("collectRuntimeTruth"), "TruthProvider uses kernel truth");
  assert(!truthProvider.includes("loadWasmEngine"), "TruthProvider must not load WASM");
  assert(!truthProvider.includes("callWasmEngine"), "TruthProvider must not call WASM");

  console.log("  RUNTIME_OBSERVATION_PASSIVE_OK");
}

async function certifyColdState(): Promise<void> {
  console.log("R-4D.3 — Cold runtime semantics...");

  const registry = new BackendRegistry();
  const calendar = createTrackingBackend("calendar");
  const cosmology = createTrackingBackend("cosmology");
  registry.register(calendar);
  registry.register(cosmology);
  const kernel = new RuntimeKernel(registry);

  const status = kernel.status();
  assert(status.state === "uninitialized", "cold kernel uninitialized");
  assert(status.backends.calendar.state === "uninitialized", "cold calendar uninitialized");
  assert(status.backends.cosmology.state === "uninitialized", "cold cosmology uninitialized");

  const health = await kernel.health();
  assert(health.status === "degraded", "cold health degraded");
  assert(health.backends.calendar.status === "degraded", "cold calendar health degraded");
  assert(health.backends.cosmology.status === "degraded", "cold cosmology health degraded");
  assert(calendar.initCount === 0, "cold health does not init calendar");
  assert(cosmology.initCount === 0, "cold health does not init cosmology");

  await kernel.executeQuery("health");
  assert(calendar.initCount === 0, "synthetic health does not init calendar");
  assert(cosmology.initCount === 0, "synthetic health does not init cosmology");

  console.log("  RUNTIME_COLD_STATE_OK");
}

async function certifyLazyInitSemantics(): Promise<void> {
  console.log("R-4D.4 — Lazy initialization preservation...");

  const registry = new BackendRegistry();
  const calendar = createTrackingBackend("calendar");
  const cosmology = createTrackingBackend("cosmology");
  registry.register(calendar);
  registry.register(cosmology);
  const kernel = new RuntimeKernel(registry);

  assert(kernel.status().backends.calendar.state === "uninitialized", "before execute calendar cold");
  await kernel.health();
  assert(calendar.initCount === 0, "health observation does not initialize");

  await kernel.executeQuery("calendar.now");
  assert(calendar.initCount === 1, "execute initializes calendar");
  assert(calendar.execCount === 1, "execute runs calendar");
  assert(kernel.status().backends.calendar.state === "ready", "after execute calendar ready");
  assert(cosmology.initCount === 0, "calendar execute does not init cosmology");

  const healthAfter = await kernel.health();
  assert(healthAfter.backends.calendar.status === "ok", "health reflects execute transition");

  console.log("  RUNTIME_LAZY_INIT_SEMANTICS_OK");
}

async function certifyBackendSeparation(): Promise<void> {
  console.log("R-4D.5 — Kernel ready vs backend ready...");

  const registry = new BackendRegistry();
  const calendar = createTrackingBackend("calendar");
  const cosmology = createTrackingBackend("cosmology");
  registry.register(calendar);
  registry.register(cosmology);
  const kernel = new RuntimeKernel(registry);

  await kernel.executeQuery("calendar.now");
  const status = kernel.status();
  assert(status.state === "ready", "kernel ready after calendar execute");
  assert(status.backends.calendar.state === "ready", "calendar ready");
  assert(status.backends.cosmology.state === "uninitialized", "cosmology still uninitialized");

  const health = await kernel.health();
  assert(health.status === "degraded", "health degraded when cosmology cold");
  assert(health.backends.calendar.status === "ok", "calendar operational");
  assert(health.backends.cosmology.status === "degraded", "cosmology degraded");

  const caps = projectCapabilities(health);
  assert(caps["calendar.now"] === "ok", "calendar capability ok");
  assert(caps["cosmology.live"] === "unavailable", "cosmology capability unavailable");
  assert(projectEngineReady(status, health) === true, "engine ready with kernel ready + not failed");
  assert(projectOracleExecuting(status, health) === true, "oracle when calendar ok");

  console.log("  RUNTIME_BACKEND_SEPARATION_OK");
}

function certifyAttestationProjection(): void {
  console.log("R-4D.7/9 — Attestation projection...");

  const readyStatus = {
    state: "ready" as const,
    backends: {
      calendar: { id: "calendar" as const, state: "ready" as const },
      cosmology: { id: "cosmology" as const, state: "ready" as const },
    },
  };
  const readyHealth = {
    status: "ok" as const,
    state: "ready" as const,
    backends: {
      calendar: { status: "ok" as const },
      cosmology: { status: "ok" as const },
    },
  };

  const att = projectRuntimeAttestation(readyStatus, readyHealth, { timestamp: "t" });
  assert(att.schema === "orae-runtime-attestation/v1", "schema preserved");
  assert(att.levels.oracle === "pass", "L2 pass when ready + calendar ok");
  assert(att.capabilities["calendar.now"] === "ok", "L3 calendar from health");
  assert(att.capabilities["cosmology.live"] === "ok", "L3 cosmology from health");

  const partialHealth = {
    status: "degraded" as const,
    state: "ready" as const,
    backends: {
      calendar: { status: "ok" as const },
      cosmology: { status: "degraded" as const, detail: "not loaded" },
    },
  };
  const partialAtt = projectRuntimeAttestation(readyStatus, partialHealth, { timestamp: "t" });
  assert(partialAtt.capabilities["cosmology.live"] === "unavailable", "degraded cosmology unavailable");

  const uaec = projectUaecHealth(readyHealth);
  assert(uaec.runtime === "uaec-browser", "UAEC projection vocabulary");
  assert(uaec.diagnostics?.wasm === "loaded", "UAEC wasm from calendar health");

  console.log("  RUNTIME_ATTESTATION_PROJECTION_OK");
}

async function main(): Promise<void> {
  console.log("Runtime observation freeze certification (R-4D)...\n");

  await certifyObservationPassive();
  await certifyColdState();
  await certifyLazyInitSemantics();
  await certifyBackendSeparation();
  certifyAttestationProjection();

  console.log("\nRUNTIME_OBSERVATION_FREEZE_CERTIFICATION_OK");
}

main().catch((error) => {
  console.error("\nRUNTIME_OBSERVATION_FREEZE_CERTIFICATION_FAILED:", error);
  process.exit(1);
});
