/**
 * OBS-3DF / OBS-3G2-B.6 — Runtime bundle witness verification (bootstrap layer only).
 *
 * Proves bundle identity and member integrity before RuntimeKernel initialization.
 * Verification is transport-independent: filesystem and URL roots use the same
 * witness algorithm over identical byte streams.
 */

import { RuntimeDeterminismError } from "@/runtime/runtimeDeterminismError";

import {
  compareBundleRelativePaths,
  createBundleTransport,
  type BundleTransport,
} from "./BundleTransport";
import {
  BUNDLE_MANIFEST_FILENAME,
  BUNDLE_WITNESS_FILENAME,
  type ResolvedRuntimeBundle,
} from "./ResolvedRuntimeBundle";
import {
  getBundleVerificationMode,
  RUNTIME_BUNDLE_INTEGRITY_FAILURE,
  RUNTIME_BUNDLE_WITNESS_MISSING,
  RUNTIME_INTEGRITY_VERIFICATION_FAILED,
  BUNDLE_IDENTITY_MISMATCH,
  PYODIDE_RUNTIME_PROVENANCE_MISMATCH,
  type BundleVerificationMode,
} from "./RuntimeExecutionPolicy";

export const BUNDLE_WITNESS_REL = `witnesses/${BUNDLE_WITNESS_FILENAME}`;
const BUNDLE_WITNESS_EXCLUDE_RELS = new Set([BUNDLE_WITNESS_FILENAME, BUNDLE_WITNESS_REL]);

export type RuntimeBundleVerificationSuccess = {
  valid: true;
  bundleId: string;
  verifiedFiles: string[];
  witnessSummary: {
    bundle_manifest_sha256: string;
    calendar_members: number;
    cosmology_package: string;
    pyodide_files: number;
  };
};

export type RuntimeBundleVerificationFailure = {
  valid: false;
  failures: string[];
};

export type RuntimeBundleVerificationResult =
  | RuntimeBundleVerificationSuccess
  | RuntimeBundleVerificationFailure;

type PyodideProvenanceRecord = {
  schema?: string;
  version?: string;
  files?: Array<{ name?: string; sha256?: string }>;
};

function toHex(buffer: ArrayBuffer | Uint8Array): string {
  const bytes = buffer instanceof Uint8Array ? buffer : new Uint8Array(buffer);
  let out = "";
  for (let i = 0; i < bytes.length; i += 1) {
    out += bytes[i]!.toString(16).padStart(2, "0");
  }
  return out;
}

/** Portable SHA-256 — Web Crypto or Node crypto. */
export async function sha256Bytes(data: Uint8Array): Promise<string> {
  const subtle = globalThis.crypto?.subtle;
  if (subtle) {
    const digest = await subtle.digest("SHA-256", data.slice());
    return toHex(digest);
  }
  // eslint-disable-next-line @typescript-eslint/no-require-imports
  const nodeCrypto = require("node:crypto") as typeof import("node:crypto");
  return nodeCrypto.createHash("sha256").update(Buffer.from(data)).digest("hex");
}

function concatChunks(chunks: Uint8Array[]): Uint8Array {
  let total = 0;
  for (const chunk of chunks) {
    total += chunk.length;
  }
  const out = new Uint8Array(total);
  let offset = 0;
  for (const chunk of chunks) {
    out.set(chunk, offset);
    offset += chunk.length;
  }
  return out;
}

function encodeUtf8(text: string): Uint8Array {
  return new TextEncoder().encode(text);
}

/**
 * Mirrors buildlib/runtime_bundle.py bind_witnesses() digest input.
 * Transport supplies bytes; algorithm is storage-independent.
 */
export async function computeBundleManifestWitnessDigest(
  bundleRoot: string,
  transport?: BundleTransport,
): Promise<string> {
  const tx = transport ?? createBundleTransport(bundleRoot);
  const manifestBytes = await tx.readBytes(BUNDLE_MANIFEST_FILENAME);
  const chunks: Uint8Array[] = [];

  chunks.push(
    concatChunks([
      encodeUtf8(BUNDLE_MANIFEST_FILENAME),
      new Uint8Array([0]),
      manifestBytes,
      new Uint8Array([0]),
    ]),
  );

  const files = await tx.listFiles();
  for (const rel of files) {
    if (BUNDLE_WITNESS_EXCLUDE_RELS.has(rel)) {
      continue;
    }
    const content = await tx.readBytes(rel);
    chunks.push(
      concatChunks([encodeUtf8(rel), new Uint8Array([0]), content, new Uint8Array([0])]),
    );
  }

  return sha256Bytes(concatChunks(chunks));
}

