/**
 * Contract health envelope projection — Phase R-4C (frozen R-4B).
 *
 * Observation vocabulary for Engine Contract health shape; does not execute health op.
 */

import {
  ENGINE_CONTRACT_VERSION,
  ENGINE_IMPLEMENTATION_VERSION,
} from "../../../../../wasm/pyodide_bridge/types";
import type { RuntimeHealth } from "@/engine/runtime/kernel/RuntimeStatus";

/** Project transport health envelope JSON from RuntimeHealth (synthetic route vocabulary). */
export function projectContractHealthEnvelope(health: RuntimeHealth): string {
  const operational = health.status !== "failed";
  return JSON.stringify({
    status: operational ? "ok" : "error",
    result: {
      status: operational ? "ok" : "error",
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
    ok: operational,
  });
}
