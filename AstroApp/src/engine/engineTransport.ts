/**
 * Unified engine transport — calendar via WASM, cosmology via Pyodide (Phase 5F).
 *
 * WASM = transport + calendar artifact replay only.
 * Pyodide = sole COSMOLOGY execution environment.
 */

import { callWasmEngine } from "@/engine/wasmLoader";
import { queryCosmologyEnvelope } from "../../../wasm/pyodide_bridge/cosmology_runner";
import {
  ENGINE_CONTRACT_VERSION,
  ENGINE_IMPLEMENTATION_VERSION,
} from "../../../wasm/pyodide_bridge/types";

export function isCosmologyOp(op: string): boolean {
  return op.startsWith("cosmology") || op === "state.query";
}

export function isCalendarOp(op: string): boolean {
  return op.startsWith("calendar") || op === "validation.snapshot";
}

function transportHealthEnvelope(): string {
  return JSON.stringify({
    status: "ok",
    result: {
      status: "ok",
      version: ENGINE_IMPLEMENTATION_VERSION,
      runtime: "wasm",
      engine_contract_version: ENGINE_CONTRACT_VERSION,
      cosmology_runtime: "pyodide",
      calendar_runtime: "wasm",
    },
    metadata: {
      engine_contract_version: ENGINE_CONTRACT_VERSION,
      engine_version: ENGINE_IMPLEMENTATION_VERSION,
      deterministic_flag: true,
    },
    ok: true,
  });
}

/** Route contract op to WASM (calendar) or Pyodide (cosmology). */
export async function resolveEngineQuery(
  op: string,
  params: Record<string, unknown> = {},
): Promise<string> {
  if (op === "health") {
    return transportHealthEnvelope();
  }
  if (isCosmologyOp(op)) {
    return queryCosmologyEnvelope(op, params);
  }
  return callWasmEngine(JSON.stringify({ op, params }));
}
