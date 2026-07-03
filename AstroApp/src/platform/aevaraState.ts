/**
 * Bundled integrity diagnostics — reads artifact policy state (no resolver coupling).
 *
 * Prefer @/engine/aevaraState for types and @/engine/state/getAevaraState for access.
 */

import { getArtifactPolicyIssues } from "@/engine/policy/artifactPolicy";

export type { AevaraState } from "@/engine/aevaraState";
export { getAevaraState, getAevaraStateSync } from "@/engine/state/getAevaraState";

export const AEAVARAN_LOCK_ERROR = "AEAVARAN_LOCK_STATE";

export type AevaranLockStatus = {
  ok: boolean;
  warnings: string[];
};

/** Non-blocking lock summary derived from artifact policy WARN issues. */
export function checkAevaranLockState(): AevaranLockStatus {
  const warnings = getArtifactPolicyIssues("WARN")
    .filter((issue) => issue.module === "STATE" || issue.module === "MANIFEST")
    .map((issue) => issue.message);
  return { ok: warnings.length === 0, warnings };
}

/** No-op — policy layer logs issues at record time. Kept for call-site compatibility. */
export function verifyAevaranLockState(): void {
  checkAevaranLockState();
}

/** Test hook — reset handled via resetArtifactPolicyForTests in resolver reset. */
export function resetAevaranLockVerificationForTests(): void {
  // Policy reset is centralized in resetEngineArtifactsCacheForTests.
}
