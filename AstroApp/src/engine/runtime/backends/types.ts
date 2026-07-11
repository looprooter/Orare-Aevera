/**
 * Backend registry types — Phase R-3C ownership boundary (R-3B contract subset).
 */

import type { ResolvedRuntimeBundle } from "@/runtime/bootstrap";

export type BackendId = "calendar" | "cosmology";

/** Calendar backend initialization — OBS-3DC1 bundle injection (optional). */
export type BackendInitializeOptions = {
  wasmPath?: string;
  runtimeBundle?: ResolvedRuntimeBundle;
};

export type BackendLocalState = "uninitialized" | "initializing" | "ready" | "failed";

export type BackendHealthStatus = "ok" | "degraded" | "failed";

export type BackendHealth = {
  status: BackendHealthStatus;
  detail?: string;
};

export type BackendStatusSnapshot = {
  id: BackendId;
  state: BackendLocalState;
};

export type BackendExecuteRequest = {
  op: string;
  params: Record<string, unknown>;
  /** Calendar WASM wire override (tests / parity). */
  wasmPath?: string;
};

/** Minimal backend adapter — R-3C lifecycle extended in R-3E. */
export interface BackendAdapter {
  readonly id: BackendId;
  initialize(options?: BackendInitializeOptions): Promise<void>;
  execute(request: BackendExecuteRequest): Promise<string>;
  health(): Promise<BackendHealth>;
  status(): BackendStatusSnapshot;
  shutdown(): Promise<void>;
  resetForTests?(): void | Promise<void>;
}
