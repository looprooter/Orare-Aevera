/**
 * Cosmology substrate interface — backend boundary (OBS-1B / OBS-2).
 *
 * Cosmology Backend depends on this contract only, not on Pyodide internals.
 */

export type SubstrateLocalState = "uninitialized" | "initializing" | "ready" | "failed";

export type SubstrateHealth = {
  status: "ok" | "degraded" | "failed";
  detail?: string;
};

export type SubstrateStatusSnapshot = {
  id: "pyodide";
  state: SubstrateLocalState;
};

export type SubstrateInitializeOptions = {
  runtimePackage?: import("../runtimePackage").PyodideRuntimePackage;
  /** OBS-3DD — false in certified runtime. */
  allowArtifactDiscovery?: boolean;
};

export interface CosmologySubstrate {
  readonly id: "pyodide";

  /** Acquire engine and mount COSMOLOGY; idempotent. */
  initialize(options?: SubstrateInitializeOptions): Promise<void>;

  /** Run a cosmology contract operation; returns JSON envelope string. */
  execute(op: string, params?: Record<string, unknown>): Promise<string>;

  /** Report substrate operational state. */
  health(): Promise<SubstrateHealth>;

  /** Report structural lifecycle state. */
  status(): SubstrateStatusSnapshot;

  /** Release cached interpreter state. */
  shutdown(): Promise<void>;

  /** Test hook — reset between cases. */
  resetForTests(): Promise<void>;
}
