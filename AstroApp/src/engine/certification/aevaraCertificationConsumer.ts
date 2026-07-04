/**
 * Aevara Certification Consumer — Phase 4 Step 2 (pure interpretation).
 *
 * Maps evaluateCertification() output into runtime, UI, and diagnostic forms.
 * No enforcement, no attestation, no WASM, no build integration.
 */

import {
  CAPABILITY_TIER_OPS,
  evaluateCertification,
  getCertificationRule,
  type CapabilityRequirement,
  type CapabilityStatus,
  type CertificationEvaluation,
  type CertificationInput,
  type LevelStatus,
  type TargetEnvironment,
} from "./aevaraCertificationPolicy";

export type CertificationLevelStatus = {
  artifact: LevelStatus;
  runtime: LevelStatus;
  oracle: LevelStatus;
};

export type CertificationTierStatus = "ok" | "unavailable" | "error";

export type CertificationStatus = {
  target: TargetEnvironment;
  certified: boolean;
  levelStatus: CertificationLevelStatus;
  capabilityStatus: Record<CapabilityRequirement, CertificationTierStatus>;
  missing: string[];
};

export type CertificationSummaryColor = "green" | "yellow" | "red";

export type CertificationSummary = {
  title: string;
  statusLabel: "CERTIFIED" | "NOT CERTIFIED" | "PARTIAL";
  color: CertificationSummaryColor;
  breakdown: string[];
};

export type CertificationDiagnosticsPayload = {
  timestamp: string;
  target: TargetEnvironment;
  evaluation: CertificationEvaluation;
  summary: CertificationSummary;
  status: CertificationStatus;
};

function levelOrFail(value: LevelStatus | undefined): LevelStatus {
  return value === "pass" ? "pass" : "fail";
}

function aggregateTierStatus(
  tier: CapabilityRequirement,
  capabilities: Record<string, CapabilityStatus>,
): CertificationTierStatus {
  const statuses = CAPABILITY_TIER_OPS[tier].map((op) => capabilities[op]);

  if (statuses.length === 0 || statuses.every((s) => s === undefined)) {
    return "unavailable";
  }
  if (statuses.every((s) => s === "ok")) {
    return "ok";
  }
  if (statuses.every((s) => s === "unavailable" || s === undefined)) {
    return "unavailable";
  }
  if (statuses.some((s) => s === "error")) {
    return "error";
  }
  return "unavailable";
}

/** Pure derivation from policy evaluation + input evidence. */
export function getCertificationStatus(
  target: TargetEnvironment,
  input: CertificationInput,
): CertificationStatus {
  const evaluation = evaluateCertification(target, input);

  return {
    target,
    certified: evaluation.certified,
    levelStatus: {
      artifact: levelOrFail(input.levels.artifact),
      runtime: levelOrFail(input.levels.runtime),
      oracle: levelOrFail(input.levels.oracle),
    },
    capabilityStatus: {
      "C-A": aggregateTierStatus("C-A", input.capabilities),
      "C-B": aggregateTierStatus("C-B", input.capabilities),
    },
    missing: [...evaluation.missing],
  };
}

/** UI-friendly display model — mapping only, no runtime logic. */
export function getCertificationSummary(
  target: TargetEnvironment,
  input: CertificationInput,
): CertificationSummary {
  const status = getCertificationStatus(target, input);
  const rule = getCertificationRule(target);

  let statusLabel: CertificationSummary["statusLabel"];
  let color: CertificationSummaryColor;

  if (status.certified) {
    statusLabel = "CERTIFIED";
    color = "green";
  } else if (
    status.levelStatus.artifact === "pass" &&
    status.levelStatus.runtime === "pass"
  ) {
    statusLabel = "PARTIAL";
    color = "yellow";
  } else {
    statusLabel = "NOT CERTIFIED";
    color = "red";
  }

  const breakdown: string[] = [
    `Target: ${target}`,
    rule.description,
    `Artifact: ${status.levelStatus.artifact}`,
    `Runtime: ${status.levelStatus.runtime}`,
    `Oracle: ${status.levelStatus.oracle}`,
    `C-A: ${status.capabilityStatus["C-A"]}`,
    `C-B: ${status.capabilityStatus["C-B"]}`,
  ];

  if (status.missing.length > 0) {
    breakdown.push(`Missing: ${status.missing.join("; ")}`);
  }

  return {
    title: `Aevara Certification — ${target}`,
    statusLabel,
    color,
    breakdown,
  };
}

/** Structured debug payload — no print, throw, or side effects. */
export function logCertificationDiagnostics(
  target: TargetEnvironment,
  input: CertificationInput,
): CertificationDiagnosticsPayload {
  const evaluation = evaluateCertification(target, input);
  const status = getCertificationStatus(target, input);
  const summary = getCertificationSummary(target, input);

  return {
    timestamp: new Date().toISOString(),
    target,
    evaluation,
    summary,
    status,
  };
}

export const ALL_CERTIFICATION_TARGETS: readonly TargetEnvironment[] = [
  "node",
  "expo-web",
  "static",
  "tauri",
] as const;

/** Evaluate all targets against the same attestation evidence (observational). */
export function getCertificationStatusForAllTargets(
  input: CertificationInput,
): Record<TargetEnvironment, CertificationStatus> {
  const out = {} as Record<TargetEnvironment, CertificationStatus>;
  for (const target of ALL_CERTIFICATION_TARGETS) {
    out[target] = getCertificationStatus(target, input);
  }
  return out;
}

export function getCertificationSummaryForAllTargets(
  input: CertificationInput,
): Record<TargetEnvironment, CertificationSummary> {
  const out = {} as Record<TargetEnvironment, CertificationSummary>;
  for (const target of ALL_CERTIFICATION_TARGETS) {
    out[target] = getCertificationSummary(target, input);
  }
  return out;
}
