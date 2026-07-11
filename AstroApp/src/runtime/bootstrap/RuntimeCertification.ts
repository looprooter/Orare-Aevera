/**
 * OBS-3F — Runtime certification identity, attestation, registry, and benchmarks.
 *
 * Infrastructure only — not exported through public.ts or RuntimeContractClient.
 */

import { RUNTIME_BUNDLE_MANIFEST_SCHEMA } from "./ResolvedRuntimeBundle";
import type { ResolvedRuntimeBundle, ResolvedShell } from "./ResolvedRuntimeBundle";
import { RESOLVED_RUNTIME_BUNDLE_SCHEMA } from "./ResolvedRuntimeBundle";
import type { ProductionRuntimeShell } from "./RuntimeBootstrap";
import {
  getBundleVerificationMode,
  getRuntimeExecutionPolicy,
  type RuntimeExecutionPolicy,
} from "./RuntimeExecutionPolicy";
import type { RuntimeBundleVerificationResult } from "./RuntimeBundleVerifier";

export const CERTIFIED_RUNTIME_IDENTITY_SCHEMA = "orae-certified-runtime-identity/v1" as const;
export const RUNTIME_ATTESTATION_SCHEMA = "orae-runtime-attestation/v1" as const;
export const RUNTIME_CERTIFICATION_MANIFEST_SCHEMA = "orae-runtime-certification-manifest/v1" as const;

export type CertifiedRuntimeIdentity = {
  schema: typeof CERTIFIED_RUNTIME_IDENTITY_SCHEMA;
  runtime_version: string;
  bundle_id: string;
  schema_version: string;
  resolved_bundle_schema: typeof RESOLVED_RUNTIME_BUNDLE_SCHEMA;
  witness_digest: string;
  certified_at: string;
  shell: ResolvedShell;
  policy: RuntimeExecutionPolicy;
};

export type RuntimeAttestationIntegrity = "verified" | "warned" | "skipped";

export type RuntimeAttestation = {
  schema: typeof RUNTIME_ATTESTATION_SCHEMA;
  status: RuntimeExecutionPolicy;
  bundle_id: string;
  integrity: RuntimeAttestationIntegrity;
  offline: boolean;
  deterministic: boolean | null;
  identity: CertifiedRuntimeIdentity;
};

export type RuntimeCertificationBenchmark = {
  bundle_resolution_ms: number;
  witness_verification_ms: number;
  runtime_initialization_ms: number;
  calendar_initialization_ms: number;
  cosmology_initialization_ms: number;
  first_cosmology_query_ms: number;
  total_cold_start_ms: number;
};

export type RuntimeCertificationManifest = {
  schema: typeof RUNTIME_CERTIFICATION_MANIFEST_SCHEMA;
  generated_at: string;
  runtime_version: string;
  bundle_id: string;
  bundle_manifest_sha256: string;
  witness_digest: string;
  atomic_epoch: number;
  shells_certified: ProductionRuntimeShell[];
  benchmark: RuntimeCertificationBenchmark;
  attestation: RuntimeAttestation;
};

let currentAttestation: RuntimeAttestation | null = null;

export function getRuntimeAttestation(): RuntimeAttestation | null {
  return currentAttestation;
}

export function resetRuntimeAttestationForTests(): void {
  currentAttestation = null;
}

function resolveWitnessDigest(
  bundle: ResolvedRuntimeBundle,
  verification: RuntimeBundleVerificationResult,
): string {
  if (verification.valid) {
    return verification.witnessSummary.bundle_manifest_sha256;
  }
  return "";
}

/** Build certified runtime identity from a verified bundle. */
export function createCertifiedRuntimeIdentity(input: {
  bundle: ResolvedRuntimeBundle;
  verification: RuntimeBundleVerificationResult;
  shell: ResolvedShell;
  policy?: RuntimeExecutionPolicy;
  certifiedAt?: string;
}): CertifiedRuntimeIdentity {
  const policy = input.policy ?? getRuntimeExecutionPolicy();
  return {
    schema: CERTIFIED_RUNTIME_IDENTITY_SCHEMA,
    runtime_version: input.bundle.manifest.runtime_version,
    bundle_id: input.bundle.manifest.bundle_id,
    schema_version: input.bundle.manifest.schema ?? RUNTIME_BUNDLE_MANIFEST_SCHEMA,
    resolved_bundle_schema: RESOLVED_RUNTIME_BUNDLE_SCHEMA,
    witness_digest: resolveWitnessDigest(input.bundle, input.verification),
    certified_at: input.certifiedAt ?? new Date().toISOString(),
    shell: input.shell,
    policy,
  };
}

