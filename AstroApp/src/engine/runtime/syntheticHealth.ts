/**
 * Synthetic transport health envelope — shared by kernel (R-3E).
 */

import {
  ENGINE_CONTRACT_VERSION,
  ENGINE_IMPLEMENTATION_VERSION,
} from "../../../../wasm/pyodide_bridge/types";

/** Deterministic health envelope for the synthetic `health` route (no backend execute). */
export function transportHealthEnvelope(): string {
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
