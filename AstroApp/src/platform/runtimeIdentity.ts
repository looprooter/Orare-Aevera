/**
 * Phase 10.9O — Runtime identity verification and diagnostic reporting.
 * Hard-fail on certified / executing frontend mismatch (no fallback).
 */

import aevaraStateDoc from "@/assets/aevara_state.json";
import certifiedIdentityDoc from "@/assets/runtime_identity.json";
import wasmManifest from "@/assets/wasmManifest.json";
import { isWasmRuntime } from "@/config/runtimeMode";
import { ORAE_FRONTEND_AUTHORITY_MARKER } from "@/lib/frontendAuthorityMarker";
import { AevaranLockError } from "@/platform/aevaraState";

export type RuntimeIdentityReport = {
  certification: "PASS" | "FAIL";
  errors: string[];
  frontendBundle: string | null;
  frontendSha256: string | null;
  executingFrontendSha256: string | null;
  engineWasmSha256: string | null;
  artifactSha256: string | null;
  aevaraStateSha256: string | null;
  distributionLockSha256: string | null;
  releaseCertificateSha256: string | null;
  buildId: string | null;
  engineVersion: string | null;
  calendarVersion: string | null;
  cosmologyVersion: string | null;
  embeddedEntryBundle: string | null;
  authorityMarkerPresent: boolean;
  legacySymbolsAbsent: boolean;
};

type CertifiedIdentity = {
  schema: string;
  build_id?: string;
  frontend_bundle?: string;
  frontend_bundle_sha256?: string;
  frontend_dist_tree_sha256?: string;
  engine_wasm_sha256?: string;
  artifact_pack_version?: string;
  aevara_state_sha256?: string;
  distribution_lock_sha256?: string;
  release_certificate_sha256?: string;
  calendar_version?: string;
  cosmology_version?: string;
  engine_version?: string;
  embedded_entry_bundle?: string;
};

type FrontendProvenance = {
  entry_bundle?: string;
  entry_bundle_sha256?: string;
  dist_tree_sha256?: string;
};

/** Decoded at runtime — must not appear as contiguous literals in the entry bundle. */
function legacyAstUiSymbols(): readonly string[] {
  return [
    atob("ZmluZE5vd0RheUNlbGw="),
    atob("aXNDdXJyZW50RGF5Q2VsbA=="),
    atob("aGlnaGxpZ2h0TWF5YW5BdG9taWNT"),
  ];
}

const CANONICAL_SYMBOLS = ["fetchAstCalendarAt", "calendar.ast", "isTodayCellByOrdinal"] as const;

let verified = false;
let lastReport: RuntimeIdentityReport | null = null;

function certified(): CertifiedIdentity {
  return certifiedIdentityDoc as CertifiedIdentity;
}

async function fetchText(path: string): Promise<string | null> {
  try {
    const res = await fetch(path, { cache: "no-store" });
    if (!res.ok) return null;
    return await res.text();
  } catch {
    return null;
  }
}

async function sha256Hex(text: string): Promise<string> {
  const data = new TextEncoder().encode(text);
  const digest = await crypto.subtle.digest("SHA-256", data);
  return [...new Uint8Array(digest)].map((b) => b.toString(16).padStart(2, "0")).join("");
}

async function loadExecutingFrontendProvenance(): Promise<{
  fpr: FrontendProvenance | null;
  entrySource: string | null;
}> {
  const fprText = await fetchText("/.orae-frontend-provenance.json");
  if (!fprText) {
    return { fpr: null, entrySource: null };
  }
  const fpr = JSON.parse(fprText) as FrontendProvenance;
  const entry = fpr.entry_bundle;
  if (!entry) {
    return { fpr, entrySource: null };
  }
  const entrySource = await fetchText(`/_expo/static/js/web/${entry}`);
  return { fpr, entrySource };
}

