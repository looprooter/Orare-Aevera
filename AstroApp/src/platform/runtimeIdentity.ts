/**
 * Crystallization Phase 01 — diagnostics-only bundle report.
 *
 * NOT used for startup gating. Installer V2 owns install_manifest, FPR, and
 * sealed runtime_identity.json at the distribution layer.
 */

import aevaraStateDoc from "@/assets/aevara_state.json";
import wasmManifest from "@/assets/wasmManifest.json";
import { checkAevaranLockState } from "@/platform/aevaraState";
import { ORAE_FRONTEND_AUTHORITY_MARKER } from "@/lib/frontendAuthorityMarker";

export type RuntimeIdentityReport = {
  certification: "PASS" | "FAIL";
  errors: string[];
  engineWasmSha256: string | null;
  aevaraStateSha256: string | null;
  calendarVersion: string | null;
  cosmologyVersion: string | null;
  engineContractVersion: string | null;
  executingFrontendSha256: string | null;
  authorityMarkerPresent: boolean;
  legacySymbolsAbsent: boolean;
};

const CANONICAL_SYMBOLS = ["fetchAstCalendarAt", "calendar.ast", "isTodayCellByOrdinal"] as const;

let lastReport: RuntimeIdentityReport | null = null;

function legacyAstUiSymbols(): readonly string[] {
  return [
    atob("ZmluZE5vd0RheUNlbGw="),
    atob("aXNDdXJyZW50RGF5Q2VsbA=="),
    atob("aGlnaGxpZ2h0TWF5YW5BdG9taWNT"),
  ];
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

async function loadExecutingEntrySource(): Promise<string | null> {
  const indexHtml = await fetchText("/index.html");
  if (!indexHtml) {
    return null;
  }
  const match = indexHtml.match(/entry-[a-f0-9]{32}\.js/);
  if (!match) {
    return null;
  }
  return fetchText(`/_expo/static/js/web/${match[0]}`);
}

export async function collectRuntimeIdentityReport(): Promise<RuntimeIdentityReport> {
  const errors: string[] = [];
  const lockStatus = checkAevaranLockState();
  errors.push(...lockStatus.warnings);

  const state = aevaraStateDoc as {
    wasm_sha256?: string;
    calendar_model_id?: string;
    cosmology_version?: string;
    engine_contract_version?: string;
  };

  const engineWasmSha256 = wasmManifest.wasm_engine_sha256 ?? null;
  if (engineWasmSha256 !== state.wasm_sha256) {
    errors.push("bundled wasmManifest SHA != aevara_state wasm_sha256");
  }

  const entrySource = await loadExecutingEntrySource();
  let executingFrontendSha256: string | null = null;
  let authorityMarkerPresent = false;
  let legacySymbolsAbsent = true;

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
    if (!authorityMarkerPresent) {
      errors.push(`executing bundle missing authority marker: ${ORAE_FRONTEND_AUTHORITY_MARKER}`);
    }
  }

  const report: RuntimeIdentityReport = {
    certification: errors.length === 0 ? "PASS" : "FAIL",
    errors,
    engineWasmSha256,
    aevaraStateSha256: state.wasm_sha256 ?? null,
    calendarVersion: state.calendar_model_id ?? null,
    cosmologyVersion: state.cosmology_version ?? null,
    engineContractVersion: state.engine_contract_version ?? null,
    executingFrontendSha256,
    authorityMarkerPresent,
    legacySymbolsAbsent,
  };

  lastReport = report;
  return report;
}

export function getLastRuntimeIdentityReport(): RuntimeIdentityReport | null {
  return lastReport;
}

/** Diagnostics alias — never throws; startup must not depend on this. */
export async function verifyRuntimeIdentity(): Promise<RuntimeIdentityReport> {
  return collectRuntimeIdentityReport();
}

export function resetRuntimeIdentityVerificationForTests(): void {
  lastReport = null;
}
