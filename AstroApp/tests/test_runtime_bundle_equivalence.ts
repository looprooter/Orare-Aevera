/**
 * OBS-3G2-B.6.4 — Runtime Bundle FS ↔ URL equivalence certification gate.
 * Run: npx tsx tests/test_runtime_bundle_equivalence.ts (from AstroApp/)
 *
 * Temporary copies + local HTTP only. Does not mutate staged/live bundles.
 * Does not change certified enforce policy (B.6.5).
 */

import fs from "node:fs";
import http from "node:http";
import os from "node:os";
import path from "node:path";
import { fileURLToPath } from "node:url";

import {
  FilesystemBundleTransport,
  UrlBundleTransport,
  inventoryFromManifestAndProvenance,
} from "../src/runtime/bootstrap/BundleTransport";
import {
  assertRuntimeBundleTransportEquivalence,
  compareRuntimeBundleTransportEquivalence,
} from "../src/runtime/bootstrap/RuntimeBundleTransportEquivalence";
import {
  buildResolvedRuntimeBundle,
  resolveExpoBundleRoot,
  type RuntimeBundleManifest,
} from "../src/runtime/bootstrap/ResolvedRuntimeBundle";
import {
  BUNDLE_IDENTITY_MISMATCH,
  RUNTIME_BUNDLE_INTEGRITY_FAILURE,
} from "../src/runtime/bootstrap/RuntimeExecutionPolicy";
import {
  computeBundleManifestWitnessDigestSync,
  verifyRuntimeBundle,
} from "../src/runtime/bootstrap/RuntimeBundleVerifier";
import { RuntimeDeterminismError } from "../src/runtime/runtimeDeterminismError";

const HERE = path.dirname(fileURLToPath(import.meta.url));
const REPO_ROOT = path.resolve(HERE, "../..");
const EXPO_BUNDLE_ROOT = resolveExpoBundleRoot({ repoRoot: REPO_ROOT });

function assert(condition: boolean, message: string): void {
  if (!condition) {
    throw new Error(message);
  }
}

function copyDirSync(src: string, dest: string): void {
  fs.mkdirSync(dest, { recursive: true });
  for (const entry of fs.readdirSync(src, { withFileTypes: true })) {
    const srcPath = path.join(src, entry.name);
    const destPath = path.join(dest, entry.name);
    if (entry.isDirectory()) {
      copyDirSync(srcPath, destPath);
    } else {
      fs.copyFileSync(srcPath, destPath);
    }
  }
}

function rebindManifestWitness(bundleRoot: string): void {
  const witnessPath = path.join(bundleRoot, "witnesses", "bundle_manifest.sha256");
  const digest = computeBundleManifestWitnessDigestSync(bundleRoot);
  fs.writeFileSync(witnessPath, `${digest}\n`, "utf8");
}

/** Keep only certified inventory members so FS walk ≡ URL reconstruction. */
function sanitizeToCertifiedInventory(bundleRoot: string): void {
  const manifest = JSON.parse(
    fs.readFileSync(path.join(bundleRoot, "manifest.json"), "utf8"),
  ) as RuntimeBundleManifest;
  const provenancePath = path.join(
    bundleRoot,
    ...manifest.engines.cosmology.interpreter.witness_ref.split("/"),
  );
  const provenance = JSON.parse(fs.readFileSync(provenancePath, "utf8")) as {
    files?: Array<{ name?: string }>;
  };
  const allowed = new Set(inventoryFromManifestAndProvenance(manifest, provenance));
  const walk = (dir: string): void => {
    for (const entry of fs.readdirSync(dir, { withFileTypes: true })) {
      const full = path.join(dir, entry.name);
      if (entry.isDirectory()) {
        walk(full);
        if (fs.readdirSync(full).length === 0) {
          fs.rmdirSync(full);
        }
      } else if (entry.isFile()) {
        const rel = path.relative(bundleRoot, full).split(path.sep).join("/");
        if (!allowed.has(rel)) {
          fs.unlinkSync(full);
        }
      }
    }
  };
  walk(bundleRoot);
  rebindManifestWitness(bundleRoot);
}

function makeCertifiedTempBundle(): string {
  const tempRoot = fs.mkdtempSync(path.join(os.tmpdir(), "orae-equiv-gate-"));
  copyDirSync(EXPO_BUNDLE_ROOT, tempRoot);
  sanitizeToCertifiedInventory(tempRoot);
  return tempRoot;
}

