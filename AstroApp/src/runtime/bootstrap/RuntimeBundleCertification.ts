/**
 * OBS-3G2-B.6.6 — Canonical Runtime Bundle certification entry (launcher / G2-C).
 *
 * Same pipeline as RuntimeBootstrap:
 *   bundle root → selectBootstrapTransport → verifyRuntimeBundleIntegrity
 *
 * No parallel verifier. No launcher-specific certification logic.
 */

import { RuntimeDeterminismError } from "@/runtime/runtimeDeterminismError";

import {
  formatBootstrapTransportLabel,
  selectBootstrapTransport,
} from "./RuntimeBootstrap";
import {
  buildResolvedRuntimeBundle,
  loadRuntimeBundleManifest,
  validateResolvedRuntimeBundle,
  type ResolvedShell,
} from "./ResolvedRuntimeBundle";
import {
  getBundleVerificationMode,
  type BundleVerificationMode,
  type RuntimeExecutionPolicy,
} from "./RuntimeExecutionPolicy";
import {
  verifyRuntimeBundleIntegrity,
  type RuntimeBundleVerificationResult,
} from "./RuntimeBundleVerifier";

export type RuntimeBundleCertificationReport = {
  bundleRoot: string;
  transport: "FILESYSTEM" | "URL";
  policy: RuntimeExecutionPolicy;
  verificationMode: BundleVerificationMode;
  bundleId: string;
  witnessDigest: string;
  status: "PASS" | "FAIL";
  failures: string[];
  verification: RuntimeBundleVerificationResult;
};

export type CertifyRuntimeBundleRootOptions = {
  bundleRoot: string;
  shell?: ResolvedShell;
  /** Defaults to enforce — matches packaged certified RuntimeBootstrap. */
  mode?: BundleVerificationMode;
  policy?: RuntimeExecutionPolicy;
};

/**
 * Certify a Runtime Bundle root with the identical integrity path used by bootstrap.
 * Throws RuntimeDeterminismError on enforce failure (same as bootstrap).
 */
export async function certifyRuntimeBundleRoot(
  options: CertifyRuntimeBundleRootOptions,
): Promise<RuntimeBundleCertificationReport> {
  const bundleRoot = options.bundleRoot;
  const shell = options.shell ?? "canonical";
  const policy = options.policy ?? "certified";
  const mode = options.mode ?? getBundleVerificationMode(policy);

  const manifest = await loadRuntimeBundleManifest(bundleRoot);
  const bundle = buildResolvedRuntimeBundle({ bundleRoot, shell, manifest });
  validateResolvedRuntimeBundle(bundle);

  const transport = selectBootstrapTransport(bundle.bundle_root);
  const transportLabel = formatBootstrapTransportLabel(transport.kind);

  try {
    const verification = await verifyRuntimeBundleIntegrity(bundle, { transport, mode });
    const witnessDigest = verification.valid
      ? verification.witnessSummary.bundle_manifest_sha256
      : "";
    return {
      bundleRoot: bundle.bundle_root,
      transport: transportLabel,
      policy,
      verificationMode: mode,
      bundleId: bundle.manifest.bundle_id,
      witnessDigest,
      status: verification.valid ? "PASS" : "FAIL",
      failures: verification.valid ? [] : verification.failures,
      verification,
    };
  } catch (error) {
    const message =
      error instanceof RuntimeDeterminismError
        ? error.message
        : error instanceof Error
          ? error.message
          : String(error);
    const failures = [message];
    return {
      bundleRoot: bundle.bundle_root,
      transport: transportLabel,
      policy,
      verificationMode: mode,
      bundleId: bundle.manifest.bundle_id,
      witnessDigest: "",
      status: "FAIL",
      failures,
      verification: { valid: false, failures },
    };
  }
}

/** Format a certification report for CLI / launcher (no launcher-specific wording). */
export function formatRuntimeBundleCertificationReport(
  report: RuntimeBundleCertificationReport,
): string {
  const lines = [
    `Runtime Bundle location: ${report.bundleRoot}`,
    `Transport: ${report.transport}`,
    `Runtime policy: ${report.policy} (${report.verificationMode})`,
    `Bundle identity: ${report.bundleId}`,
    `Witness: ${report.witnessDigest || "(none)"}`,
    `Certification status: ${report.status}`,
  ];
  if (report.status === "FAIL" && report.failures.length > 0) {
    lines.push(`Failures: ${report.failures.join(" ")}`);
  }
  return lines.join("\n");
}
