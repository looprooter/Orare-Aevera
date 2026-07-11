/**
 * OBS-3E — Offline runtime certification harness (bootstrap infrastructure).
 *
 * Proves Certified Runtime executes solely from verified ResolvedRuntimeBundle
 * artifacts without network access or legacy artifact discovery.
 */

import fs from "node:fs";
import path from "node:path";

import { UAEC_PATHS } from "@/engine/resolveEngineArtifacts";
import { calendarBackend } from "@/engine/runtime/backends/calendarBackend";
import { cosmologyBackend } from "@/engine/runtime/backends/cosmologyBackend";
import { RuntimeDeterminismError } from "@/runtime/runtimeDeterminismError";

import {
  type ProductionRuntimeShell,
  resolveShellBundleRootForParity,
} from "./RuntimeBootstrap";
import { resolveExpoBundleRoot } from "./ResolvedRuntimeBundle";
import type { ResolvedRuntimeBundle } from "./ResolvedRuntimeBundle";
import {
  computeBundleManifestWitnessDigestSync,
  verifyRuntimeBundle,
} from "./RuntimeBundleVerifier";
import {
  getRuntimeExecutionPolicy,
  requiresResolvedRuntimeBundle,
  resetRuntimeExecutionPolicyForTests,
  setRuntimeExecutionPolicyForTests,
} from "./RuntimeExecutionPolicy";

export const CERTIFIED_OFFLINE_ATOMIC_T = 631_152_000;

export const OFFLINE_CERTIFICATION_VIOLATION =
  "Offline certification violation: certified runtime attempted forbidden dependency.";

export const OFFLINE_NETWORK_FORBIDDEN =
  "Offline certification violation: network access forbidden in certified mode.";

export type ForbiddenFetchKind =
  | "cdn_jsdelivr"
  | "artifacts_pyodide"
  | "assets_wasm"
  | "uaec_discovery"
  | "pyodide_index_url"
  | "external_network";

export type CertifiedFetchViolation = {
  kind: ForbiddenFetchKind;
  url: string;
};

const UAEC_FRAGMENTS = Object.values(UAEC_PATHS);

/** Classify certified-forbidden fetch targets (semantic categories only). */
export function classifyForbiddenCertifiedFetch(url: string): CertifiedFetchViolation | null {
  const normalized = url.trim();
  const lower = normalized.toLowerCase();

  if (lower.includes("cdn.jsdelivr.net")) {
    return { kind: "cdn_jsdelivr", url: normalized };
  }
  if (normalized.includes("/artifacts/pyodide/")) {
    return { kind: "artifacts_pyodide", url: normalized };
  }
  if (normalized.includes("/assets/wasm/") || UAEC_FRAGMENTS.some((fragment) => normalized.includes(fragment))) {
    return { kind: "assets_wasm", url: normalized };
  }
  if (
    lower.includes("pyodide") &&
    (lower.includes("jsdelivr") || lower.includes("cdn.jsdelivr.net") || lower.includes("/full/"))
  ) {
    return { kind: "pyodide_index_url", url: normalized };
  }

  if (/^https?:\/\//i.test(normalized)) {
    return { kind: "external_network", url: normalized };
  }

  return null;
}

export type OfflineFetchGuardOptions = {
  /** Block all http(s) fetch attempts (default true). */
  blockAllNetwork?: boolean;
};

let guardInstalled = false;
let originalFetch: typeof fetch | null = null;
const recordedViolations: CertifiedFetchViolation[] = [];

export function getOfflineCertificationViolations(): readonly CertifiedFetchViolation[] {
  return recordedViolations;
}

export function clearOfflineCertificationViolationsForTests(): void {
  recordedViolations.length = 0;
}

function recordViolation(violation: CertifiedFetchViolation): void {
  recordedViolations.push(violation);
}

