/**
 * Aevara Runtime Gate Simulation — Phase 4 Step 3 (prediction only).
 *
 * Models what enforcement would decide without executing any gate.
 * Consumes CertificationStatus only — no attestation, policy re-evaluation, or WASM.
 */

import type { TargetEnvironment } from "./aevaraCertificationPolicy";
import type { CertificationStatus } from "./aevaraCertificationConsumer";

export type GateDecision = "ALLOW" | "ALLOW_WITH_WARNINGS" | "BLOCK_ELIGIBLE";

export type RuntimeGateEvaluation = {
  target: TargetEnvironment;
  certified: boolean;
  decision: GateDecision;
  missing: string[];
  explanation: string;
  futureBehavior: string;
};

export type GatePreview = Pick<
  RuntimeGateEvaluation,
  "decision" | "explanation" | "futureBehavior"
>;

function isReleaseBlockingMissing(
  status: CertificationStatus,
  item: string,
): boolean {
  if (item.startsWith("L0_ARTIFACT") || item.startsWith("L1_RUNTIME")) {
    return true;
  }
  if (item.startsWith("L2_ORACLE")) {
    return true;
  }
  if (item.startsWith("C-A:")) {
    return true;
  }
  if (status.target === "node" && item.startsWith("C-B:")) {
    return true;
  }
  return false;
}

function hasReleaseBlockingGaps(status: CertificationStatus): boolean {
  if (status.levelStatus.artifact === "fail") {
    return true;
  }
  if (status.levelStatus.runtime === "fail") {
    return true;
  }
  if (status.levelStatus.oracle === "fail") {
    return true;
  }
  if (status.capabilityStatus["C-A"] !== "ok") {
    return true;
  }
  if (status.target === "node" && status.capabilityStatus["C-B"] !== "ok") {
    return true;
  }
  return status.missing.some((item) => isReleaseBlockingMissing(status, item));
}

function futureBehaviorFor(decision: GateDecision): string {
  switch (decision) {
    case "ALLOW":
      return "Would pass release enforcement.";
    case "ALLOW_WITH_WARNINGS":
      return "Would allow startup with warnings in future enforcement mode.";
    case "BLOCK_ELIGIBLE":
      return "Would fail release enforcement.";
  }
}

function buildExplanation(
  status: CertificationStatus,
  decision: GateDecision,
): string {
  if (decision === "ALLOW") {
    return "All certification requirements satisfied for this target.";
  }
  if (status.levelStatus.artifact === "fail") {
    return "Artifact integrity or presence not verified.";
  }
  if (status.levelStatus.runtime === "fail") {
    return "Runtime initialization proof unavailable.";
  }
  if (status.levelStatus.oracle === "fail") {
    return "Oracle execution proof unavailable.";
  }
  if (status.capabilityStatus["C-A"] !== "ok") {
    return "Required C-A capability tier not satisfied.";
  }
  if (status.target === "node" && status.capabilityStatus["C-B"] !== "ok") {
    return "Required C-B host capability tier not satisfied.";
  }
  if (decision === "ALLOW_WITH_WARNINGS") {
    return "Certification incomplete; remaining gaps are development-tolerable.";
  }
  return "Certification requirements not met.";
}

/** Pure simulation — predicts enforcement outcome from existing certification status. */
export function evaluateRuntimeGate(
  target: TargetEnvironment,
  certificationStatus: CertificationStatus,
): RuntimeGateEvaluation {
  const missing = [...certificationStatus.missing];
  const certified = certificationStatus.certified;

  let decision: GateDecision;
  if (certified) {
    decision = "ALLOW";
  } else if (hasReleaseBlockingGaps(certificationStatus)) {
    decision = "BLOCK_ELIGIBLE";
  } else if (missing.length > 0) {
    decision = "ALLOW_WITH_WARNINGS";
  } else {
    decision = "ALLOW_WITH_WARNINGS";
  }

  return {
    target,
    certified,
    decision,
    missing,
    explanation: buildExplanation(certificationStatus, decision),
    futureBehavior: futureBehaviorFor(decision),
  };
}

export function toGatePreview(evaluation: RuntimeGateEvaluation): GatePreview {
  return {
    decision: evaluation.decision,
    explanation: evaluation.explanation,
    futureBehavior: evaluation.futureBehavior,
  };
}

export function evaluateRuntimeGateForAllTargets(
  statuses: Record<TargetEnvironment, CertificationStatus>,
): Record<TargetEnvironment, RuntimeGateEvaluation> {
  const out = {} as Record<TargetEnvironment, RuntimeGateEvaluation>;
  for (const target of Object.keys(statuses) as TargetEnvironment[]) {
    out[target] = evaluateRuntimeGate(target, statuses[target]);
  }
  return out;
}
