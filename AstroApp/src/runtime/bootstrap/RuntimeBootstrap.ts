/**
 * OBS-3DE / OBS-3G2-B.6.3 — Shell runtime bundle bootstrap.
 *
 * Shell resolves ResolvedRuntimeBundle; transport obtains bytes; Runtime executes.
 *
 *   Shell Runtime Root → Resolved Bundle Root → createBundleTransport()
 *     → RuntimeBundleVerifier → Runtime 1.0 certification
 */

import { RuntimeDeterminismError } from "@/runtime/runtimeDeterminismError";

import {
  createBundleTransport,
  type BundleTransport,
  type BundleTransportKind,
} from "./BundleTransport";
import {
  buildResolvedRuntimeBundle,
  loadResolvedRuntimeBundle,
  loadRuntimeBundleManifest,
  resolveDesktopBundle,
  resolveDesktopBundleRoot,
  resolveExpoBundle,
  resolveExpoBundleRoot,
  resolveWebBundle,
  resolveWebBundleRoot,
  validateResolvedRuntimeBundle,
} from "./ResolvedRuntimeBundle";
import type { ResolvedRuntimeBundle, ResolvedShell } from "./ResolvedRuntimeBundle";
import {
  getBundleVerificationMode,
  getRuntimeExecutionPolicy,
  requiresResolvedRuntimeBundle,
  RUNTIME_INTEGRITY_VERIFICATION_FAILED,
} from "./RuntimeExecutionPolicy";
import { verifyRuntimeBundleIntegrity } from "./RuntimeBundleVerifier";
import { recordRuntimeAttestation, resetRuntimeAttestationForTests } from "./RuntimeCertification";

export const RUNTIME_BOOTSTRAP_FAILED = "Runtime bootstrap failed.";
export const RUNTIME_BUNDLE_UNAVAILABLE = "ResolvedRuntimeBundle unavailable.";
export const RUNTIME_BUNDLE_MANIFEST_MISSING = "Runtime bundle manifest missing.";

export type ProductionRuntimeShell = Exclude<ResolvedShell, "canonical">;

export type BootstrapRuntimeOptions = {
  shell?: ProductionRuntimeShell;
  repoRoot?: string;
};

export type InitializeRuntimeOptions = {
  runtimeBundle?: ResolvedRuntimeBundle;
  wasmPath?: string;
};

/** Non-production bootstrap transport diagnostics (OBS-3G2-B.6.3). */
export type BootstrapTransportDiagnostics = {
  bundleRoot: string;
  transport: "FILESYSTEM" | "URL";
  verification: "PASS" | "FAIL" | "SKIP";
};

let bootstrappedRuntimeBundle: ResolvedRuntimeBundle | null = null;
let lastBootstrapTransportDiagnostics: BootstrapTransportDiagnostics | null = null;

function isNodeTestShell(): boolean {
  return typeof process !== "undefined" && Boolean(process.versions?.node) && typeof window === "undefined";
}

/** Detect active production shell (expo native, static web, or Tauri desktop). */
export function detectRuntimeShell(): ProductionRuntimeShell {
  if (isNodeTestShell()) {
    return "expo";
  }

  try {
    // eslint-disable-next-line @typescript-eslint/no-require-imports
    const { Platform } = require("react-native") as { Platform: { OS: string } };
    if (Platform.OS !== "web") {
      return "expo";
    }
  } catch {
    return "web";
  }

  if (typeof window !== "undefined") {
    const host = window.location?.hostname ?? "";
    if (
      host === "tauri.localhost" ||
      host === "ipc.localhost" ||
      host === "asset.localhost" ||
      typeof (window as Window & { __TAURI__?: unknown }).__TAURI__ !== "undefined"
    ) {
      return "desktop";
    }
  }

  return "web";
}

function wrapBootstrapError(error: unknown): RuntimeDeterminismError {
  const detail = error instanceof Error ? error.message : String(error);
  if (detail.includes("ENOENT") || detail.includes("missing")) {
    return new RuntimeDeterminismError(
      `${RUNTIME_BOOTSTRAP_FAILED} ${RUNTIME_BUNDLE_MANIFEST_MISSING}`,
    );
  }
  if (error instanceof RuntimeDeterminismError) {
    return error;
  }
  if (detail.includes(RUNTIME_INTEGRITY_VERIFICATION_FAILED)) {
    return new RuntimeDeterminismError(detail);
  }
  return new RuntimeDeterminismError(`${RUNTIME_BOOTSTRAP_FAILED} ${detail}`);
}