export async function collectRuntimeIdentityReport(): Promise<RuntimeIdentityReport> {
  const lock = certified();
  const { fpr, entrySource } = await loadExecutingFrontendProvenance();
  const errors: string[] = [];

  let legacySymbolsAbsent = true;
  let authorityMarkerPresent = false;
  let executingFrontendSha256: string | null = null;

  if (entrySource) {
    executingFrontendSha256 = await sha256Hex(entrySource);
    authorityMarkerPresent = entrySource.includes(ORAE_FRONTEND_AUTHORITY_MARKER);
    for (const sym of legacyAstUiSymbols()) {
      if (entrySource.includes(sym)) {
        legacySymbolsAbsent = false;
        errors.push(`executing bundle contains legacy symbol: ${sym}`);
      }
    }
    for (const sym of CANONICAL_SYMBOLS) {
      if (!entrySource.includes(sym)) {
        errors.push(`executing bundle missing canonical symbol: ${sym}`);
      }
    }
    if (!entrySource.includes(ORAE_FRONTEND_AUTHORITY_MARKER)) {
      errors.push(`executing bundle missing authority marker: ${ORAE_FRONTEND_AUTHORITY_MARKER}`);
    }
  } else if (isWasmRuntime()) {
    errors.push("could not load executing entry bundle from embedded frontend origin");
  }

  const manifest = wasmManifest as {
    wasm_engine_sha256?: string;
    frontend_entry_bundle?: string;
    frontend_entry_bundle_sha256?: string;
  };

  const engineWasmSha256 = manifest.wasm_engine_sha256 ?? null;
  if (engineWasmSha256 !== (aevaraStateDoc as { wasm_sha256?: string }).wasm_sha256) {
    errors.push("bundled wasmManifest SHA != aevara_state wasm_sha256");
  }
  if (engineWasmSha256 !== lock.engine_wasm_sha256) {
    errors.push("engine WASM SHA != certified runtime identity lock");
  }

  if (fpr?.entry_bundle && lock.frontend_bundle && fpr.entry_bundle !== lock.frontend_bundle) {
    errors.push(
      `executing entry bundle ${fpr.entry_bundle} != certified ${lock.frontend_bundle}`,
    );
  }
  if (
    fpr?.entry_bundle_sha256 &&
    lock.frontend_bundle_sha256 &&
    fpr.entry_bundle_sha256 !== lock.frontend_bundle_sha256
  ) {
    errors.push("executing entry SHA != certified frontend entry SHA");
  }
  if (
    executingFrontendSha256 &&
    lock.frontend_bundle_sha256 &&
    executingFrontendSha256 !== lock.frontend_bundle_sha256
  ) {
    errors.push("live entry SHA256 != certified frontend entry SHA256");
  }
  if (
    fpr?.dist_tree_sha256 &&
    lock.frontend_dist_tree_sha256 &&
    fpr.dist_tree_sha256 !== lock.frontend_dist_tree_sha256
  ) {
    errors.push("executing FPR dist tree != certified dist tree");
  }

  const report: RuntimeIdentityReport = {
    certification: errors.length === 0 ? "PASS" : "FAIL",
    errors,
    frontendBundle: fpr?.entry_bundle ?? lock.frontend_bundle ?? null,
    frontendSha256: lock.frontend_bundle_sha256 ?? null,
    executingFrontendSha256,
    engineWasmSha256,
    artifactSha256: lock.artifact_pack_version ?? null,
    aevaraStateSha256: lock.aevara_state_sha256 ?? null,
    distributionLockSha256: lock.distribution_lock_sha256 ?? null,
    releaseCertificateSha256: lock.release_certificate_sha256 ?? null,
    buildId: lock.build_id ?? null,
    engineVersion: lock.engine_version ?? null,
    calendarVersion: lock.calendar_version ?? null,
    cosmologyVersion: lock.cosmology_version ?? null,
    embeddedEntryBundle: lock.embedded_entry_bundle ?? fpr?.entry_bundle ?? null,
    authorityMarkerPresent,
    legacySymbolsAbsent,
  };

  lastReport = report;
  return report;
}

export function getLastRuntimeIdentityReport(): RuntimeIdentityReport | null {
  return lastReport;
}

/** Verify executing frontend matches certified lock — throws AevaranLockError on mismatch. */
export async function verifyRuntimeIdentity(): Promise<RuntimeIdentityReport> {
  if (!isWasmRuntime()) {
    return collectRuntimeIdentityReport();
  }
  if (verified && lastReport?.certification === "PASS") {
    return lastReport;
  }

  const report = await collectRuntimeIdentityReport();
  if (report.certification !== "PASS") {
    throw new AevaranLockError(
      `Runtime identity verification failed:\n  ${report.errors.join("\n  ")}`,
    );
  }
  verified = true;
  return report;
}

export function resetRuntimeIdentityVerificationForTests(): void {
  verified = false;
  lastReport = null;
}
