/**
 * UAEC browser health projection — Phase R-4C (frozen R-4B).
 */

import { getArtifactPolicyState } from "@/engine/policy/artifactPolicy";
import type { HealthResponse } from "@/engine/types";
import type { RuntimeHealth } from "@/engine/runtime/kernel/RuntimeStatus";

function wasmDiagnostic(health: RuntimeHealth): string {
  const calendar = health.backends.calendar.status;
  if (calendar === "ok") {
    return "loaded";
  }
  if (calendar === "failed") {
    return "failed";
  }
  return "not_loaded";
}

/** Project Engine Contract HealthResponse for UAEC browser shells from RuntimeHealth. */
export function projectUaecHealth(health: RuntimeHealth): HealthResponse {
  const { mode } = getArtifactPolicyState();
  const calendarOk = health.backends.calendar.status === "ok";

  return {
    status: health.status === "failed" ? "error" : "ok",
    mode: "wasm",
    runtime: "uaec-browser",
    engine: calendarOk ? "active" : "inactive",
    host_dependency: "none",
    diagnostics: {
      wasm: wasmDiagnostic(health),
      artifact_policy: mode,
      engine_bridge: "not_required",
    },
  };
}
