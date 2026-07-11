/**
 * Cosmology backend adapter — Pyodide ownership boundary (Phase R-3C / OBS-2).
 *
 * Registry identity for Cosmology execution; substrate is the only implementation contact.
 */

import {
  buildPyodideRuntimePackage,
} from "../../../../../wasm/pyodide_bridge/runtimePackage";
import {
  getCosmologySubstrate,
  getInjectedCosmologyRuntimePackageForTests,
  resetCosmologySubstrateForTests,
} from "../../../../../wasm/pyodide_bridge/substrate";
import type { SubstrateInitializeOptions } from "../../../../../wasm/pyodide_bridge/substrate/interface";
import type { ResolvedRuntimeBundle } from "@/runtime/bootstrap";
import {
  allowsArtifactDiscovery,
  assertCertifiedRuntimeBundle,
  getRuntimeExecutionPolicy,
} from "@/runtime/bootstrap/RuntimeExecutionPolicy";

import type {
  BackendAdapter,
  BackendExecuteRequest,
  BackendHealth,
  BackendInitializeOptions,
  BackendLocalState,
  BackendStatusSnapshot,
} from "./types";

let localState: BackendLocalState = "uninitialized";
let injectedRuntimeBundle: ResolvedRuntimeBundle | null = null;

function syncLocalStateFromSubstrate(): void {
  const substrateState = getCosmologySubstrate().status().state;
  if (substrateState === "ready") {
    localState = "ready";
  } else if (substrateState === "failed") {
    localState = "failed";
  } else if (substrateState === "initializing") {
    localState = "initializing";
  }
}

function statusSnapshot(): BackendStatusSnapshot {
  syncLocalStateFromSubstrate();
  return { id: "cosmology", state: localState };
}

function resolveSubstrateInitOptions(options?: BackendInitializeOptions): SubstrateInitializeOptions {
  const bundle = options?.runtimeBundle ?? injectedRuntimeBundle ?? undefined;
  const allowArtifactDiscovery = allowsArtifactDiscovery(getRuntimeExecutionPolicy());

  assertCertifiedRuntimeBundle(bundle);

  if (!bundle) {
    return { allowArtifactDiscovery };
  }

  return {
    runtimePackage: buildPyodideRuntimePackage(bundle.engines.cosmology),
    allowArtifactDiscovery,
  };
}

export const cosmologyBackend: BackendAdapter = {
  id: "cosmology",

  async initialize(options?: BackendInitializeOptions): Promise<void> {
    if (options?.runtimeBundle) {
      injectedRuntimeBundle = options.runtimeBundle;
    }

    if (localState === "ready" && !options?.runtimeBundle) {
      return;
    }

    localState = "initializing";
    try {
      await getCosmologySubstrate().initialize(resolveSubstrateInitOptions(options));
      localState = "ready";
    } catch (error) {
      localState = "failed";
      throw error;
    }
  },

  async execute(request: BackendExecuteRequest): Promise<string> {
    return getCosmologySubstrate().execute(request.op, request.params);
  },

  async health(): Promise<BackendHealth> {
    return getCosmologySubstrate().health();
  },

  status(): BackendStatusSnapshot {
    return statusSnapshot();
  },

  async shutdown(): Promise<void> {
    await getCosmologySubstrate().shutdown();
    injectedRuntimeBundle = null;
    localState = "uninitialized";
  },

  async resetForTests(): Promise<void> {
    await resetCosmologySubstrateForTests();
    injectedRuntimeBundle = null;
    localState = "uninitialized";
  },
};

export async function resetCosmologyBackendForTests(): Promise<void> {
  await cosmologyBackend.resetForTests?.();
}

/** Test-only visibility for OBS-3DC2 bundle injection. */
export function getInjectedCosmologyRuntimeBundleForTests(): ResolvedRuntimeBundle | null {
  return injectedRuntimeBundle;
}

export { getInjectedCosmologyRuntimePackageForTests };