async function serveBundleRoot(bundleRoot: string): Promise<{
  baseUrl: string;
  close: () => Promise<void>;
  overwrite: (relativePath: string, bytes: Buffer) => void;
}> {
  const overlays = new Map<string, Buffer>();
  const server = http.createServer((req, res) => {
    const urlPath = decodeURIComponent((req.url ?? "/").split("?")[0] ?? "/");
    const rel = urlPath.replace(/^\/+/, "");
    if (overlays.has(rel)) {
      res.writeHead(200);
      res.end(overlays.get(rel));
      return;
    }
    const full = path.join(bundleRoot, ...rel.split("/"));
    if (!full.startsWith(path.resolve(bundleRoot)) || !fs.existsSync(full) || !fs.statSync(full).isFile()) {
      res.writeHead(404);
      res.end("missing");
      return;
    }
    res.writeHead(200);
    res.end(fs.readFileSync(full));
  });

  await new Promise<void>((resolve) => {
    server.listen(0, "127.0.0.1", () => resolve());
  });
  const address = server.address();
  if (!address || typeof address === "string") {
    throw new Error("failed to bind local bundle server");
  }
  return {
    baseUrl: `http://127.0.0.1:${address.port}`,
    overwrite: (relativePath, bytes) => {
      overlays.set(relativePath.replace(/^\/+/, ""), bytes);
    },
    close: () =>
      new Promise<void>((resolve, reject) => {
        server.close((err) => (err ? reject(err) : resolve()));
      }),
  };
}

function readManifest(bundleRoot: string): RuntimeBundleManifest {
  return JSON.parse(
    fs.readFileSync(path.join(bundleRoot, "manifest.json"), "utf8"),
  ) as RuntimeBundleManifest;
}

async function test_equivalence_gate_pass(): Promise<void> {
  const tempRoot = makeCertifiedTempBundle();
  const server = await serveBundleRoot(tempRoot);
  try {
    const result = await assertRuntimeBundleTransportEquivalence({
      filesystemRoot: tempRoot,
      urlRoot: server.baseUrl,
      filesystemTransport: new FilesystemBundleTransport(tempRoot),
      urlTransport: new UrlBundleTransport(server.baseUrl),
      shell: "expo",
    });
    assert(result.ok, "gate must succeed");
    assert(result.inventoryCount > 10, "inventory must include certified members");
    assert(result.witnessDigest.length === 64, "sha256 hex");
    assert(result.filesystemVerification.valid, "FS certify");
    assert(result.urlVerification.valid, "URL certify");
  } finally {
    await server.close();
    fs.rmSync(tempRoot, { recursive: true, force: true });
  }
}

async function test_inventory_witness_certification_layers(): Promise<void> {
  const tempRoot = makeCertifiedTempBundle();
  const server = await serveBundleRoot(tempRoot);
  try {
    const compared = await compareRuntimeBundleTransportEquivalence({
      filesystemRoot: tempRoot,
      urlRoot: server.baseUrl,
    });
    assert(compared.ok, `compare must pass: ${JSON.stringify(compared)}`);
    if (compared.ok) {
      assert(
        compared.filesystemVerification.valid && compared.urlVerification.valid,
        "both must PASS",
      );
    }
  } finally {
    await server.close();
    fs.rmSync(tempRoot, { recursive: true, force: true });
  }
}

async function test_tamper_parity_manifest(): Promise<void> {
  const tempRoot = makeCertifiedTempBundle();
  const server = await serveBundleRoot(tempRoot);
  try {
    const manifestPath = path.join(tempRoot, "manifest.json");
    const original = fs.readFileSync(manifestPath);
    const parsed = JSON.parse(original.toString("utf8")) as Record<string, unknown>;
    parsed.bundle_id = "tampered-equivalence-gate";
    const tampered = Buffer.from(`${JSON.stringify(parsed)}\n`, "utf8");

    // Filesystem tamper
    fs.writeFileSync(manifestPath, tampered);
    const fsManifest = JSON.parse(tampered.toString("utf8")) as RuntimeBundleManifest;
    const fsResult = await verifyRuntimeBundle(
      buildResolvedRuntimeBundle({
        bundleRoot: tempRoot,
        shell: "expo",
        manifest: fsManifest,
      }),
      new FilesystemBundleTransport(tempRoot),
    );
    assert(!fsResult.valid, "FS tamper must FAIL");
    assert(
      !fsResult.valid && fsResult.failures.includes(BUNDLE_IDENTITY_MISMATCH),
      "FS tamper → identity mismatch",
    );

    // Restore disk; tamper URL overlay only
    fs.writeFileSync(manifestPath, original);
    rebindManifestWitness(tempRoot);
    server.overwrite("manifest.json", tampered);

    const urlManifest = JSON.parse(tampered.toString("utf8")) as RuntimeBundleManifest;
    const urlResult = await verifyRuntimeBundle(
      buildResolvedRuntimeBundle({
        bundleRoot: server.baseUrl,
        shell: "web",
        manifest: urlManifest,
      }),
      new UrlBundleTransport(server.baseUrl),
    );
    assert(!urlResult.valid, "URL tamper must FAIL");
    assert(
      !urlResult.valid && urlResult.failures.includes(BUNDLE_IDENTITY_MISMATCH),
      "URL tamper → identity mismatch",
    );
  } finally {
    await server.close();
    fs.rmSync(tempRoot, { recursive: true, force: true });
  }
}

