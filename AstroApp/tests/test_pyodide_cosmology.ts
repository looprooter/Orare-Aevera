/**
 * Phase 5F — Pyodide CosmologyAPI validation (Node runtime).
 */

import { computeCosmology } from "../../wasm/pyodide_bridge/cosmology_runner";
import { resetPyodideRuntime } from "../../wasm/pyodide_bridge/runtime";
import { EPOCH_ID } from "../../wasm/pyodide_bridge/types";

const CERTIFIED_T = 631_152_000;

function assert(condition: boolean, message: string): void {
  if (!condition) {
    throw new Error(message);
  }
}

export async function test_pyodide_cosmology_compute_state(): Promise<void> {
  await resetPyodideRuntime();
  const result = await computeCosmology(CERTIFIED_T);

  assert("sun" in result, "missing sun");
  assert("moon" in result, "missing moon");
  assert("planets" in result, "missing planets");
  assert(result.epoch === EPOCH_ID, `epoch must be ${EPOCH_ID}`);
}

async function main(): Promise<void> {
  console.log("Pyodide CosmologyAPI compute_state (Phase 5F)...\n");
  await test_pyodide_cosmology_compute_state();
  console.log("\nPYODIDE_COSMOLOGY_OK");
}

main().catch((error) => {
  console.error("\nPyodide cosmology FAILED:", error);
  process.exit(1);
});
