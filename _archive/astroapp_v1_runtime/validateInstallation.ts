/**
 * Phase CLEAN-11 — post-install / startup installation validation (read-only checks).
 * ARCHIVED — Crystallization Phase 01. See README.md.
 */

import { isWasmRuntime } from "@/config/runtimeMode";
import {
  CANONICAL_INSTALL_ROOT_WINDOWS,
  isCanonicalInstallRoot,
  resolveInstallRoot,
  type InstallManifest,
} from "./installRoot";
import { RuntimeDeterminismError } from "@/runtime/runtimeDeterminismError";

export type FrontendProvenance = {
  entry_bundle?: string;
  entry_bundle_sha256?: string;
  dist_tree_sha256?: string;
};

export type InstallationValidationReport = {
  ok: boolean;
  errors: string[];
  entryBundle: string | null;
  entryCount: number | null;
  wasmSha256: string | null;
  installRoot: string | null;
  canonical: boolean;
};

const ENTRY_BUNDLE_RE = /entry-[a-f0-9]{32}\.js/g;

export async function readFrontendProvenance(): Promise<FrontendProvenance> {
  const res = await fetch("/.orae-frontend-provenance.json", { cache: "no-store" });
  if (!res.ok) {
    throw new RuntimeDeterminismError("missing FPR at /.orae-frontend-provenance.json");
  }
  return (await res.json()) as FrontendProvenance;
}

async function sha256Hex(text: string): Promise<string> {
  const data = new TextEncoder().encode(text);
  const digest = await crypto.subtle.digest("SHA-256", data);
  return [...new Uint8Array(digest)].map((b) => b.toString(16).padStart(2, "0")).join("");
}

async function countReferencedEntryBundles(): Promise<{ count: number; names: string[] }> {
  const indexRes = await fetch("/index.html", { cache: "no-store" });
  const entryRes = await readFrontendProvenance();
  const names = new Set<string>();
  if (indexRes.ok) {
    const html = await indexRes.text();
    for (const match of html.match(ENTRY_BUNDLE_RE) ?? []) {
      names.add(match);
    }
  }
  if (entryRes.entry_bundle) {
    names.add(entryRes.entry_bundle);
  }
  return { count: names.size, names: [...names] };
}

function assertManifestMatchesFpr(manifest: InstallManifest, fpr: FrontendProvenance): string[] {
  const errors: string[] = [];
  if (manifest.entry && fpr.entry_bundle && manifest.entry !== fpr.entry_bundle) {
    errors.push(`install manifest entry != FPR entry (${manifest.entry} != ${fpr.entry_bundle})`);
  }
  if (
    manifest.dist_tree_sha256 &&
    fpr.dist_tree_sha256 &&
    manifest.dist_tree_sha256 !== fpr.dist_tree_sha256
  ) {
    errors.push("install manifest dist_tree_sha256 != FPR dist_tree_sha256");
  }
  return errors;
}

/** Validate installed frontend + manifest invariants at runtime. */
export async function validateInstallation(): Promise<InstallationValidationReport> {
  const errors: string[] = [];
  if (!isWasmRuntime()) {
    return {
      ok: true,
      errors: [],
      entryBundle: null,
      entryCount: null,
      wasmSha256: null,
      installRoot: null,
      canonical: false,
    };
  }

  const root = await resolveInstallRoot();
  const manifest = root.manifest;
  const fpr = await readFrontendProvenance();
  const entryBundle = fpr.entry_bundle ?? null;

  if (!root.installRoot) {
    errors.push("install root unresolved");
  } else if (!isCanonicalInstallRoot(root.installRoot)) {
    errors.push(
      `install root is not canonical: ${root.installRoot} (expected ${CANONICAL_INSTALL_ROOT_WINDOWS})`,
    );
  }

  if (manifest) {
    errors.push(...assertManifestMatchesFpr(manifest, fpr));
  } else {
    errors.push("install_manifest.json missing");
  }

  const refs = await countReferencedEntryBundles();
  if (refs.count !== 1) {
    errors.push(`expected exactly one entry bundle reference, found ${refs.count}: ${refs.names.join(", ")}`);
  } else if (entryBundle && refs.names[0] !== entryBundle) {
    errors.push(`HTML entry ref ${refs.names[0]} != FPR ${entryBundle}`);
  }

  if (entryBundle && fpr.entry_bundle_sha256) {
    const entryRes = await fetch(`/_expo/static/js/web/${entryBundle}`, { cache: "no-store" });
    if (!entryRes.ok) {
      errors.push(`executing entry bundle not loadable: ${entryBundle}`);
    } else {
      const source = await entryRes.text();
      const liveSha = await sha256Hex(source);
      if (liveSha !== fpr.entry_bundle_sha256) {
        errors.push("live entry SHA256 != FPR entry_bundle_sha256");
      }
    }
  }

  return {
    ok: errors.length === 0,
    errors,
    entryBundle,
    entryCount: refs.count,
    wasmSha256: manifest?.wasm_sha256 ?? null,
    installRoot: root.installRoot || null,
    canonical: root.canonical,
  };
}

export async function assertValidInstallation(): Promise<InstallationValidationReport> {
  const report = await validateInstallation();
  if (!report.ok) {
    throw new RuntimeDeterminismError(
      `installation validation failed:\n  ${report.errors.join("\n  ")}`,
    );
  }
  return report;
}
