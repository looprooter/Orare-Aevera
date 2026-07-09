/**
 * Readiness projections — Phase R-4C (frozen R-4B rules).
 */

import type { RuntimeHealth, RuntimeStatus } from "@/engine/runtime/kernel/RuntimeStatus";

/** Kernel-derived oracle readiness (replaces attestation L2 derivation). */
export function projectOracleExecuting(
  status: RuntimeStatus,
  health: RuntimeHealth,
): boolean {
  return (
    status.state === "ready" && health.backends.calendar.status !== "failed"
  );
}

/** Kernel-derived UI engine readiness (nullable only at call site before observation). */
export function projectEngineReady(
  status: RuntimeStatus,
  health: RuntimeHealth,
): boolean {
  return status.state === "ready" && health.status !== "failed";
}
