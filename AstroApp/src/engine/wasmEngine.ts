/**
 * Thin WASM transport bridge — serializes { op, params } to engine.wasm.
 */

import {
  calendarCallWasmEngine,
} from "@/engine/runtime/backends/calendarBackend";

export { ENGINE_CONTRACT_VERSION, isContractCompatible } from "@/engine/wasmEngineVersion";

export type ResolveWasmEngineOptions = {
  wasmPath?: string;
};

/** Pass contract op + params to WASM transport; engine owns validation and execution. */
export async function resolveWasmEngine(
  op: string,
  params: Record<string, unknown> = {},
  options?: ResolveWasmEngineOptions,
): Promise<string> {
  return calendarCallWasmEngine(JSON.stringify({ op, params }), options);
}

export function isWasmEngineDebugEnabled(): boolean {
  return process.env.EXPO_PUBLIC_WASM_ENGINE_DEBUG === "1";
}

export function debugLogWasmEngineResolve(
  op: string,
  params: Record<string, unknown>,
  outcome?: {
    status: "ok" | "error";
    golden_key_hit?: boolean;
    error_details?: Record<string, unknown>;
  },
): void {
  if (!isWasmEngineDebugEnabled()) {
    return;
  }
  console.info("[wasm-engine] resolve", {
    op,
    params,
    engine_contract_version: "v1",
    ...(outcome ?? {}),
  });
}
