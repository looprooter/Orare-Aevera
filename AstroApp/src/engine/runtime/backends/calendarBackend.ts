/**

 * Calendar backend adapter — WASM ownership boundary (Phase R-3C).

 *

 * Owns the WASM engine instance cache previously held by wasmLoader.ts.

 */



import {
  resetEngineArtifactsCacheForTests,
  resolveEngineArtifacts,
  type ResolveEngineArtifactsOptions,
} from "@/engine/resolveEngineArtifacts";

import {

  executeWasmQuery,

  instantiateWasmEngine,

  type WasmEngineInstance,

} from "@/engine/wasmEngineCore";

import type { ResolvedRuntimeBundle } from "@/runtime/bootstrap";
import {
  allowsArtifactDiscovery,
  assertCertifiedRuntimeBundle,
  getRuntimeExecutionPolicy,
} from "@/runtime/bootstrap/RuntimeExecutionPolicy";



import type {

  BackendAdapter,

  BackendExecuteRequest,

  BackendHealth,

  BackendInitializeOptions,

  BackendLocalState,

  BackendStatusSnapshot,

} from "./types";



let cachedInstance: WasmEngineInstance | null = null;

let localState: BackendLocalState = "uninitialized";

let injectedRuntimeBundle: ResolvedRuntimeBundle | null = null;



function resolveLoadOptions(options?: BackendInitializeOptions): ResolveEngineArtifactsOptions | undefined {
  const runtimeBundle = options?.runtimeBundle ?? injectedRuntimeBundle ?? undefined;
  const allowArtifactDiscovery = allowsArtifactDiscovery(getRuntimeExecutionPolicy());

  assertCertifiedRuntimeBundle(runtimeBundle, { wasmPath: options?.wasmPath });

  if (!options?.wasmPath && !runtimeBundle) {
    return { allowArtifactDiscovery };
  }

  return {
    wasmPath: options?.wasmPath,
    runtimeBundle: runtimeBundle ?? undefined,
    allowArtifactDiscovery,
  };
}



async function loadWasmInstance(options?: BackendInitializeOptions): Promise<WasmEngineInstance> {

  if (cachedInstance && !options?.wasmPath) {

    localState = "ready";

    return cachedInstance;

  }



  const prior = localState;

  localState = "initializing";

  try {

    const resolveOptions = resolveLoadOptions(options);

    const { engineWasm } = await resolveEngineArtifacts(resolveOptions);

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



  async initialize(options?: BackendInitializeOptions): Promise<void> {

    if (options?.runtimeBundle) {

      injectedRuntimeBundle = options.runtimeBundle;

    }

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

    injectedRuntimeBundle = null;

    localState = "uninitialized";

  },



  resetForTests(): void {

    cachedInstance = null;

    injectedRuntimeBundle = null;

    localState = "uninitialized";

    resetEngineArtifactsCacheForTests();

  },

};



/** wasmLoader compatibility — delegates to calendar backend ownership. */

export async function calendarLoadWasmEngine(

  options?: BackendInitializeOptions,

): Promise<WasmEngineInstance> {

  return loadWasmInstance(options);

}



export async function calendarCallWasmEngine(

  input: string,

  options?: BackendInitializeOptions,

): Promise<string> {

  const instance = await loadWasmInstance(options);

  return executeWasmQuery(instance, input);

}



export function resetCalendarBackendForTests(): void {

  calendarBackend.resetForTests?.();

}



/** Test-only visibility for OBS-3DC1 bundle injection. */

export function getInjectedCalendarRuntimeBundleForTests(): ResolvedRuntimeBundle | null {

  return injectedRuntimeBundle;

}


