/**
 * Aevara Certification Policy — Phase 4 Step 1 (declarative only).
 *
 * Execution Principle: Initialization proves the runtime exists.
 * Execution proves the Aevaran Engine exists.
 *
 * This module defines what "certified" means per target. It does NOT enforce,
 * run attestation, or interact with build or runtime layers.
 */

export type CertificationLevel =
  | "L0_ARTIFACT"
  | "L1_RUNTIME"
  | "L2_ORACLE"
  | "L3_CAPABILITY";

export type CapabilityRequirement = "C-A" | "C-B";

export type TargetEnvironment = "node" | "expo-web" | "static" | "tauri";

export type CertificationRule = {
  requiredLevels: CertificationLevel[];
  requiredCapabilities: CapabilityRequirement[];
  description: string;
};

/** Maps attestation level fields to certification levels. */
export const LEVEL_INPUT_KEYS: Record<
  Exclude<CertificationLevel, "L3_CAPABILITY">,
  string
> = {
  L0_ARTIFACT: "artifact",
  L1_RUNTIME: "runtime",
  L2_ORACLE: "oracle",
};

/** Ops constituting each capability tier. */
export const CAPABILITY_TIER_OPS: Record<CapabilityRequirement, readonly string[]> = {
  "C-A": ["calendar.now", "calendar.ast"],
  "C-B": ["health", "cosmology.live"],
};

export const AEVARA_CERTIFICATION_RULES: Record<TargetEnvironment, CertificationRule> = {
  node: {
    requiredLevels: ["L0_ARTIFACT", "L1_RUNTIME", "L2_ORACLE", "L3_CAPABILITY"],
    requiredCapabilities: ["C-A", "C-B"],
    description: "Full Aevaran Engine environment with host + WASM execution",
  },
  "expo-web": {
    requiredLevels: ["L0_ARTIFACT", "L1_RUNTIME", "L2_ORACLE"],
    requiredCapabilities: ["C-A"],
    description: "Browser WASM-only Aevaran Engine (no host bridge)",
  },
  static: {
    requiredLevels: ["L0_ARTIFACT", "L1_RUNTIME", "L2_ORACLE"],
    requiredCapabilities: ["C-A"],
    description: "Static SPA deployment using UAEC bundle",
  },
  tauri: {
    requiredLevels: ["L0_ARTIFACT", "L1_RUNTIME", "L2_ORACLE"],
    requiredCapabilities: ["C-A"],
    description: "Desktop Aevaran Engine with optional host bridge capabilities",
  },
};

export type LevelStatus = "pass" | "fail";

export type CapabilityStatus = "ok" | "unavailable" | "error";

export type CertificationInput = {
  levels: Record<string, LevelStatus>;
  capabilities: Record<string, CapabilityStatus>;
};

export type CertificationEvaluation = {
  certified: boolean;
  missing: string[];
};

export function getCertificationRule(target: TargetEnvironment): CertificationRule {
  return AEVARA_CERTIFICATION_RULES[target];
}

export function requiresCapability(
  target: TargetEnvironment,
  capability: CapabilityRequirement,
): boolean {
  return getCertificationRule(target).requiredCapabilities.includes(capability);
}

export function requiresLevel(
  target: TargetEnvironment,
  level: CertificationLevel,
): boolean {
  return getCertificationRule(target).requiredLevels.includes(level);
}

function evaluateLevel(
  level: Exclude<CertificationLevel, "L3_CAPABILITY">,
  input: CertificationInput,
  missing: string[],
): void {
  const key = LEVEL_INPUT_KEYS[level];
  if (input.levels[key] !== "pass") {
    missing.push(`${level} (${key} !== pass)`);
  }
}

function evaluateCapabilityTier(
  tier: CapabilityRequirement,
  input: CertificationInput,
  missing: string[],
): void {
  for (const op of CAPABILITY_TIER_OPS[tier]) {
    const status = input.capabilities[op];
    if (status !== "ok") {
      missing.push(`${tier}:${op} (expected ok, got ${status ?? "missing"})`);
    }
  }
}

/**
 * Pure evaluation — determines whether attestation evidence satisfies policy.
 * Does not throw, run attestation, or trigger builds.
 */
export function evaluateCertification(
  target: TargetEnvironment,
  input: CertificationInput,
): CertificationEvaluation {
  const rule = getCertificationRule(target);
  const missing: string[] = [];

  for (const level of rule.requiredLevels) {
    if (level === "L3_CAPABILITY") {
      continue;
    }
    evaluateLevel(level, input, missing);
  }

  if (rule.requiredLevels.includes("L3_CAPABILITY")) {
    for (const tier of rule.requiredCapabilities) {
      evaluateCapabilityTier(tier, input, missing);
    }
  } else {
    for (const tier of rule.requiredCapabilities) {
      evaluateCapabilityTier(tier, input, missing);
    }
  }

  return {
    certified: missing.length === 0,
    missing,
  };
}
