/**
 * @deprecated OBS-2 — re-exports canonical substrate singleton (no parallel bootstrap).
 */
export {
  getCosmologySubstrate as getPyodideRuntime,
  isCosmologySubstrateReady as isCosmologyRuntimeReady,
  resetCosmologySubstrateForTests as resetPyodideRuntime,
} from "../../../pyodide_bridge/substrate";
