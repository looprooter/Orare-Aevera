/**
 * Phase 5D — UI projection labels (presentation only).
 * Maps attestation/gate values to normalized diagnostic language.
 */

import type { GateDecision } from "@/engine/certification/aevaraRuntimeGate";
import type {
  AttestationLevel,
  CapabilityStatus,
  OracleLevel,
} from "@/engine/attestation/types";

export function labelArtifact(level: AttestationLevel | undefined): string {
  return level === "pass" ? "PASS" : "FAIL";
}

export function labelRuntime(level: AttestationLevel | undefined): string {
  return level === "pass" ? "INITIALIZED" : "NOT INITIALIZED";
}

export function labelOracle(level: OracleLevel | undefined): string {
  if (level === "pass") return "EXECUTING";
  if (level === "not_run") return "NOT RUN";
  return "FAILED";
}

export function labelCapability(
  status: CapabilityStatus | undefined,
  tier: "C-A" | "C-B",
): string {
  if (status === "ok") return "OK";
  if (status === "unavailable") {
    return tier === "C-B" ? "UNAVAILABLE (host-dependent)" : "UNAVAILABLE";
  }
  if (status === "error") return "ERROR";
  return "—";
}

export function labelGate(decision: GateDecision | undefined): string {
  switch (decision) {
    case "ALLOW":
      return "ALLOW";
    case "ALLOW_WITH_WARNINGS":
      return "ALLOW (Warnings)";
    case "BLOCK_ELIGIBLE":
      return "WOULD BE BLOCKED (Future)";
    default:
      return "—";
  }
}

export function attestationSummaryLine(parts: {
  artifact?: AttestationLevel;
  runtime?: AttestationLevel;
  oracle?: OracleLevel;
  ca?: CapabilityStatus;
  cb?: CapabilityStatus;
}): string {
  const segments = [
    `Artifact: ${labelArtifact(parts.artifact)}`,
    `Runtime: ${labelRuntime(parts.runtime)}`,
    `Aevaran Engine: ${labelOracle(parts.oracle)}`,
    `C-A: ${labelCapability(parts.ca, "C-A")}`,
    `C-B: ${labelCapability(parts.cb, "C-B")}`,
  ];
  return segments.join(" · ");
}

export function bannerFromAttestation(levels: {
  artifact: AttestationLevel;
  runtime: AttestationLevel;
  oracle: OracleLevel;
}): { title: string; detail: string } | null {
  if (levels.artifact !== "pass") {
    return {
      title: "Artifact: FAIL",
      detail: "L0 attestation reports artifact contract not satisfied.",
    };
  }
  if (levels.runtime !== "pass") {
    return {
      title: "Runtime: NOT INITIALIZED",
      detail: "L1 attestation reports WASM runtime not initialized.",
    };
  }
  if (levels.oracle !== "pass") {
    return {
      title: "Aevaran Engine: FAILED",
      detail: "L2 Oracle attestation reports engine execution proof missing.",
    };
  }
  return null;
}