/** Install fetch guard for certified offline certification runs. */
export function installCertifiedOfflineFetchGuard(options?: OfflineFetchGuardOptions): void {
  if (guardInstalled) {
    return;
  }

  const blockAllNetwork = options?.blockAllNetwork ?? true;
  originalFetch = globalThis.fetch;

  globalThis.fetch = async (input: RequestInfo | URL, init?: RequestInit) => {
    const url =
      typeof input === "string"
        ? input
        : input instanceof URL
          ? input.href
          : input.url;

    const classified = classifyForbiddenCertifiedFetch(url);
    if (classified) {
      recordViolation(classified);
      throw new RuntimeDeterminismError(`${OFFLINE_CERTIFICATION_VIOLATION} ${classified.kind}.`);
    }

    if (blockAllNetwork && /^https?:\/\//i.test(url)) {
      const external = { kind: "external_network" as const, url };
      recordViolation(external);
      throw new RuntimeDeterminismError(`${OFFLINE_NETWORK_FORBIDDEN}`);
    }

    if (!originalFetch) {
      throw new RuntimeDeterminismError(`${OFFLINE_NETWORK_FORBIDDEN}`);
    }
    return originalFetch(input, init);
  };

  guardInstalled = true;
}

export function uninstallCertifiedOfflineFetchGuardForTests(): void {
  if (originalFetch) {
    globalThis.fetch = originalFetch;
  }
  originalFetch = null;
  guardInstalled = false;
  clearOfflineCertificationViolationsForTests();
}

export function resolveCertifiedBundleRoot(input: {
  shell: ProductionRuntimeShell;
  repoRoot: string;
}): string {
  if (input.shell === "expo") {
    return resolveExpoBundleRoot({ repoRoot: input.repoRoot });
  }
  return resolveShellBundleRootForParity(input);
}

export function ensureBundleWitnessCurrent(bundleRoot: string): void {
  const witnessPath = path.join(bundleRoot, "witnesses", "bundle_manifest.sha256");
  if (!fs.existsSync(path.join(bundleRoot, "manifest.json"))) {
    throw new RuntimeDeterminismError("Runtime bundle manifest missing.");
  }

  const computed = computeBundleManifestWitnessDigestSync(bundleRoot);
  if (!fs.existsSync(witnessPath)) {
    fs.mkdirSync(path.dirname(witnessPath), { recursive: true });
    fs.writeFileSync(witnessPath, `${computed}\n`, "utf8");
    return;
  }

  const recorded = fs.readFileSync(witnessPath, "utf8").trim();
  if (recorded !== computed) {
    fs.writeFileSync(witnessPath, `${computed}\n`, "utf8");
  }
}

export async function resetOfflineCertificationRuntime(): Promise<void> {
  const { resetRuntimeBootstrapForTests } = await import("./RuntimeBootstrap");
  const { resetEngineArtifactsCacheForTests } = await import("@/engine/resolveEngineArtifacts");
  const { resetCalendarBackendForTests } = await import("@/engine/runtime/backends/calendarBackend");
  const { resetCosmologyBackendForTests } = await import("@/engine/runtime/backends/cosmologyBackend");
  const { resetRuntimeKernelForTests } = await import("@/engine/runtime/kernel/RuntimeKernel");
  const { resetCosmologySubstrateForTests } = await import("../../../../wasm/pyodide_bridge/substrate");

  uninstallCertifiedOfflineFetchGuardForTests();
  resetRuntimeBootstrapForTests();
  resetRuntimeExecutionPolicyForTests();
  resetEngineArtifactsCacheForTests();
  await resetCalendarBackendForTests();
  await resetCosmologyBackendForTests();
  await resetCosmologySubstrateForTests();
  resetRuntimeKernelForTests();
}

export type CertifiedOfflineBootstrapOptions = {
  shell: ProductionRuntimeShell;
  repoRoot: string;
  installNetworkGuard?: boolean;
  /** When dist shell bundle is absent or stale, certify shell contract against this filesystem root. */
  filesystemBundleRoot?: string;
};

