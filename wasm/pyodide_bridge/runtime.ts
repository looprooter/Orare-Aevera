/**
 * Pyodide runtime bootstrap — OBS-2 compat re-exports.
 *
 * New code should use getCosmologySubstrate() from ./substrate.
 */

export {
  getCosmologySubstrate,
  isCosmologySubstrateReady as isCosmologyRuntimeReady,
  resetCosmologySubstrateForTests as resetPyodideRuntime,
} from "./substrate";

import { getCosmologySubstrate } from "./substrate";
import type { PyodideInterface } from "./types";

/** @deprecated Prefer getCosmologySubstrate().initialize() */
export async function getPyodideRuntime(): Promise<PyodideInterface> {
  const substrate = getCosmologySubstrate();
  await substrate.initialize();
  throw new Error(
    "getPyodideRuntime() no longer exposes Pyodide internals; use getCosmologySubstrate()",
  );
}