/** Sync filesystem helper for Node rebind/tests — same algorithm as async path. */
export function computeBundleManifestWitnessDigestSync(bundleRoot: string): string {
  // eslint-disable-next-line @typescript-eslint/no-require-imports
  const fs = require("node:fs") as typeof import("node:fs");
  // eslint-disable-next-line @typescript-eslint/no-require-imports
  const path = require("node:path") as typeof import("node:path");
  // eslint-disable-next-line @typescript-eslint/no-require-imports
  const nodeCrypto = require("node:crypto") as typeof import("node:crypto");

  const collectRels = (dir: string): string[] => {
    const out: string[] = [];
    for (const entry of fs.readdirSync(dir, { withFileTypes: true })) {
      const full = path.join(dir, entry.name);
      if (entry.isDirectory()) {
        out.push(...collectRels(full));
      } else if (entry.isFile()) {
        out.push(path.relative(bundleRoot, full).split(path.sep).join("/"));
      }
    }
    return out.sort(compareBundleRelativePaths);
  };

  const manifestPath = path.join(bundleRoot, BUNDLE_MANIFEST_FILENAME);
  const parts: Buffer[] = [];
  parts.push(
    Buffer.concat([
      Buffer.from(BUNDLE_MANIFEST_FILENAME, "utf8"),
      Buffer.from([0]),
      fs.readFileSync(manifestPath),
      Buffer.from([0]),
    ]),
  );
  for (const rel of collectRels(bundleRoot)) {
    if (BUNDLE_WITNESS_EXCLUDE_RELS.has(rel)) {
      continue;
    }
    parts.push(
      Buffer.concat([
        Buffer.from(rel, "utf8"),
        Buffer.from([0]),
        fs.readFileSync(path.join(bundleRoot, ...rel.split("/"))),
        Buffer.from([0]),
      ]),
    );
  }
  return nodeCrypto.createHash("sha256").update(Buffer.concat(parts)).digest("hex");
}

async function verifyBundleManifestWitness(
  bundle: ResolvedRuntimeBundle,
  transport: BundleTransport,
  failures: string[],
  verifiedFiles: string[],
): Promise<void> {
  const witnessRel = BUNDLE_WITNESS_REL;
  if (!(await transport.exists(witnessRel))) {
    failures.push(RUNTIME_BUNDLE_WITNESS_MISSING);
    return;
  }

  verifiedFiles.push(witnessRel);
  const recorded = (await transport.readText(witnessRel)).trim();
  const computed = await computeBundleManifestWitnessDigest(bundle.bundle_root, transport);
  if (recorded !== computed) {
    failures.push(BUNDLE_IDENTITY_MISMATCH);
  }
}

async function verifyCalendarMembers(
  bundle: ResolvedRuntimeBundle,
  transport: BundleTransport,
  failures: string[],
  verifiedFiles: string[],
): Promise<void> {
  const expectedShas = bundle.manifest.engines.calendar.file_shas;
  const members = bundle.manifest.engines.calendar.members ?? Object.keys(expectedShas);

  for (const member of members) {
    const rel = `engines/calendar/${member}`;
    if (!(await transport.exists(rel))) {
      failures.push(RUNTIME_BUNDLE_INTEGRITY_FAILURE);
      continue;
    }
    verifiedFiles.push(rel);
    const expected = expectedShas[member];
    if (!expected) {
      failures.push(RUNTIME_BUNDLE_INTEGRITY_FAILURE);
      continue;
    }
    const live = await sha256Bytes(await transport.readBytes(rel));
    if (live !== expected) {
      failures.push(RUNTIME_BUNDLE_INTEGRITY_FAILURE);
    }
  }
}

async function verifyCosmologyPackage(
  bundle: ResolvedRuntimeBundle,
  transport: BundleTransport,
  failures: string[],
  verifiedFiles: string[],
): Promise<void> {
  const name = bundle.manifest.engines.cosmology.scientific_package.name;
  const rel = `engines/cosmology/${name}`;
  if (!(await transport.exists(rel))) {
    failures.push(RUNTIME_BUNDLE_INTEGRITY_FAILURE);
    return;
  }
  verifiedFiles.push(rel);
  const expected = bundle.manifest.engines.cosmology.scientific_package.sha256;
  const live = await sha256Bytes(await transport.readBytes(rel));
  if (live !== expected) {
    failures.push(RUNTIME_BUNDLE_INTEGRITY_FAILURE);
  }
}

async function verifyPyodideProvenance(
  bundle: ResolvedRuntimeBundle,
  transport: BundleTransport,
  failures: string[],
  verifiedFiles: string[],
): Promise<number> {
  // Prefer relative path from manifest for transport portability.
  const provenanceRel = bundle.manifest.engines.cosmology.interpreter.witness_ref;

  if (!(await transport.exists(provenanceRel))) {
    failures.push(PYODIDE_RUNTIME_PROVENANCE_MISMATCH);
    return 0;
  }

  verifiedFiles.push(provenanceRel);

  let record: PyodideProvenanceRecord;
  try {
    record = JSON.parse(await transport.readText(provenanceRel)) as PyodideProvenanceRecord;
  } catch {
    failures.push(PYODIDE_RUNTIME_PROVENANCE_MISMATCH);
    return 0;
  }

  const slash = provenanceRel.lastIndexOf("/");
  const pyodidePrefix = slash >= 0 ? provenanceRel.slice(0, slash + 1) : "engines/cosmology/pyodide/";
  let count = 0;

  for (const entry of record.files ?? []) {
    const name = entry.name;
    const expected = entry.sha256;
    if (!name || !expected) {
      failures.push(PYODIDE_RUNTIME_PROVENANCE_MISMATCH);
      continue;
    }
    const rel = `${pyodidePrefix}${name}`;
    if (!(await transport.exists(rel))) {
      failures.push(PYODIDE_RUNTIME_PROVENANCE_MISMATCH);
      continue;
    }
    verifiedFiles.push(rel);
    count += 1;
    const live = await sha256Bytes(await transport.readBytes(rel));
    if (live !== expected) {
      failures.push(PYODIDE_RUNTIME_PROVENANCE_MISMATCH);
    }
  }

  return count;
}