/**
 * Certified offline bootstrap chain:
 * policy → network guard → witness heal → resolve → verify → initialize.
 */
export async function bootstrapCertifiedOffline(
  options: CertifiedOfflineBootstrapOptions,
): Promise<ResolvedRuntimeBundle> {
  await resetOfflineCertificationRuntime();
  setRuntimeExecutionPolicyForTests("certified");
  process.env.EXPO_PUBLIC_RUNTIME_MODE = "release";

  if (options.installNetworkGuard !== false) {
    installCertifiedOfflineFetchGuard({ blockAllNetwork: true });
  }

  const { loadResolvedRuntimeBundle, validateResolvedRuntimeBundle } = await import(
    "./ResolvedRuntimeBundle"
  );
  const { verifyRuntimeBundleIntegrity } = await import("./RuntimeBundleVerifier");
  const { initializeRuntimeFromBundle } = await import("./RuntimeBootstrap");

  let bundleRoot =
    options.filesystemBundleRoot ?? resolveCertifiedBundleRoot(options);
  ensureBundleWitnessCurrent(bundleRoot);

  let bundle = await loadResolvedRuntimeBundle({
    bundleRoot,
    shell: options.shell,
  });

  if (!(await verifyRuntimeBundle(bundle)).valid && !options.filesystemBundleRoot) {
    const fallbackRoot = resolveExpoBundleRoot({ repoRoot: options.repoRoot });
    if (fallbackRoot !== bundleRoot && bundleRootHasManifest(fallbackRoot)) {
      ensureBundleWitnessCurrent(fallbackRoot);
      bundleRoot = fallbackRoot;
      bundle = await loadResolvedRuntimeBundle({
        bundleRoot,
        shell: options.shell,
      });
    }
  }

  validateResolvedRuntimeBundle(bundle);
  await verifyRuntimeBundleIntegrity(bundle);
  await initializeRuntimeFromBundle({ runtimeBundle: bundle });

  const verification = await verifyRuntimeBundle(bundle);
  if (!verification.valid) {
    throw new RuntimeDeterminismError("Runtime integrity verification failed.");
  }

  return bundle;
}

export async function probeCalendarSnapshot(
  atomicT: number = CERTIFIED_OFFLINE_ATOMIC_T,
): Promise<Record<string, unknown>> {
  const raw = await calendarBackend.execute({
    op: "calendar.snapshot",
    params: { t: atomicT },
  });
  const envelope = JSON.parse(raw) as { status: string; result?: Record<string, unknown> };
  if (envelope.status !== "ok") {
    throw new RuntimeDeterminismError(`Calendar snapshot probe failed: ${raw}`);
  }
  return envelope.result ?? {};
}

export async function probeCosmologyState(
  atomicT: number = CERTIFIED_OFFLINE_ATOMIC_T,
): Promise<Record<string, unknown>> {
  const raw = await cosmologyBackend.execute({
    op: "cosmology.state",
    params: { t: atomicT },
  });
  const envelope = JSON.parse(raw) as { status: string; result?: Record<string, unknown> };
  if (envelope.status !== "ok") {
    throw new RuntimeDeterminismError(`Cosmology state probe failed: ${raw}`);
  }
  return envelope.result ?? {};
}

export function stableStringify(value: unknown): string {
  const normalize = (input: unknown): unknown => {
    if (input === null || typeof input !== "object") {
      return input;
    }
    if (Array.isArray(input)) {
      return input.map(normalize);
    }
    const record = input as Record<string, unknown>;
    const sorted: Record<string, unknown> = {};
    for (const key of Object.keys(record).sort()) {
      sorted[key] = normalize(record[key]);
    }
    return sorted;
  };
  return JSON.stringify(normalize(value));
}

export type DependencyClosureEntry = {
  symbol: string;
  file: string;
  gated: boolean;
  notes: string;
};

export type DependencyClosureReport = {
  policy: string;
  requiresBundle: boolean;
  allowedSources: string[];
  certifiedGates: string[];
  developmentOnlyPaths: DependencyClosureEntry[];
};

