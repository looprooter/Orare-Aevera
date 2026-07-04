/**
 * Runtime Attestation collector — host-neutral, observational only.
 *
 * Does not alter runtime behavior or startup gates.
 */

import { resolveHostEngineQuery } from "@/engine/hostEngineQuery";
import { getArtifactPolicyIssues } from "@/engine/policy/artifactPolicy";
import {
  getCachedEngineArtifacts,
  resolveEngineArtifacts,
} from "@/engine/resolveEngineArtifacts";
import { callWasmEngine, loadWasmEngine } from "@/engine/wasmLoader";
import {
  parseContractEnvelope,
  type EngineContractEnvelope,
} from "@/shared/contractValidator";

import {
  CAPABILITY_TIER_A,
  CAPABILITY_TIER_B,
  HOST_UNAVAILABLE_MESSAGE,
  ORACLE_EXECUTION_PROBE,
} from "./capabilities";
import type {
  AttestationLevel,
  CapabilityStatus,
  HostDependency,
  OracleLevel,
  RuntimeAttestation,
} from "./types";

function capabilityFromEnvelope(envelope: EngineContractEnvelope): CapabilityStatus {
  if (envelope.status === "ok") {
    return "ok";
  }
  if (envelope.error === HOST_UNAVAILABLE_MESSAGE) {
    return "unavailable";
  }
  return "error";
}

async function probeOp(
  op: string,
  params: Record<string, unknown>,
): Promise<{ status: CapabilityStatus; error?: string }> {
  try {
    const raw = await callWasmEngine(JSON.stringify({ op, params }));
    const envelope = parseContractEnvelope(raw);
    const status = capabilityFromEnvelope(envelope);
    return status === "error" ? { status, error: envelope.error ?? "unknown" } : { status };
  } catch (error) {
    return {
      status: "error",
      error: error instanceof Error ? error.message : String(error),
    };
  }
}

function resolveHostDependency(): HostDependency {
  return resolveHostEngineQuery() ? "optional" : "none";
}

/** Collect runtime attestation (L0–L3). Does not modify runtime state beyond normal caching. */
export async function collectRuntimeAttestation(): Promise<RuntimeAttestation> {
  const diagnostics: RuntimeAttestation["diagnostics"] = {};
  let artifact: AttestationLevel = "fail";
  let runtime: AttestationLevel = "fail";
  let oracle: OracleLevel = "not_run";
  const capabilities: Record<string, CapabilityStatus> = {};

  // L0 — Artifact
  try {
    const artifacts = await resolveEngineArtifacts();
    diagnostics.artifact_source = artifacts.source;
    const fatalIssues = getArtifactPolicyIssues("ERROR");
    artifact = fatalIssues.length === 0 ? "pass" : "fail";
    if (fatalIssues.length > 0) {
      diagnostics.artifact_error = fatalIssues.map((i) => i.message).join("; ");
    }
  } catch (error) {
    diagnostics.artifact_error = error instanceof Error ? error.message : String(error);
  }

  // L1 — Runtime (instantiate only; no Oracle ops)
  if (artifact === "pass") {
    try {
      const instance = await loadWasmEngine();
      const exportsReady =
        typeof instance.engineQuery === "function" &&
        typeof instance.engineQueryOutputPtr === "function" &&
        instance.memory instanceof WebAssembly.Memory;
      runtime = exportsReady ? "pass" : "fail";
      if (!exportsReady) {
        diagnostics.runtime_error = "WASM exports incomplete";
      }
    } catch (error) {
      diagnostics.runtime_error = error instanceof Error ? error.message : String(error);
    }
  }

  // L2 — Oracle + L3 — Capabilities
  if (runtime === "pass") {
    diagnostics.oracle_probe = ORACLE_EXECUTION_PROBE.op;
    const oracleResult = await probeOp(
      ORACLE_EXECUTION_PROBE.op,
      ORACLE_EXECUTION_PROBE.params,
    );
    oracle = oracleResult.status === "ok" ? "pass" : "fail";
    capabilities[ORACLE_EXECUTION_PROBE.op] = oracleResult.status;
    if (oracleResult.error) {
      diagnostics.oracle_error = oracleResult.error;
    }

    for (const [key, spec] of Object.entries(CAPABILITY_TIER_A)) {
      if (key === ORACLE_EXECUTION_PROBE.op) {
        continue;
      }
      const result = await probeOp(spec.op, spec.params);
      capabilities[key] = result.status;
      if (result.error) {
        diagnostics[`capability_${key}`] = result.error;
      }
    }

    for (const [key, spec] of Object.entries(CAPABILITY_TIER_B)) {
      const result = await probeOp(spec.op, spec.params);
      capabilities[key] = result.status;
      if (result.error && result.status === "error") {
        diagnostics[`capability_${key}`] = result.error;
      }
    }
  }

  const cached = getCachedEngineArtifacts();
  if (cached && !diagnostics.artifact_source) {
    diagnostics.artifact_source = cached.source;
  }

  return {
    schema: "orae-runtime-attestation/v1",
    timestamp: new Date().toISOString(),
    levels: { artifact, runtime, oracle },
    capabilities,
    host_dependency: resolveHostDependency(),
    diagnostics,
  };
}
