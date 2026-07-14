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

/** Portable SHA-256 — Web Crypto, Node crypto, or pure-JS (Hermes). */
export async function sha256Bytes(data: Uint8Array): Promise<string> {
  const subtle = globalThis.crypto?.subtle;
  if (subtle) {
    const digest = await subtle.digest("SHA-256", data.slice());
    return toHex(digest);
  }
  try {
    // eslint-disable-next-line @typescript-eslint/no-require-imports
    const nodeCrypto = require("node:crypto") as typeof import("node:crypto");
    if (typeof Buffer !== "undefined") {
      return nodeCrypto.createHash("sha256").update(Buffer.from(data)).digest("hex");
    }
  } catch {
    // Mobile Hermes: fall through to pure JS.
  }
  return sha256BytesPure(data);
}

/** Minimal SHA-256 for Hermes when WebCrypto/Node are unavailable. */
function sha256BytesPure(data: Uint8Array): string {
  // Based on public-domain SJCL-style bitwise SHA-256 adapted for Uint8Array.
  const K = new Uint32Array([
    0x428a2f98, 0x71374491, 0xb5c0fbcf, 0xe9b5dba5, 0x3956c25b, 0x59f111f1, 0x923f82a4, 0xab1c5ed5,
    0xd807aa98, 0x12835b01, 0x243185be, 0x550c7dc3, 0x72be5d74, 0x80deb1fe, 0x9bdc06a7, 0xc19bf174,
    0xe49b69c1, 0xefbe4786, 0x0fc19dc6, 0x240ca1cc, 0x2de92c6f, 0x4a7484aa, 0x5cb0a9dc, 0x76f988da,
    0x983e5152, 0xa831c66d, 0xb00327c8, 0xbf597fc7, 0xc6e00bf3, 0xd5a79147, 0x06ca6351, 0x14292967,
    0x27b70a85, 0x2e1b2138, 0x4d2c6dfc, 0x53380d13, 0x650a7354, 0x766a0abb, 0x81c2c92e, 0x92722c85,
    0xa2bfe8a1, 0xa81a664b, 0xc24b8b70, 0xc76c51a3, 0xd192e819, 0xd6990624, 0xf40e3585, 0x106aa070,
    0x19a4c116, 0x1e376c08, 0x2748774c, 0x34b0bcb5, 0x391c0cb3, 0x4ed8aa4a, 0x5b9cca4f, 0x682e6ff3,
    0x748f82ee, 0x78a5636f, 0x84c87814, 0x8cc70208, 0x90befffa, 0xa4506ceb, 0xbef9a3f7, 0xc67178f2,
  ]);

  const bitLen = data.length * 8;
  const withPad = new Uint8Array(((data.length + 9 + 63) & ~63));
  withPad.set(data);
  withPad[data.length] = 0x80;
  const view = new DataView(withPad.buffer);
  view.setUint32(withPad.length - 4, bitLen >>> 0, false);
  // High 32 bits of length stay 0 for messages < 512MB (Runtime Bundle fits).

  let h0 = 0x6a09e667;
  let h1 = 0xbb67ae85;
  let h2 = 0x3c6ef372;
  let h3 = 0xa54ff53a;
  let h4 = 0x510e527f;
  let h5 = 0x9b05688c;
  let h6 = 0x1f83d9ab;
  let h7 = 0x5be0cd19;

  const w = new Uint32Array(64);
  const rotr = (x: number, n: number) => (x >>> n) | (x << (32 - n));

  for (let i = 0; i < withPad.length; i += 64) {
    for (let j = 0; j < 16; j += 1) {
      w[j] = view.getUint32(i + j * 4, false);
    }
    for (let j = 16; j < 64; j += 1) {
      const s0 = rotr(w[j - 15]!, 7) ^ rotr(w[j - 15]!, 18) ^ (w[j - 15]! >>> 3);
      const s1 = rotr(w[j - 2]!, 17) ^ rotr(w[j - 2]!, 19) ^ (w[j - 2]! >>> 10);
      w[j] = (w[j - 16]! + s0 + w[j - 7]! + s1) >>> 0;
    }
    let a = h0;
    let b = h1;
    let c = h2;
    let d = h3;
    let e = h4;
    let f = h5;
    let g = h6;
    let h = h7;
    for (let j = 0; j < 64; j += 1) {
      const S1 = rotr(e, 6) ^ rotr(e, 11) ^ rotr(e, 25);
      const ch = (e & f) ^ (~e & g);
      const temp1 = (h + S1 + ch + K[j]! + w[j]!) >>> 0;
      const S0 = rotr(a, 2) ^ rotr(a, 13) ^ rotr(a, 22);
      const maj = (a & b) ^ (a & c) ^ (b & c);
      const temp2 = (S0 + maj) >>> 0;
      h = g;
      g = f;
      f = e;
      e = (d + temp1) >>> 0;
      d = c;
      c = b;
      b = a;
      a = (temp1 + temp2) >>> 0;
    }
    h0 = (h0 + a) >>> 0;
    h1 = (h1 + b) >>> 0;
    h2 = (h2 + c) >>> 0;
    h3 = (h3 + d) >>> 0;
    h4 = (h4 + e) >>> 0;
    h5 = (h5 + f) >>> 0;
    h6 = (h6 + g) >>> 0;
    h7 = (h7 + h) >>> 0;
  }

  return [h0, h1, h2, h3, h4, h5, h6, h7]
    .map((x) => x.toString(16).padStart(8, "0"))
    .join("");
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
