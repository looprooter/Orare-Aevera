/**
 * Phase CLEAN-11 — structured startup execution trace (read-only diagnostics).
 * ARCHIVED — Crystallization Phase 01. See README.md.
 */

import certifiedIdentityDoc from "@/assets/runtime_identity.json";
import { isWasmRuntime } from "@/config/runtimeMode";
import { readFrontendProvenance } from "./validateInstallation";
import { resolveInstallRoot } from "./installRoot";

export type BootstrapTrace = {
  exePath: string | null;
  installRoot: string;
  entryBundle: string | null;
  wasmHash: string | null;
  identityHash: string | null;
  fprSource: string;
  canonical: boolean;
  timestamp: string;
};

export async function collectBootstrapTrace(): Promise<BootstrapTrace> {
  const root = await resolveInstallRoot();
  const lock = certifiedIdentityDoc as {
    frontend_bundle?: string;
    frontend_bundle_sha256?: string;
    engine_wasm_sha256?: string;
  };

  let entryBundle = lock.frontend_bundle ?? null;
  let fprSource = root.manifest?.fpr_source ?? INSTALL_MANIFEST_FPR_SOURCE;

  if (isWasmRuntime()) {
    try {
      const fpr = await readFrontendProvenance();
      entryBundle = fpr.entry_bundle ?? entryBundle;
      fprSource = "/.orae-frontend-provenance.json";
    } catch {
      // leave manifest-derived values
    }
  }

  return {
    exePath: root.exePath,
    installRoot: root.installRoot,
    entryBundle,
    wasmHash: lock.engine_wasm_sha256 ?? root.manifest?.wasm_sha256 ?? null,
    identityHash: lock.frontend_bundle_sha256 ?? null,
    fprSource,
    canonical: root.canonical,
    timestamp: new Date().toISOString(),
  };
}

const INSTALL_MANIFEST_FPR_SOURCE = "/install_manifest.json (embedded FPR pointer)";

/** Emit structured JSON trace once at startup. */
export async function emitBootstrapTrace(): Promise<BootstrapTrace> {
  const trace = await collectBootstrapTrace();
  if (typeof console !== "undefined" && typeof console.info === "function") {
    console.info("[orae-bootstrap-trace]", JSON.stringify(trace));
  }
  return trace;
}
