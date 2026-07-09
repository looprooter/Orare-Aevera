/**
 * Calendar backend adapter — WASM ownership boundary (Phase R-3C).
 *
 * Owns the WASM engine instance cache previously held by wasmLoader.ts.
 */

import {
  resetEngineArtifactsCacheForTests,
  resolveEngineArtifacts,
} from "@/engine/resolveEngineArtifacts";
import {
  executeWasmQuery,
  instantiateWasmEngine,
  type WasmEngineInstance,
} from "@/engine/wasmEngineCore";

import type {
  BackendAdapter,
  BackendExecuteRequest,
  BackendHealth,
  BackendLocalState,
  BackendStatusSnapshot,
} from "./types";

let cachedInstance: WasmEngineInstance | null = null;
let localState: BackendLocalState = "uninitialized";

async function loadWasmInstance(options?: { wasmPath?: string }): Promise<WasmEngineInstance> {
  if (cachedInstance && !options?.wasmPath) {
    localState = "ready";
    return cachedInstance;
  }

  const prior = localState;
  localState = "initializing";
  try {
    const { engineWasm } = await resolveEngineArtifacts(options);
    const instance = await instantiateWasmEngine(engineWasm);
    if (!options?.wasmPath) {
      cachedInstance = instance;
    }
    localState = "ready";
    return instance;
  } catch (error) {
    localState = prior === "ready" && cachedInstance ? "ready" : "failed";
    throw error;
  }
}

function statusSnapshot(): BackendStatusSnapshot {
  return { id: "calendar", state: localState };
}

export const calendarBackend: BackendAdapter = {
  id: "calendar",

  async initialize(options?: { wasmPath?: string }): Promise<void> {
    await loadWasmInstance(options);
  },

  async execute(request: BackendExecuteRequest): Promise<string> {
    const instance = await loadWasmInstance(
      request.wasmPath ? { wasmPath: request.wasmPath } : undefined,
    );
    const wire = JSON.stringify({ op: request.op, params: request.params });
    return executeWasmQuery(instance, wire);
  },

  async health(): Promise<BackendHealth> {
    if (!cachedInstance) {
      return { status: "degraded", detail: "WASM engine not loaded" };
    }
    const exportsReady =
      typeof cachedInstance.engineQuery === "function" &&
      typeof cachedInstance.engineQueryOutputPtr === "function" &&
      cachedInstance.memory instanceof WebAssembly.Memory;
    if (!exportsReady) {
      return { status: "failed", detail: "WASM exports incomplete" };
    }
    return { status: "ok" };
  },

  status(): BackendStatusSnapshot {
    return statusSnapshot();
  },

  async shutdown(): Promise<void> {
    cachedInstance = null;
    localState = "uninitialized";
  },

  resetForTests(): void {
    cachedInstance = null;
    localState = "uninitialized";
    resetEngineArtifactsCacheForTests();
  },
};

/** wasmLoader compatibility — delegates to calendar backend ownership. */
export async function calendarLoadWasmEngine(options?: {
  wasmPath?: string;
}): Promise<WasmEngineInstance> {
  return loadWasmInstance(options);
}

export async function calendarCallWasmEngine(
  input: string,
  options?: { wasmPath?: string },
): Promise<string> {
  const instance = await loadWasmInstance(options);
  return executeWasmQuery(instance, input);
}

export function resetCalendarBackendForTests(): void {
  calendarBackend.resetForTests?.();
}
