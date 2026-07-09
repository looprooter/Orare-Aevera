/**
 * Runtime kernel status and health snapshots — Phase R-3E.
 */

import type { BackendHealth, BackendStatusSnapshot } from "@/engine/runtime/backends/types";

import type { RuntimeState } from "./RuntimeState";

export type RuntimeHealthStatus = "ok" | "degraded" | "failed";

export type RuntimeHealth = {
  status: RuntimeHealthStatus;
  state: RuntimeState;
  detail?: string;
  backends: {
    calendar: BackendHealth;
    cosmology: BackendHealth;
  };
};

export type RuntimeStatus = {
  state: RuntimeState;
  initializedAt?: number;
  lastError?: string;
  backends: {
    calendar: BackendStatusSnapshot;
    cosmology: BackendStatusSnapshot;
  };
};
