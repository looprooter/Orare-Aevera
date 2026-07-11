/**
 * Pyodide cosmology substrate — sole production scientific execution path (OBS-2).
 */

import { mountCosmologySource } from "../mount/mountCosmology";
import { assertRuntimePackageOrDiscovery } from "../artifactDiscovery";
import { loadPyodideInstance } from "../platform/loadPyodide";
import type { PyodideRuntimePackage } from "../runtimePackage";
import {
  ENGINE_CONTRACT_VERSION,
  ENGINE_IMPLEMENTATION_VERSION,
  type CosmicState,
  type PyodideInterface,
} from "../types";

import type {
  CosmologySubstrate,
  SubstrateHealth,
  SubstrateInitializeOptions,
  SubstrateLocalState,
  SubstrateStatusSnapshot,
} from "./interface";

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

class PyodideSubstrate implements CosmologySubstrate {
  readonly id = "pyodide" as const;

  private state: SubstrateLocalState = "uninitialized";
  private pyodide: PyodideInterface | null = null;
  private initPromise: Promise<void> | null = null;
  private runtimePackage: PyodideRuntimePackage | null = null;
  private allowArtifactDiscovery = true;

  status(): SubstrateStatusSnapshot {
    return { id: "pyodide", state: this.state };
  }

  async health(): Promise<SubstrateHealth> {
    if (this.state === "ready" && this.pyodide) {
      return { status: "ok" };
    }
    if (this.state === "failed") {
      return { status: "failed", detail: "Pyodide initialization failed" };
    }
    return { status: "degraded", detail: "Cosmology runtime not loaded" };
  }

  async initialize(options?: SubstrateInitializeOptions): Promise<void> {
    if (options?.runtimePackage) {
      this.runtimePackage = options.runtimePackage;
      injectedRuntimePackage = options.runtimePackage;
    } else if (injectedRuntimePackage) {
      this.runtimePackage = injectedRuntimePackage;
    }
    if (options?.allowArtifactDiscovery !== undefined) {
      this.allowArtifactDiscovery = options.allowArtifactDiscovery;
      injectedAllowArtifactDiscovery = options.allowArtifactDiscovery;
    } else if (injectedAllowArtifactDiscovery !== null) {
      this.allowArtifactDiscovery = injectedAllowArtifactDiscovery;
    }

    assertRuntimePackageOrDiscovery(this.runtimePackage, this.allowArtifactDiscovery);

    if (this.state === "ready" && this.pyodide) {
      return;
    }
    if (this.initPromise) {
      return this.initPromise;
    }

    this.state = "initializing";
    this.initPromise = this.doInitialize().finally(() => {
      this.initPromise = null;
    });
    return this.initPromise;
  }

  private async doInitialize(): Promise<void> {
    try {
      const discoveryFlag = this.allowArtifactDiscovery;
      const loadOptions = this.runtimePackage
        ? { runtimePackage: this.runtimePackage, allowArtifactDiscovery: discoveryFlag }
        : { allowArtifactDiscovery: discoveryFlag };
      const mountOptions = this.runtimePackage
        ? { runtimePackage: this.runtimePackage, allowArtifactDiscovery: discoveryFlag }
        : { allowArtifactDiscovery: discoveryFlag };
      const pyodide = await loadPyodideInstance(loadOptions);
      await mountCosmologySource(pyodide, mountOptions);
      this.pyodide = pyodide;
      this.state = "ready";
    } catch (error) {
      this.pyodide = null;
      this.state = "failed";
      throw error;
    }
  }

  async execute(op: string, params: Record<string, unknown> = {}): Promise<string> {
    const operation = normalizeCosmologyOp(op);
    try {
      await this.initialize();
      if (!this.pyodide) {
        return errorEnvelope(operation, "Pyodide substrate not initialized");
      }

      const pyodide = this.pyodide;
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

  async shutdown(): Promise<void> {
    this.pyodide = null;
    this.state = "uninitialized";
  }

  async resetForTests(): Promise<void> {
    await this.shutdown();
    this.runtimePackage = null;
    this.allowArtifactDiscovery = true;
  }
}

let substrateSingleton: PyodideSubstrate | null = null;
let injectedRuntimePackage: PyodideRuntimePackage | null = null;
let injectedAllowArtifactDiscovery: boolean | null = null;

/** Return the shared Pyodide cosmology substrate (single interpreter ownership). */
export function getCosmologySubstrate(): CosmologySubstrate {
  if (!substrateSingleton) {
    substrateSingleton = new PyodideSubstrate();
  }
  return substrateSingleton;
}

export function isCosmologySubstrateReady(): boolean {
  return substrateSingleton?.status().state === "ready";
}

/** Test hook — reset singleton between cases. */
export async function resetCosmologySubstrateForTests(): Promise<void> {
  if (substrateSingleton) {
    await substrateSingleton.resetForTests();
  }
  substrateSingleton = null;
  injectedRuntimePackage = null;
  injectedAllowArtifactDiscovery = null;
}

/** Test-only visibility for OBS-3DC2 bundle injection. */
export function getInjectedCosmologyRuntimePackageForTests(): PyodideRuntimePackage | null {
  return injectedRuntimePackage;
}
