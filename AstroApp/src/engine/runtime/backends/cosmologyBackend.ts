/**
 * Cosmology backend adapter — Pyodide ownership boundary (Phase R-3C).
 *
 * Registry identity for Cosmology execution; implementation remains in pyodide_bridge.
 */

import { queryCosmologyEnvelope } from "../../../../../wasm/pyodide_bridge/cosmology_runner";
import {
  getPyodideRuntime,
  isCosmologyRuntimeReady,
  resetPyodideRuntime,
} from "../../../../../wasm/pyodide_bridge/runtime";

import type {
  BackendAdapter,
  BackendExecuteRequest,
  BackendHealth,
  BackendLocalState,
  BackendStatusSnapshot,
} from "./types";

let localState: BackendLocalState = "uninitialized";

function statusSnapshot(): BackendStatusSnapshot {
  if (localState === "uninitialized" && isCosmologyRuntimeReady()) {
    localState = "ready";
  }
  return { id: "cosmology", state: localState };
}

export const cosmologyBackend: BackendAdapter = {
  id: "cosmology",

  async initialize(): Promise<void> {
    if (localState === "ready" && isCosmologyRuntimeReady()) {
      return;
    }
    localState = "initializing";
    try {
      await getPyodideRuntime();
      localState = "ready";
    } catch (error) {
      localState = "failed";
      throw error;
    }
  },

  async execute(request: BackendExecuteRequest): Promise<string> {
    return queryCosmologyEnvelope(request.op, request.params);
  },

  async health(): Promise<BackendHealth> {
    if (isCosmologyRuntimeReady()) {
      return { status: "ok" };
    }
    if (localState === "failed") {
      return { status: "failed", detail: "Pyodide initialization failed" };
    }
    return { status: "degraded", detail: "Cosmology runtime not loaded" };
  },

  status(): BackendStatusSnapshot {
    return statusSnapshot();
  },

  async shutdown(): Promise<void> {
    await resetPyodideRuntime();
    localState = "uninitialized";
  },

  async resetForTests(): Promise<void> {
    await resetPyodideRuntime();
    localState = "uninitialized";
  },
};

export async function resetCosmologyBackendForTests(): Promise<void> {
  await cosmologyBackend.resetForTests?.();
}
