/**
 * OBS-3DD — Runtime execution policy (Certified / Development / Testing).
 *
 * Centralizes when Runtime Bundles are required vs when legacy discovery is permitted.
 * Shell bootstrap (OBS-3DE) will own policy selection; this module is the contract.
 */

import { RuntimeDeterminismError } from "@/runtime/runtimeDeterminismError";

export const RUNTIME_EXECUTION_POLICIES = ["certified", "development", "testing"] as const;

export type RuntimeExecutionPolicy = (typeof RUNTIME_EXECUTION_POLICIES)[number];

export const CERTIFIED_BUNDLE_REQUIRED_MESSAGE =
  "Certified Runtime cannot execute without a resolved bundle. Runtime Bundle required.";

export const DISCOVERY_FORBIDDEN_MESSAGE =
  "Artifact discovery is not permitted in certified runtime.";

export const CERTIFIED_FIXTURE_FORBIDDEN_MESSAGE =
  "Test fixture overrides are not permitted in certified runtime.";

export const RUNTIME_INTEGRITY_VERIFICATION_FAILED = "Runtime integrity verification failed.";
export const RUNTIME_BUNDLE_WITNESS_MISSING = "Runtime bundle witness missing.";
export const RUNTIME_BUNDLE_INTEGRITY_FAILURE = "Runtime bundle integrity failure.";
export const PYODIDE_RUNTIME_PROVENANCE_MISMATCH = "Pyodide runtime provenance mismatch.";
export const BUNDLE_IDENTITY_MISMATCH = "Bundle identity mismatch.";

export const BUNDLE_VERIFICATION_MODES = ["enforce", "warn", "skip"] as const;
export type BundleVerificationMode = (typeof BUNDLE_VERIFICATION_MODES)[number];

export type RuntimeExecutionContext = {
  policy: RuntimeExecutionPolicy;
  allowArtifactDiscovery: boolean;
  requiresResolvedRuntimeBundle: boolean;
  requiresBundleVerification: boolean;
  bundleVerificationMode: BundleVerificationMode;
};

let policyOverride: RuntimeExecutionPolicy | null = null;

/** Test hook — override execution policy between cases. */
export function setRuntimeExecutionPolicyForTests(policy: RuntimeExecutionPolicy | null): void {
  policyOverride = policy;
}

function readPolicyEnv(): RuntimeExecutionPolicy | null {
  const env =
    process.env.ORAE_RUNTIME_EXECUTION_POLICY ??
    process.env.EXPO_PUBLIC_RUNTIME_EXECUTION_POLICY;
  if (env === "certified" || env === "development" || env === "testing") {
    return env;
  }
  return null;
}

function isNodeTestShell(): boolean {
  return typeof process !== "undefined" && Boolean(process.versions?.node) && typeof window === "undefined";
}

function readBundleVerificationEnv(): BundleVerificationMode | null {
  const env = process.env.ORAE_RUNTIME_BUNDLE_VERIFY;
  if (env === "enforce" || env === "true" || env === "1") {
    return "enforce";
  }
  if (env === "warn") {
    return "warn";
  }
  if (env === "skip" || env === "false" || env === "0") {
    return "skip";
  }
  return null;
}

/** Resolve bundle witness verification mode for the active policy. */
export function getBundleVerificationMode(
  policy: RuntimeExecutionPolicy = getRuntimeExecutionPolicy(),
): BundleVerificationMode {
  const fromEnv = readBundleVerificationEnv();
  if (fromEnv && policy === "testing") {
    return fromEnv;
  }

  if (policy === "certified") {
    return "enforce";
  }
  if (policy === "development") {
    return "warn";
  }
  return "enforce";
}

export function requiresBundleVerification(
  policy: RuntimeExecutionPolicy = getRuntimeExecutionPolicy(),
): boolean {
  return getBundleVerificationMode(policy) === "enforce";
}

/** Resolve active execution policy for the current shell. */
export function getRuntimeExecutionPolicy(): RuntimeExecutionPolicy {
  if (policyOverride !== null) {
    return policyOverride;
  }

  const fromEnv = readPolicyEnv();
  if (fromEnv) {
    return fromEnv;
  }

  if (isNodeTestShell()) {
    return "testing";
  }

  if (typeof __DEV__ !== "undefined" && __DEV__) {
    return "development";
  }

  return "certified";
}

export function getRuntimeExecutionContext(): RuntimeExecutionContext {
  const policy = getRuntimeExecutionPolicy();
  const bundleVerificationMode = getBundleVerificationMode(policy);
  return {
    policy,
    allowArtifactDiscovery: allowsArtifactDiscovery(policy),
    requiresResolvedRuntimeBundle: requiresResolvedRuntimeBundle(policy),
    requiresBundleVerification: bundleVerificationMode === "enforce",
    bundleVerificationMode,
  };
}

export function allowsArtifactDiscovery(policy: RuntimeExecutionPolicy = getRuntimeExecutionPolicy()): boolean {
  return policy !== "certified";
}

export function requiresResolvedRuntimeBundle(
  policy: RuntimeExecutionPolicy = getRuntimeExecutionPolicy(),
): boolean {
  return policy === "certified";
}

export function allowsTestFixtureOverride(
  policy: RuntimeExecutionPolicy = getRuntimeExecutionPolicy(),
): boolean {
  return policy === "testing" || policy === "development";
}

export function assertCertifiedRuntimeBundle(
  bundle: unknown,
  options?: { wasmPath?: string },
): void {
  const policy = getRuntimeExecutionPolicy();
  if (!requiresResolvedRuntimeBundle(policy)) {
    return;
  }
  if (bundle) {
    return;
  }
  if (options?.wasmPath) {
    throw new RuntimeDeterminismError(CERTIFIED_FIXTURE_FORBIDDEN_MESSAGE);
  }
  throw new RuntimeDeterminismError(CERTIFIED_BUNDLE_REQUIRED_MESSAGE);
}

export function assertArtifactDiscoveryAllowed(allowDiscovery: boolean): void {
  if (!allowDiscovery) {
    throw new RuntimeDeterminismError(DISCOVERY_FORBIDDEN_MESSAGE);
  }
}

export function resetRuntimeExecutionPolicyForTests(): void {
  policyOverride = null;
}
