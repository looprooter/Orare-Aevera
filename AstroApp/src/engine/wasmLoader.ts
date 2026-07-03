/**
 * WASM engine loader — Active Runtime Transport (Crystallization Core).
 *
 * Chain: runtimeEntry → wasmMobileRuntime → wasmLoader → resolveEngineArtifacts
 *   → artifactPolicy → wasmEngineCore
 */

import {
  getCachedEngineArtifacts,
  resolveEngineArtifacts,
  resetEngineArtifactsCacheForTests,
  type WasmManifest,
} from "@/engine/resolveEngineArtifacts";
import {
  executeWasmQuery,
  instantiateWasmEngine,
  type WasmEngineInstance,
} from "@/engine/wasmEngineCore";

export { WASM_INPUT_OFFSET } from "@/engine/wasmEngineCore";
export type { WasmEngineInstance } from "@/engine/wasmEngineCore";
export {
  getCachedEngineArtifacts,
  resolveEngineArtifacts,
  resetEngineArtifactsCacheForTests,
} from "@/engine/resolveEngineArtifacts";

let cachedInstance: WasmEngineInstance | null = null;

export async function loadWasmEngine(options?: {
  wasmPath?: string;
}): Promise<WasmEngineInstance> {
  if (cachedInstance && !options?.wasmPath) {
    return cachedInstance;
  }

  const { engineWasm } = await resolveEngineArtifacts(options);
  const instance = await instantiateWasmEngine(engineWasm);
  if (!options?.wasmPath) {
    cachedInstance = instance;
  }
  return instance;
}

export async function callWasmEngine(
  input: string,
  options?: { wasmPath?: string },
): Promise<string> {
  const instance = await loadWasmEngine(options);
  return executeWasmQuery(instance, input);
}

export function resetWasmEngineCacheForTests(): void {
  cachedInstance = null;
  resetEngineArtifactsCacheForTests();
}

export function getWasmManifest(): WasmManifest | null {
  return getCachedEngineArtifacts()?.wasmManifest ?? null;
}