/** Central transport selection for bootstrap verification (OBS-3G2-B.6.3). */
export function selectBootstrapTransport(bundleRoot: string): BundleTransport {
  return createBundleTransport(bundleRoot);
}

export function formatBootstrapTransportLabel(kind: BundleTransportKind): "FILESYSTEM" | "URL" {
  return kind === "filesystem" ? "FILESYSTEM" : "URL";
}

function shouldEmitBootstrapTransportDiagnostics(): boolean {
  if (typeof __DEV__ !== "undefined" && __DEV__) {
    return true;
  }
  const policy = getRuntimeExecutionPolicy();
  return policy === "development" || policy === "testing";
}

function recordBootstrapTransportDiagnostics(
  diagnostics: BootstrapTransportDiagnostics,
): void {
  lastBootstrapTransportDiagnostics = diagnostics;
  if (!shouldEmitBootstrapTransportDiagnostics()) {
    return;
  }
  console.log(`[Orae] Runtime Bundle root:\n${diagnostics.bundleRoot}`);
  console.log(`[Orae] Transport:\n${diagnostics.transport}`);
  console.log(`[Orae] Verification:\n${diagnostics.verification}`);
}

export function getLastBootstrapTransportDiagnostics(): BootstrapTransportDiagnostics | null {
  return lastBootstrapTransportDiagnostics;
}

/** Resolve Expo bundle using staged assets (Metro require on native, fetch on web). */
export async function resolveExpoRuntimeBundle(options?: {
  repoRoot?: string;
}): Promise<ResolvedRuntimeBundle> {
  if (options?.repoRoot || isNodeTestShell()) {
    return resolveExpoBundle({ repoRoot: options?.repoRoot });
  }

  try {
    // eslint-disable-next-line @typescript-eslint/no-require-imports
    const { Platform } = require("react-native") as { Platform: { OS: string } };
    if (Platform.OS === "web") {
      return loadResolvedRuntimeBundle({
        bundleRoot: resolveExpoBundleRoot(),
        shell: "expo",
      });
    }
  } catch {
    return resolveExpoBundle(options);
  }

  // eslint-disable-next-line @typescript-eslint/no-require-imports
  const {
    readExpoRuntimeBundleText,
  } = require("./ExpoAssetBundleTransport") as typeof import("./ExpoAssetBundleTransport");
  const manifest = JSON.parse(await readExpoRuntimeBundleText("manifest.json"));
  const bundle = buildResolvedRuntimeBundle({
    bundleRoot: resolveExpoBundleRoot(),
    shell: "expo",
    manifest,
  });
  validateResolvedRuntimeBundle(bundle);
  return bundle;
}

/** Resolve bundle for the active or specified shell. */
export async function resolveShellRuntimeBundle(
  options?: BootstrapRuntimeOptions,
): Promise<ResolvedRuntimeBundle> {
  const shell = options?.shell ?? detectRuntimeShell();

  switch (shell) {
    case "expo":
      return resolveExpoRuntimeBundle({ repoRoot: options?.repoRoot });
    case "web":
      if (options?.repoRoot) {
        // eslint-disable-next-line @typescript-eslint/no-require-imports
        const path = require("node:path") as typeof import("node:path");
        const bundleRoot = path.join(
          options.repoRoot,
          "dist",
          "artifacts",
          "frontend",
          "assets",
          "runtime_bundle",
        );
        return loadResolvedRuntimeBundle({ bundleRoot, shell: "web" });
      }
      return resolveWebBundle();
    case "desktop":
      if (options?.repoRoot) {
        // eslint-disable-next-line @typescript-eslint/no-require-imports
        const path = require("node:path") as typeof import("node:path");
        const bundleRoot = path.join(
          options.repoRoot,
          "dist",
          "artifacts",
          "desktop",
          "assets",
          "runtime_bundle",
        );
        return loadResolvedRuntimeBundle({ bundleRoot, shell: "desktop" });
      }
      return resolveDesktopBundle();
    default:
      throw new RuntimeDeterminismError(`${RUNTIME_BOOTSTRAP_FAILED} unknown shell: ${String(shell)}`);
  }
}

