/**
 * Certification snapshot collector — wires attestation evidence to policy consumer.
 *
 * Observational only: no gating, no throws, no build side effects.
 */

import { Platform } from "react-native";

import type { RuntimeAttestation } from "@/engine/attestation/types";
import { collectRuntimeAttestation } from "@/engine/attestation/runtimeAttestation";
import {
  ALL_CERTIFICATION_TARGETS,
  getCertificationStatusForAllTargets,
  getCertificationSummaryForAllTargets,
  type CertificationStatus,
  type CertificationSummary,
} from "@/engine/certification/aevaraCertificationConsumer";
import {
  evaluateRuntimeGate,
  toGatePreview,
  type GatePreview,
  type RuntimeGateEvaluation,
} from "@/engine/certification/aevaraRuntimeGate";
import type {
  CertificationInput,
  TargetEnvironment,
} from "@/engine/certification/aevaraCertificationPolicy";

export type CertificationTargetGate = RuntimeGateEvaluation & {
  gatePreview: GatePreview;
};

export type CertificationSnapshot = {
  schema: "orae-certification-snapshot/v1";
  timestamp: string;
  currentTarget: TargetEnvironment | "unknown";
  attestationTimestamp: string;
  /** Authoritative runtime attestation captured for this snapshot (Phase 5D UI truth). */
  attestation: RuntimeAttestation;
  input: CertificationInput;
  targets: Record<TargetEnvironment, CertificationStatus>;
  summaries: Record<TargetEnvironment, CertificationSummary>;
  gatePreviews: Record<TargetEnvironment, CertificationTargetGate>;
};

export function attestationToCertificationInput(
  attestation: RuntimeAttestation,
): CertificationInput {
  return {
    levels: {
      artifact: attestation.levels.artifact,
      runtime: attestation.levels.runtime,
      oracle: attestation.levels.oracle === "pass" ? "pass" : "fail",
    },
    capabilities: { ...attestation.capabilities },
  };
}

export function detectCertificationTarget(): TargetEnvironment | "unknown" {
  if (typeof process !== "undefined" && process.versions?.node && Platform.OS === "web") {
    return "node";
  }
  if (Platform.OS !== "web") {
    return "expo-web";
  }
  if (typeof window === "undefined") {
    return "unknown";
  }
  const host = window.location?.hostname ?? "";
  if (host === "tauri.localhost" || host === "ipc.localhost") {
    return "tauri";
  }
  if (typeof (window as Window & { __TAURI__?: unknown }).__TAURI__ !== "undefined") {
    return "tauri";
  }
  const port = window.location?.port ?? "";
  if (port === "8090" || port === "8085" || port === "8081") {
    return "expo-web";
  }
  return "static";
}

function buildGatePreviews(
  targets: Record<TargetEnvironment, CertificationStatus>,
): Record<TargetEnvironment, CertificationTargetGate> {
  const out = {} as Record<TargetEnvironment, CertificationTargetGate>;
  for (const target of ALL_CERTIFICATION_TARGETS) {
    const evaluation = evaluateRuntimeGate(target, targets[target]);
    out[target] = { ...evaluation, gatePreview: toGatePreview(evaluation) };
  }
  return out;
}

/** Build certification snapshot from projected attestation evidence. */
export function buildCertificationSnapshot(
  attestation: RuntimeAttestation,
): CertificationSnapshot {
  const input = attestationToCertificationInput(attestation);
  const targets = getCertificationStatusForAllTargets(input);

  return {
    schema: "orae-certification-snapshot/v1",
    timestamp: new Date().toISOString(),
    currentTarget: detectCertificationTarget(),
    attestationTimestamp: attestation.timestamp,
    attestation,
    input,
    targets,
    summaries: getCertificationSummaryForAllTargets(input),
    gatePreviews: buildGatePreviews(targets),
  };
}

/** Collect certification snapshot for all policy targets using live attestation. */
export async function collectCertificationSnapshot(): Promise<CertificationSnapshot> {
  const attestation = await collectRuntimeAttestation();
  return buildCertificationSnapshot(attestation);
}

export { ALL_CERTIFICATION_TARGETS };
