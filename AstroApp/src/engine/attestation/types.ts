/**
 * Runtime Attestation — Execution Contract (Phase 02).
 *
 * Execution Principle: Initialization proves the runtime exists.
 * Execution proves the Aevaran Engine (Oracle) exists.
 *
 * Health covers L0 + L1 only. Attestation covers L2 + L3 (observational).
 */

export type AttestationLevel = "pass" | "fail";

export type OracleLevel = AttestationLevel | "not_run";

export type CapabilityStatus = "ok" | "unavailable" | "error";

export type HostDependency = "none" | "optional" | "required";

export type RuntimeAttestation = {
  schema: "orae-runtime-attestation/v1";
  timestamp: string;
  levels: {
    /** L0 — Artifact: UAEC contract satisfied */
    artifact: AttestationLevel;
    /** L1 — Runtime: WASM instantiated, exports available */
    runtime: AttestationLevel;
    /** L2 — Oracle: minimum Aevaran Engine operation succeeded */
    oracle: OracleLevel;
  };
  capabilities: Record<string, CapabilityStatus>;
  host_dependency: HostDependency;
  diagnostics: {
    artifact_source?: string;
    artifact_error?: string;
    runtime_error?: string;
    oracle_probe?: string;
    oracle_error?: string;
    [key: string]: string | undefined;
  };
};
