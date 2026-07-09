/**
 * Runtime attestation projection — Phase R-4C (frozen R-4B).
 *
 * Evaluates RuntimeKernel truth; does not probe backends or execute operations.
 */

import { ORACLE_EXECUTION_PROBE } from "@/engine/attestation/capabilities";
import type {
  AttestationLevel,
  OracleLevel,
  RuntimeAttestation,
} from "@/engine/attestation/types";
import { resolveHostEngineQuery } from "@/engine/hostEngineQuery";
import { getArtifactPolicyIssues } from "@/engine/policy/artifactPolicy";
import type { RuntimeHealth, RuntimeStatus } from "@/engine/runtime/kernel/RuntimeStatus";

import { projectCapabilities } from "./projectCapabilities";

export type ProjectAttestationOptions = {
  timestamp?: string;
  /** Adjacent provenance metadata when artifact cache is already warm. */
  artifactSource?: string;
};

/** Project orae-runtime-attestation/v1 from canonical runtime truth + adjacent L0 provenance. */
export function projectRuntimeAttestation(
  status: RuntimeStatus,
  health: RuntimeHealth,
  options: ProjectAttestationOptions = {},
): RuntimeAttestation {
  const diagnostics: RuntimeAttestation["diagnostics"] = {};

  const fatalIssues = getArtifactPolicyIssues("ERROR");
  const artifact: AttestationLevel = fatalIssues.length === 0 ? "pass" : "fail";
  if (fatalIssues.length > 0) {
    diagnostics.artifact_error = fatalIssues.map((i) => i.message).join("; ");
  }

  if (options.artifactSource) {
    diagnostics.artifact_source = options.artifactSource;
  }

  let runtime: AttestationLevel = "fail";
  let oracle: OracleLevel = "not_run";
  const capabilities: Record<string, import("@/engine/attestation/types").CapabilityStatus> =
    {};

  if (artifact === "pass") {
    runtime = health.backends.calendar.status === "ok" ? "pass" : "fail";
    if (runtime === "fail" && health.backends.calendar.detail) {
      diagnostics.runtime_error = health.backends.calendar.detail;
    }
  }

  if (runtime === "pass") {
    diagnostics.oracle_probe = ORACLE_EXECUTION_PROBE.op;
    const projected = projectCapabilities(health);
    Object.assign(capabilities, projected);

    const oraclePass =
      status.state === "ready" && health.backends.calendar.status === "ok";
    oracle = oraclePass ? "pass" : "fail";
    if (!oraclePass) {
      diagnostics.oracle_error =
        status.lastError ?? health.detail ?? "runtime not ready";
    }
    capabilities[ORACLE_EXECUTION_PROBE.op] = projected["calendar.now"] ?? "unavailable";
  }

  return {
    schema: "orae-runtime-attestation/v1",
    timestamp: options.timestamp ?? new Date().toISOString(),
    levels: { artifact, runtime, oracle },
    capabilities,
    host_dependency: resolveHostEngineQuery() ? "optional" : "none",
    diagnostics,
  };
}
