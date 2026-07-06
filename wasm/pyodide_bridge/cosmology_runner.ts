/**
 * Pyodide-backed COSMOLOGY execution — sole production scientific path (Phase 5F).
 */

import { getPyodideRuntime } from "./runtime";
import {
  ENGINE_CONTRACT_VERSION,
  ENGINE_IMPLEMENTATION_VERSION,
  type CosmicState,
  type PyodideInterface,
} from "./types";

function normalizeCosmologyOp(op: string): string {
  if (op === "state.query") {
    return "cosmology.state";
  }
  return op;
}

function buildMetadata(operation: string): Record<string, unknown> {
  return {
    engine_contract_version: ENGINE_CONTRACT_VERSION,
    engine_version: ENGINE_IMPLEMENTATION_VERSION,
    deterministic_flag: true,
    cosmology_runtime: "pyodide",
    operation,
  };
}

function successEnvelope(operation: string, result: unknown): string {
  return JSON.stringify({
    status: "ok",
    result,
    metadata: buildMetadata(operation),
    ok: true,
  });
}

function errorEnvelope(operation: string, message: string): string {
  return JSON.stringify({
    status: "error",
    result: {},
    metadata: buildMetadata(operation),
    ok: false,
    error: message,
  });
}

async function callPython(
  pyodide: PyodideInterface,
  fn: string,
  args: unknown[],
): Promise<CosmicState> {
  pyodide.globals.set("_bridge_args", args);
  const raw = await pyodide.runPythonAsync(`
import json
_result = ${fn}(*_bridge_args)
json.dumps(_result)
`);
  return JSON.parse(String(raw)) as CosmicState;
}

/** Raw compute_state(t) — CosmologyAPI.compute. */
export async function computeCosmology(t: number): Promise<CosmicState> {
  const pyodide = await getPyodideRuntime();
  return callPython(pyodide, "cosmology_compute", [t]);
}

/** Contract envelope for cosmology.* operations. */
export async function queryCosmologyEnvelope(
  op: string,
  params: Record<string, unknown> = {},
): Promise<string> {
  const operation = normalizeCosmologyOp(op);
  try {
    const pyodide = await getPyodideRuntime();
    const t = params.t === undefined || params.t === null ? null : Number(params.t);

    switch (operation) {
      case "cosmology.state":
        return successEnvelope(operation, await callPython(pyodide, "cosmology_compute", [t]));
      case "cosmology.live":
        return successEnvelope(
          operation,
          await callPython(pyodide, "cosmology_live", [
            t,
            Boolean(params.include_direct),
            Boolean(params.include_derived),
          ]),
        );
      case "cosmology.metadata.fields":
        return successEnvelope(operation, await callPython(pyodide, "cosmology_field_metadata", []));
      default:
        return errorEnvelope(operation, `unsupported cosmology op: ${operation}`);
    }
  } catch (error) {
    const message = error instanceof Error ? error.message : String(error);
    return errorEnvelope(operation, message);
  }
}