function resolveIntegrityStatus(
  verification: RuntimeBundleVerificationResult,
  policy: RuntimeExecutionPolicy,
): RuntimeAttestationIntegrity {
  const mode = getBundleVerificationMode(policy);
  if (mode === "skip") {
    return "skipped";
  }
  if (mode === "warn") {
    return "warned";
  }
  return verification.valid ? "verified" : "skipped";
}

/** Create runtime attestation after witness verification succeeds. */
export function createRuntimeAttestation(input: {
  bundle: ResolvedRuntimeBundle;
  verification: RuntimeBundleVerificationResult;
  shell: ResolvedShell;
  policy?: RuntimeExecutionPolicy;
  offline?: boolean;
  deterministic?: boolean | null;
}): RuntimeAttestation {
  const policy = input.policy ?? getRuntimeExecutionPolicy();
  const identity = createCertifiedRuntimeIdentity({
    bundle: input.bundle,
    verification: input.verification,
    shell: input.shell,
    policy,
  });

  return {
    schema: RUNTIME_ATTESTATION_SCHEMA,
    status: policy,
    bundle_id: identity.bundle_id,
    integrity: resolveIntegrityStatus(input.verification, policy),
    offline: input.offline ?? policy === "certified",
    deterministic: input.deterministic ?? null,
    identity,
  };
}

/** Record attestation during bootstrap (after verify, before initialize). */
export function recordRuntimeAttestation(input: {
  bundle: ResolvedRuntimeBundle;
  verification: RuntimeBundleVerificationResult;
  shell: ResolvedShell;
}): RuntimeAttestation {
  const attestation = createRuntimeAttestation({
    bundle: input.bundle,
    verification: input.verification,
    shell: input.shell,
  });
  currentAttestation = attestation;
  return attestation;
}

function nodeFs(): typeof import("node:fs") {
  // eslint-disable-next-line @typescript-eslint/no-require-imports
  return require("node:fs");
}

function nodePath(): typeof import("node:path") {
  // eslint-disable-next-line @typescript-eslint/no-require-imports
  return require("node:path");
}

export type DeterminismVectorSet = {
  atomic_t: number;
  calendar_snapshot: Record<string, unknown>;
  cosmology_state: Record<string, unknown>;
};

export type CertificationRegistryInput = {
  repoRoot: string;
  bundle: ResolvedRuntimeBundle;
  verification: RuntimeBundleVerificationResult;
  attestation: RuntimeAttestation;
  benchmark: RuntimeCertificationBenchmark;
  dependencyAudit: Record<string, unknown>;
  determinism: DeterminismVectorSet;
  shellsCertified: ProductionRuntimeShell[];
};