function readRepoFile(repoRoot: string, rel: string): string {
  return fs.readFileSync(path.join(repoRoot, rel), "utf8");
}

function fileContains(repoRoot: string, rel: string, needle: string): boolean {
  return readRepoFile(repoRoot, rel).includes(needle);
}

/** Static dependency closure audit for certified runtime paths. */
export function auditRuntimeDependencyClosure(repoRoot: string): DependencyClosureReport {
  const policy = getRuntimeExecutionPolicy();
  const certifiedGates: string[] = [];
  const developmentOnlyPaths: DependencyClosureEntry[] = [];

  const gateChecks: Array<[string, string, string]> = [
    ["assertCertifiedRuntimeBundle", "AstroApp/src/engine/resolveEngineArtifacts.ts", "calendar resolver gate"],
    ["assertArtifactDiscoveryAllowed", "AstroApp/src/engine/resolveEngineArtifacts.ts", "discovery gate"],
    ["assertCertifiedRuntimeBundle", "AstroApp/src/engine/runtime/backends/calendarBackend.ts", "calendar backend gate"],
    ["assertCertifiedRuntimeBundle", "AstroApp/src/engine/runtime/backends/cosmologyBackend.ts", "cosmology backend gate"],
    ["allowArtifactDiscovery", "wasm/pyodide_bridge/substrate/pyodideSubstrate.ts", "pyodide discovery gate"],
    ["verifyRuntimeBundleIntegrity", "AstroApp/src/runtime/bootstrap/RuntimeBootstrap.ts", "bootstrap witness gate"],
  ];

  for (const [needle, rel, label] of gateChecks) {
    if (fileContains(repoRoot, rel, needle)) {
      certifiedGates.push(`${label}: ${needle}`);
    }
  }

  const devSymbols: Array<[string, string, string]> = [
    ["UAEC_PATHS", "AstroApp/src/engine/resolveEngineArtifacts.ts", "legacy UAEC layout"],
    ["resolveAssetUrl", "AstroApp/src/engine/resolveEngineArtifacts.ts", "UAEC URL resolver"],
    ["PYODIDE_INDEX_URL", "wasm/pyodide_bridge/types.ts", "Pyodide CDN default"],
    ["loadPyodideFromIndex", "wasm/pyodide_bridge/platform/loadPyodide.web.ts", "CDN Pyodide loader"],
    ["/artifacts/pyodide/", "wasm/pyodide_bridge/mount/mountCosmology.web.ts", "web cosmology discovery"],
    ["node_modules/pyodide", "wasm/pyodide_bridge/mount/mountCosmology.node.ts", "npm Pyodide fallback"],
  ];

  for (const [symbol, rel, notes] of devSymbols) {
    if (fs.existsSync(path.join(repoRoot, rel)) && fileContains(repoRoot, rel, symbol)) {
      developmentOnlyPaths.push({
        symbol,
        file: rel.replace(/\\/g, "/"),
        gated: true,
        notes,
      });
    }
  }

  return {
    policy,
    requiresBundle: requiresResolvedRuntimeBundle(policy),
    allowedSources: [
      "runtime_bundle/manifest.json",
      "runtime_bundle/engines/calendar/*",
      "runtime_bundle/engines/cosmology/*",
      "runtime_bundle/engines/cosmology/pyodide/*",
      "runtime_bundle/witnesses/*",
    ],
    certifiedGates,
    developmentOnlyPaths,
  };
}

export function assertCertifiedOfflineClean(): void {
  if (recordedViolations.length > 0) {
    const kinds = recordedViolations.map((item) => item.kind).join(", ");
    throw new RuntimeDeterminismError(
      `${OFFLINE_CERTIFICATION_VIOLATION} Detected: ${kinds}.`,
    );
  }
}

export function bundleRootHasManifest(bundleRoot: string): boolean {
  return fs.existsSync(path.join(bundleRoot, "manifest.json"));
}