/**
 * Shell bootstrap — locate runtime_bundle, validate structure, remember bundle.
 * Throws semantic RuntimeDeterminismError on certified failure paths.
 *
 * Verification always goes through selectBootstrapTransport → createBundleTransport.
 */
export async function bootstrapRuntime(
  options?: BootstrapRuntimeOptions,
): Promise<ResolvedRuntimeBundle> {
  try {
    const shell = options?.shell ?? detectRuntimeShell();
    const bundle = await resolveShellRuntimeBundle(options);
    validateResolvedRuntimeBundle(bundle);

    const transport = selectBootstrapTransport(bundle.bundle_root);
    const mode = getBundleVerificationMode();

    try {
      const verification = await verifyRuntimeBundleIntegrity(bundle, { transport });
      const verificationLabel: BootstrapTransportDiagnostics["verification"] =
        mode === "skip" ? "SKIP" : verification.valid ? "PASS" : "FAIL";
      recordBootstrapTransportDiagnostics({
        bundleRoot: bundle.bundle_root,
        transport: formatBootstrapTransportLabel(transport.kind),
        verification: verificationLabel,
      });
      recordRuntimeAttestation({ bundle, verification, shell });
      bootstrappedRuntimeBundle = bundle;
      return bundle;
    } catch (verifyError) {
      recordBootstrapTransportDiagnostics({
        bundleRoot: bundle.bundle_root,
        transport: formatBootstrapTransportLabel(transport.kind),
        verification: "FAIL",
      });
      throw verifyError;
    }
  } catch (error) {
    bootstrappedRuntimeBundle = null;
    throw wrapBootstrapError(error);
  }
}

/** Initialize RuntimeKernel with an already-resolved bundle (Shell → Runtime boundary). */
export async function initializeRuntimeFromBundle(
  options?: InitializeRuntimeOptions,
): Promise<void> {
  const { getRuntimeKernel } = await import("@/engine/runtime/kernel/RuntimeKernel");
  const runtimeBundle = options?.runtimeBundle ?? bootstrappedRuntimeBundle ?? undefined;
  await getRuntimeKernel().initialize({
    wasmPath: options?.wasmPath,
    runtimeBundle,
  });
}

/**
 * Full shell bootstrap chain: resolve bundle → initialize runtime.
 * Returns null when development/testing allows bootstrap skip.
 */
export async function bootstrapAndInitializeRuntime(
  options?: BootstrapRuntimeOptions & InitializeRuntimeOptions,
): Promise<ResolvedRuntimeBundle | null> {
  const policy = getRuntimeExecutionPolicy();
  let bundle: ResolvedRuntimeBundle | null = null;

  try {
    bundle = await bootstrapRuntime(options);
  } catch (error) {
    if (requiresResolvedRuntimeBundle(policy)) {
      throw error instanceof RuntimeDeterminismError
        ? error
        : new RuntimeDeterminismError(`${RUNTIME_BUNDLE_UNAVAILABLE}`);
    }
  }

  await initializeRuntimeFromBundle({
    runtimeBundle: bundle ?? options?.runtimeBundle ?? undefined,
    wasmPath: options?.wasmPath,
  });

  return bundle;
}

export function getBootstrappedRuntimeBundle(): ResolvedRuntimeBundle | null {
  return bootstrappedRuntimeBundle;
}

export function resetRuntimeBootstrapForTests(): void {
  bootstrappedRuntimeBundle = null;
  lastBootstrapTransportDiagnostics = null;
  resetRuntimeAttestationForTests();
}

/** Filesystem bundle roots for shell parity checks (Node / CI). */
export function resolveShellBundleRootForParity(input: {
  shell: ProductionRuntimeShell;
  repoRoot: string;
}): string {
  // eslint-disable-next-line @typescript-eslint/no-require-imports
  const path = require("node:path") as typeof import("node:path");
  const { shell, repoRoot } = input;
  switch (shell) {
    case "expo":
      return resolveExpoBundleRoot({ repoRoot });
    case "web":
      return path.join(repoRoot, "dist", "artifacts", "frontend", "assets", "runtime_bundle");
    case "desktop":
      return path.join(repoRoot, "dist", "artifacts", "desktop", "assets", "runtime_bundle");
  }
}

export {
  resolveWebBundleRoot,
  resolveDesktopBundleRoot,
  resolveExpoBundleRoot,
  loadRuntimeBundleManifest,
};