/** Write dist/runtime_certification/ artifact registry. */
export function writeCertificationRegistry(input: CertificationRegistryInput): string {
  const fs = nodeFs();
  const path = nodePath();
  const registryRoot = path.join(input.repoRoot, "dist", "runtime_certification");
  const vectorsDir = path.join(registryRoot, "determinism_vectors");
  fs.mkdirSync(vectorsDir, { recursive: true });

  const witnessDigest = resolveWitnessDigest(input.bundle, input.verification);
  const bundleWitnessPath = input.bundle.bundle_witness;
  let bundleManifestSha256 = witnessDigest;
  if (fs.existsSync(bundleWitnessPath)) {
    bundleManifestSha256 = fs.readFileSync(bundleWitnessPath, "utf8").trim();
  }

  const pyodideProvenanceSrc = path.join(
    input.bundle.engines.cosmology.pyodide_index_dir,
    "pyodide_runtime_provenance.json",
  );
  if (fs.existsSync(pyodideProvenanceSrc)) {
    fs.copyFileSync(
      pyodideProvenanceSrc,
      path.join(registryRoot, "pyodide_runtime_provenance.json"),
    );
  }

  fs.writeFileSync(path.join(registryRoot, "runtime_bundle_id"), `${input.bundle.manifest.bundle_id}\n`, "utf8");
  fs.writeFileSync(
    path.join(registryRoot, "bundle_manifest.sha256"),
    `${bundleManifestSha256}\n`,
    "utf8",
  );

  fs.writeFileSync(
    path.join(vectorsDir, "calendar.snapshot.json"),
    `${JSON.stringify(input.determinism.calendar_snapshot, null, 2)}\n`,
    "utf8",
  );
  fs.writeFileSync(
    path.join(vectorsDir, "cosmology.state.json"),
    `${JSON.stringify(input.determinism.cosmology_state, null, 2)}\n`,
    "utf8",
  );

  fs.writeFileSync(
    path.join(registryRoot, "dependency_audit.json"),
    `${JSON.stringify(input.dependencyAudit, null, 2)}\n`,
    "utf8",
  );

  const manifest: RuntimeCertificationManifest = {
    schema: RUNTIME_CERTIFICATION_MANIFEST_SCHEMA,
    generated_at: new Date().toISOString(),
    runtime_version: input.bundle.manifest.runtime_version,
    bundle_id: input.bundle.manifest.bundle_id,
    bundle_manifest_sha256: bundleManifestSha256,
    witness_digest: witnessDigest,
    atomic_epoch: input.determinism.atomic_t,
    shells_certified: input.shellsCertified,
    benchmark: input.benchmark,
    attestation: input.attestation,
  };

  fs.writeFileSync(
    path.join(registryRoot, "certification_manifest.json"),
    `${JSON.stringify(manifest, null, 2)}\n`,
    "utf8",
  );

  const report = {
    schema: "orae-runtime-certification-report/v1",
    generated_at: manifest.generated_at,
    status: "certified",
    bundle_id: manifest.bundle_id,
    integrity: input.attestation.integrity,
    offline: input.attestation.offline,
    deterministic: input.attestation.deterministic,
    benchmark: input.benchmark,
    shells_certified: input.shellsCertified,
    registry_root: registryRoot.replace(/\\/g, "/"),
  };

  fs.writeFileSync(
    path.join(registryRoot, "certification_report.json"),
    `${JSON.stringify(report, null, 2)}\n`,
    "utf8",
  );

  return registryRoot;
}

export function resolveFrozenVectorDir(repoRoot: string, atomicT: number): string {
  return nodePath().join(repoRoot, "certification_vectors", `epoch_${atomicT}`);
}

export function loadFrozenDeterminismVectors(repoRoot: string, atomicT: number): DeterminismVectorSet | null {
  const fs = nodeFs();
  const path = nodePath();
  const root = resolveFrozenVectorDir(repoRoot, atomicT);
  const calendarPath = path.join(root, "calendar.snapshot.json");
  const cosmologyPath = path.join(root, "cosmology.state.json");
  if (!fs.existsSync(calendarPath) || !fs.existsSync(cosmologyPath)) {
    return null;
  }
  return {
    atomic_t: atomicT,
    calendar_snapshot: JSON.parse(fs.readFileSync(calendarPath, "utf8")) as Record<string, unknown>,
    cosmology_state: JSON.parse(fs.readFileSync(cosmologyPath, "utf8")) as Record<string, unknown>,
  };
}

export function writeFrozenDeterminismVectors(
  repoRoot: string,
  determinism: DeterminismVectorSet,
): string {
  const fs = nodeFs();
  const path = nodePath();
  const root = resolveFrozenVectorDir(repoRoot, determinism.atomic_t);
  fs.mkdirSync(root, { recursive: true });
  fs.writeFileSync(
    path.join(root, "calendar.snapshot.json"),
    `${JSON.stringify(determinism.calendar_snapshot, null, 2)}\n`,
    "utf8",
  );
  fs.writeFileSync(
    path.join(root, "cosmology.state.json"),
    `${JSON.stringify(determinism.cosmology_state, null, 2)}\n`,
    "utf8",
  );
  return root;
}

export function compareDeterminismVectors(
  live: DeterminismVectorSet,
  frozen: DeterminismVectorSet,
  stableStringify: (value: unknown) => string,
): { calendarMatch: boolean; cosmologyMatch: boolean } {
  return {
    calendarMatch:
      stableStringify(live.calendar_snapshot) === stableStringify(frozen.calendar_snapshot),
    cosmologyMatch:
      stableStringify(live.cosmology_state) === stableStringify(frozen.cosmology_state),
  };
}

export function nowMs(): number {
  return typeof performance !== "undefined" ? performance.now() : Date.now();
}