async function test_tamper_parity_member(): Promise<void> {
  const tempRoot = makeCertifiedTempBundle();
  const server = await serveBundleRoot(tempRoot);
  try {
    const wasmRel = "engines/calendar/engine.wasm";
    const bytes = fs.readFileSync(path.join(tempRoot, ...wasmRel.split("/")));
    const flipped = Buffer.from(bytes);
    flipped[flipped.length - 1] = flipped[flipped.length - 1]! ^ 0xff;

    // FS member tamper
    fs.writeFileSync(path.join(tempRoot, ...wasmRel.split("/")), flipped);
    const manifest = readManifest(tempRoot);
    const fsResult = await verifyRuntimeBundle(
      buildResolvedRuntimeBundle({ bundleRoot: tempRoot, shell: "expo", manifest }),
      new FilesystemBundleTransport(tempRoot),
    );
    assert(!fsResult.valid, "FS member tamper must FAIL");
    if (!fsResult.valid) {
      assert(
        fsResult.failures.includes(RUNTIME_BUNDLE_INTEGRITY_FAILURE) ||
          fsResult.failures.includes(BUNDLE_IDENTITY_MISMATCH),
        `FS integrity-related failure: ${fsResult.failures.join(", ")}`,
      );
    }

    // Restore + URL overlay tamper
    fs.writeFileSync(path.join(tempRoot, ...wasmRel.split("/")), bytes);
    rebindManifestWitness(tempRoot);
    server.overwrite(wasmRel, flipped);

    const urlResult = await verifyRuntimeBundle(
      buildResolvedRuntimeBundle({
        bundleRoot: server.baseUrl,
        shell: "web",
        manifest: readManifest(tempRoot),
      }),
      new UrlBundleTransport(server.baseUrl),
    );
    assert(!urlResult.valid, "URL member tamper must FAIL");
    if (!urlResult.valid) {
      assert(
        urlResult.failures.includes(RUNTIME_BUNDLE_INTEGRITY_FAILURE) ||
          urlResult.failures.includes(BUNDLE_IDENTITY_MISMATCH),
        `URL integrity-related failure: ${urlResult.failures.join(", ")}`,
      );
    }
  } finally {
    await server.close();
    fs.rmSync(tempRoot, { recursive: true, force: true });
  }
}

async function test_assert_identifies_inventory_layer(): Promise<void> {
  const tempRoot = makeCertifiedTempBundle();
  const server = await serveBundleRoot(tempRoot);
  try {
    // Break FS inventory by adding an untracked file (URL inventory ignores it).
    fs.writeFileSync(path.join(tempRoot, "engines", "cosmology", "pyodide", "_untracked_extra.bin"), "x");

    let threw = false;
    try {
      await assertRuntimeBundleTransportEquivalence({
        filesystemRoot: tempRoot,
        urlRoot: server.baseUrl,
      });
    } catch (error) {
      threw = true;
      assert(error instanceof RuntimeDeterminismError, "must throw RuntimeDeterminismError");
      assert(
        error.message.includes("inventory"),
        `expected inventory layer in: ${error.message}`,
      );
    }
    assert(threw, "extra FS file must fail equivalence at inventory layer");
  } finally {
    await server.close();
    fs.rmSync(tempRoot, { recursive: true, force: true });
  }
}

async function main(): Promise<void> {
  console.log("OBS-3G2-B.6.4 — FS ↔ URL equivalence certification gate...\n");
  if (!fs.existsSync(path.join(EXPO_BUNDLE_ROOT, "manifest.json"))) {
    console.error(`SKIP: staged bundle missing at ${EXPO_BUNDLE_ROOT}`);
    process.exit(1);
  }

  const tests: Array<[string, () => Promise<void>]> = [
    ["equivalence gate PASS", test_equivalence_gate_pass],
    ["inventory / witness / certification layers", test_inventory_witness_certification_layers],
    ["tamper parity (manifest identity)", test_tamper_parity_manifest],
    ["tamper parity (member integrity)", test_tamper_parity_member],
    ["assert identifies inventory layer", test_assert_identifies_inventory_layer],
  ];

  for (const [name, fn] of tests) {
    process.stdout.write(`  ${name}... `);
    await fn();
    console.log("OK");
  }

  console.log(`\nAll ${tests.length} OBS-3G2-B.6.4 equivalence gate tests passed.`);
}

main().catch((error: unknown) => {
  console.error(error);
  process.exit(1);
});