/**
 * Verify resolved runtime bundle against build-time witnesses.
 * Works for filesystem and URL bundle roots via BundleTransport.
 */
export async function verifyRuntimeBundle(
  bundle: ResolvedRuntimeBundle,
  transport?: BundleTransport,
): Promise<RuntimeBundleVerificationResult> {
  const tx = transport ?? createBundleTransport(bundle.bundle_root);

  if (!(await tx.exists(BUNDLE_MANIFEST_FILENAME))) {
    return {
      valid: false,
      failures: [RUNTIME_BUNDLE_INTEGRITY_FAILURE],
    };
  }

  const failures: string[] = [];
  const verifiedFiles: string[] = [];

  await verifyBundleManifestWitness(bundle, tx, failures, verifiedFiles);
  await verifyCalendarMembers(bundle, tx, failures, verifiedFiles);
  await verifyCosmologyPackage(bundle, tx, failures, verifiedFiles);
  const pyodideFiles = await verifyPyodideProvenance(bundle, tx, failures, verifiedFiles);

  const uniqueFailures = [...new Set(failures)];
  if (uniqueFailures.length > 0) {
    return { valid: false, failures: uniqueFailures };
  }

  const witnessDigest = (await tx.readText(BUNDLE_WITNESS_REL)).trim();
  return {
    valid: true,
    bundleId: bundle.manifest.bundle_id,
    verifiedFiles: [...new Set(verifiedFiles)].sort(),
    witnessSummary: {
      bundle_manifest_sha256: witnessDigest,
      calendar_members: bundle.manifest.engines.calendar.members.length,
      cosmology_package: bundle.manifest.engines.cosmology.scientific_package.name,
      pyodide_files: pyodideFiles,
    },
  };
}

function formatVerificationFailure(failures: string[]): string {
  const detail = failures.join(" ");
  if (failures.length === 1 && failures[0] === RUNTIME_INTEGRITY_VERIFICATION_FAILED) {
    return RUNTIME_INTEGRITY_VERIFICATION_FAILED;
  }
  return `${RUNTIME_INTEGRITY_VERIFICATION_FAILED} ${detail}`;
}

export type VerifyRuntimeBundleIntegrityOptions = {
  mode?: BundleVerificationMode;
  transport?: BundleTransport;
};

/**
 * Bootstrap integration — enforce, warn, or skip per RuntimeExecutionPolicy.
 *
 * OBS-3G2-B.6.5: certified enforce accepts any BundleTransport (filesystem or URL).
 * Transport selection remains centralized via createBundleTransport.
 */
export async function verifyRuntimeBundleIntegrity(
  bundle: ResolvedRuntimeBundle,
  options?: VerifyRuntimeBundleIntegrityOptions,
): Promise<RuntimeBundleVerificationResult> {
  const mode = options?.mode ?? getBundleVerificationMode();

  if (mode === "skip") {
    return {
      valid: true,
      bundleId: bundle.manifest.bundle_id,
      verifiedFiles: [],
      witnessSummary: {
        bundle_manifest_sha256: "",
        calendar_members: 0,
        cosmology_package: bundle.manifest.engines.cosmology.scientific_package.name,
        pyodide_files: 0,
      },
    };
  }

  const transport = options?.transport ?? createBundleTransport(bundle.bundle_root);
  const result = await verifyRuntimeBundle(bundle, transport);

  if (result.valid) {
    return result;
  }

  const message = formatVerificationFailure(result.failures);

  if (mode === "warn") {
    console.warn(`[Orae] ${message}`);
    return {
      valid: true,
      bundleId: bundle.manifest.bundle_id,
      verifiedFiles: [],
      witnessSummary: {
        bundle_manifest_sha256: "",
        calendar_members: 0,
        cosmology_package: bundle.manifest.engines.cosmology.scientific_package.name,
        pyodide_files: 0,
      },
    };
  }

  throw new RuntimeDeterminismError(message);
}

/**
 * True when a bundle root can be verified via BundleTransport (filesystem or URL).
 * Transport kind is selected by createBundleTransport — not a policy gate.
 */
export function bundleSupportsVerification(bundleRoot: string): boolean {
  return Boolean(bundleRoot);
}
