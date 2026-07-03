/**
 * Phase CLEAN-11 — single canonical install root resolution (desktop production).
 * ARCHIVED — Crystallization Phase 01. See README.md.
 */

import { isWasmRuntime } from "@/config/runtimeMode";
import { RuntimeDeterminismError } from "@/runtime/runtimeDeterminismError";

export const CANONICAL_INSTALL_ROOT_WINDOWS = "C:\\Program Files\\Orae Aevara";

export const INSTALL_MANIFEST_FILENAME = "install_manifest.json";
export const INSTALL_MANIFEST_URL = `/${INSTALL_MANIFEST_FILENAME}`;

export type InstallManifest = {
  schema: string;
  entry: string;
  wasm_sha256: string;
  dist_tree_sha256: string;
  install_root: string;
  build_id: string;
  timestamp: string;
  launcher_exe?: string;
  tauri_exe?: string;
  fpr_source?: string;
};

export type InstallRootResolution = {
  installRoot: string;
  canonical: boolean;
  production: boolean;
  manifest: InstallManifest | null;
  exePath: string | null;
};

const NON_CANONICAL_MARKERS = [
  "/dist/test_install",
  "/dist/desktop-tauri",
  "/dist/oraeaevara_staging",
  "/dist/oraeaevara_staging",
  "\\dist\\test_install",
  "\\dist\\desktop-tauri",
  "\\dist\\oraeaevara_staging",
  "/code/oraeaevara/dist/",
  "\\code\\oraeaevara\\dist\\",
] as const;

let cachedResolution: InstallRootResolution | null = null;
let detectedRoots: Set<string> = new Set();

function normalizePath(path: string): string {
  return path.replace(/\//g, "\\").replace(/\\+$/, "").toLowerCase();
}

function canonicalWindowsRoot(): string {
  return normalizePath(CANONICAL_INSTALL_ROOT_WINDOWS);
}

/** True when path resolves to the single production install root under Program Files. */
export function isCanonicalInstallRoot(path: string): boolean {
  const normalized = normalizePath(path);
  if (normalized !== canonicalWindowsRoot()) {
    return false;
  }
  return normalized.includes("\\program files\\");
}

function isExplicitlyNonCanonical(path: string): boolean {
  const normalized = normalizePath(path);
  if (isCanonicalInstallRoot(path)) {
    return false;
  }
  for (const marker of NON_CANONICAL_MARKERS) {
    if (normalized.includes(normalizePath(marker))) {
      return true;
    }
  }
  if (normalized.includes("\\dist\\")) {
    return true;
  }
  if (normalized.includes("\\users\\") && normalized.includes("\\code\\")) {
    return true;
  }
  return false;
}

async function fetchInstallManifest(): Promise<InstallManifest | null> {
  try {
    const res = await fetch(INSTALL_MANIFEST_URL, { cache: "no-store" });
    if (!res.ok) {
      return null;
    }
    return (await res.json()) as InstallManifest;
  } catch {
    return null;
  }
}

function inferExePath(manifest: InstallManifest | null): string | null {
  if (manifest?.launcher_exe) {
    return manifest.launcher_exe;
  }
  if (manifest?.install_root) {
    return `${manifest.install_root}\\OraeAevara.exe`;
  }
  return null;
}

function registerDetectedRoot(path: string): void {
  const normalized = normalizePath(path);
  if (!normalized) {
    return;
  }
  detectedRoots.add(normalized);
  if (detectedRoots.size > 1 && isWasmRuntime()) {
    const roots = [...detectedRoots].join(", ");
    throw new RuntimeDeterminismError(
      `multiple install roots detected — runtime determinism violated: ${roots}`,
    );
  }
}

/**
 * Resolve the active install root for the current process.
 * Production wasm/desktop builds require the canonical Program Files root.
 */
export async function resolveInstallRoot(): Promise<InstallRootResolution> {
  if (cachedResolution) {
    return cachedResolution;
  }

  const manifest = await fetchInstallManifest();
  const manifestRoot = manifest?.install_root ?? null;
  const exePath = inferExePath(manifest);

  if (manifestRoot) {
    registerDetectedRoot(manifestRoot);
  }

  const production = isWasmRuntime();
  let installRoot = manifestRoot ?? "";
  let canonical = installRoot ? isCanonicalInstallRoot(installRoot) : false;

  if (production && manifestRoot) {
    if (isExplicitlyNonCanonical(manifestRoot)) {
      throw new RuntimeDeterminismError(
        `non-canonical install root rejected: ${manifestRoot} (expected ${CANONICAL_INSTALL_ROOT_WINDOWS})`,
      );
    }
    if (!canonical) {
      throw new RuntimeDeterminismError(
        `install root is not canonical: ${manifestRoot} (expected ${CANONICAL_INSTALL_ROOT_WINDOWS})`,
      );
    }
    if (
      manifest?.schema &&
      manifest.schema !== "orae-install-manifest/v1"
    ) {
      throw new RuntimeDeterminismError(
        `invalid install manifest schema: ${manifest.schema}`,
      );
    }
  }

  if (!installRoot && production) {
    throw new RuntimeDeterminismError(
      "install_manifest.json missing — cannot resolve canonical install root",
    );
  }

  cachedResolution = {
    installRoot,
    canonical,
    production,
    manifest,
    exePath,
  };
  return cachedResolution;
}

export function resetInstallRootCacheForTests(): void {
  cachedResolution = null;
  detectedRoots = new Set();
}
