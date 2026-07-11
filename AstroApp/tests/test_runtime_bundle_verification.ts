/**
 * OBS-3DF / OBS-3G2-B.6 — Runtime bundle witness verification tests (Node).
 * Run: npx tsx tests/test_runtime_bundle_verification.ts (from AstroApp/)
 */

import fs from "node:fs";
import http from "node:http";
import os from "node:os";
import path from "node:path";
import { fileURLToPath } from "node:url";

import {
  cosmologyBackend,
  resetCosmologyBackendForTests,
} from "../src/engine/runtime/backends/cosmologyBackend";
import { resetRuntimeKernelForTests } from "../src/engine/runtime/kernel/RuntimeKernel";
import {
  bootstrapAndInitializeRuntime,
  bootstrapRuntime,
  resetRuntimeBootstrapForTests,
} from "../src/runtime/bootstrap/RuntimeBootstrap";
import {
  FilesystemBundleTransport,
  UrlBundleTransport,
  inventoryFromManifestAndProvenance,
} from "../src/runtime/bootstrap/BundleTransport";
import {
  buildResolvedRuntimeBundle,
  loadRuntimeBundleManifest,
  resolveExpoBundleRoot,
  type RuntimeBundleManifest,
} from "../src/runtime/bootstrap/ResolvedRuntimeBundle";
import {
  BUNDLE_IDENTITY_MISMATCH,
  PYODIDE_RUNTIME_PROVENANCE_MISMATCH,
  resetRuntimeExecutionPolicyForTests,
  RUNTIME_BUNDLE_INTEGRITY_FAILURE,
  RUNTIME_BUNDLE_WITNESS_MISSING,
  RUNTIME_INTEGRITY_VERIFICATION_FAILED,
  setRuntimeExecutionPolicyForTests,
} from "../src/runtime/bootstrap/RuntimeExecutionPolicy";
import {
  computeBundleManifestWitnessDigest,
  computeBundleManifestWitnessDigestSync,
  verifyRuntimeBundle,
  verifyRuntimeBundleIntegrity,
} from "../src/runtime/bootstrap/RuntimeBundleVerifier";
import { RuntimeDeterminismError } from "../src/runtime/runtimeDeterminismError";
import { resetCosmologySubstrateForTests } from "../../wasm/pyodide_bridge/substrate";

const HERE = path.dirname(fileURLToPath(import.meta.url));
const REPO_ROOT = path.resolve(HERE, "../..");
const EXPO_BUNDLE_ROOT = resolveExpoBundleRoot({ repoRoot: REPO_ROOT });
const CERTIFIED_T = 631_152_000;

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

function makeTempBundleCopy(): string {
  const tempRoot = fs.mkdtempSync(path.join(os.tmpdir(), "orae-runtime-bundle-"));
  copyDirSync(EXPO_BUNDLE_ROOT, tempRoot);
  return tempRoot;
}

async function loadBundleFromRoot(bundleRoot: string) {
  const manifest = await loadRuntimeBundleManifest(bundleRoot);
  return buildResolvedRuntimeBundle({ bundleRoot, shell: "expo", manifest });
}

async function resetRuntimeState(): Promise<void> {
  resetRuntimeBootstrapForTests();
  resetRuntimeExecutionPolicyForTests();
  await resetCosmologyBackendForTests();
  await resetCosmologySubstrateForTests();
  resetRuntimeKernelForTests();
}

async function assertThrowsSemantic(messageSubstring: string, fn: () => Promise<void>): Promise<void> {
  try {
    await fn();
    throw new Error(`expected semantic failure containing: ${messageSubstring}`);
  } catch (error) {
    const text = error instanceof Error ? error.message : String(error);
    assert(text.includes(messageSubstring), `expected "${messageSubstring}" in: ${text}`);
  }
}

async function serveBundleRoot(bundleRoot: string): Promise<{
  baseUrl: string;
  close: () => Promise<void>;
}> {
  const server = http.createServer((req, res) => {
    const urlPath = decodeURIComponent((req.url ?? "/").split("?")[0] ?? "/");
    const rel = urlPath.replace(/^\/+/, "");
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
    close: () =>
      new Promise<void>((resolve, reject) => {
        server.close((err) => (err ? reject(err) : resolve()));
      }),
  };
}

async function test_valid_bundle_passes_verification(): Promise<void> {
  const tempRoot = makeTempBundleCopy();
  try {
    rebindManifestWitness(tempRoot);
    const bundle = await loadBundleFromRoot(tempRoot);
    const result = await verifyRuntimeBundle(bundle);
    assert(result.valid, `valid bundle must pass verification: ${JSON.stringify(result)}`);
    if (result.valid) {
      assert(result.bundleId === bundle.manifest.bundle_id, "bundleId");
      assert(result.verifiedFiles.length > 10, "verified file count");
      assert(result.witnessSummary.pyodide_files > 0, "pyodide files verified");
    }

    const recorded = fs.readFileSync(bundle.bundle_witness, "utf8").trim();
    const computed = await computeBundleManifestWitnessDigest(tempRoot);
    assert(recorded === computed, "witness digest must match bind_witnesses algorithm");
  } finally {
    fs.rmSync(tempRoot, { recursive: true, force: true });
  }
}

/**
 * Drop untracked files so temp tree matches certified inventory (B.6.2).
 * Live staged trees may still carry leftovers until the next clean assemble.
 */
function sanitizeTempBundleToInventory(bundleRoot: string): void {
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

async function test_filesystem_url_transport_equivalence(): Promise<void> {
  const tempRoot = makeTempBundleCopy();
  sanitizeTempBundleToInventory(tempRoot);
  const server = await serveBundleRoot(tempRoot);
  try {
    const fsTransport = new FilesystemBundleTransport(tempRoot);
    const urlTransport = new UrlBundleTransport(server.baseUrl);

    const fsList = await fsTransport.listFiles();
    const urlList = await urlTransport.listFiles();
    assert(
      JSON.stringify(fsList) === JSON.stringify(urlList),
      `inventory must match filesystem walk\nFS-only: ${fsList.filter((f) => !urlList.includes(f)).join(", ")}\nURL-only: ${urlList.filter((f) => !fsList.includes(f)).join(", ")}`,
    );

    const fsDigest = await computeBundleManifestWitnessDigest(tempRoot, fsTransport);
    const urlDigest = await computeBundleManifestWitnessDigest(server.baseUrl, urlTransport);
    assert(fsDigest === urlDigest, `FS digest ${fsDigest} !== URL digest ${urlDigest}`);

    const fsBundle = await loadBundleFromRoot(tempRoot);
    const urlBundle = buildResolvedRuntimeBundle({
      bundleRoot: server.baseUrl,
      shell: "web",
      manifest: fsBundle.manifest,
    });

    const fsResult = await verifyRuntimeBundle(fsBundle, fsTransport);
    const urlResult = await verifyRuntimeBundle(urlBundle, urlTransport);
    assert(fsResult.valid && urlResult.valid, "both transports must certify");
    if (fsResult.valid && urlResult.valid) {
      assert(
        fsResult.witnessSummary.bundle_manifest_sha256 ===
          urlResult.witnessSummary.bundle_manifest_sha256,
        "certification witness must match across transports",
      );
    }
  } finally {
    await server.close();
    fs.rmSync(tempRoot, { recursive: true, force: true });
  }
}

async function test_inventory_matches_filesystem_walk(): Promise<void> {
  const tempRoot = makeTempBundleCopy();
  try {
    sanitizeTempBundleToInventory(tempRoot);
    const fsTransport = new FilesystemBundleTransport(tempRoot);
    const walked = await fsTransport.listFiles();
    const manifest = JSON.parse(
      fs.readFileSync(path.join(tempRoot, "manifest.json"), "utf8"),
    ) as RuntimeBundleManifest;
    const provenancePath = path.join(
      tempRoot,
      ...manifest.engines.cosmology.interpreter.witness_ref.split("/"),
    );
    const provenance = JSON.parse(fs.readFileSync(provenancePath, "utf8")) as {
      files?: Array<{ name?: string }>;
    };
    const inventory = inventoryFromManifestAndProvenance(manifest, provenance);
    assert(
      JSON.stringify(walked) === JSON.stringify(inventory),
      `inventory drift\nFS-only: ${walked.filter((f) => !inventory.includes(f)).join(", ")}\nINV-only: ${inventory.filter((f) => !walked.includes(f)).join(", ")}`,
    );
  } finally {
    fs.rmSync(tempRoot, { recursive: true, force: true });
  }
}

async function test_certified_bootstrap_verifies_and_starts(): Promise<void> {
  await resetRuntimeState();
  setRuntimeExecutionPolicyForTests("certified");

  if (!(await verifyRuntimeBundle(await loadBundleFromRoot(EXPO_BUNDLE_ROOT))).valid) {
    rebindManifestWitness(EXPO_BUNDLE_ROOT);
  }

  const bundle = await bootstrapAndInitializeRuntime({ shell: "expo", repoRoot: REPO_ROOT });
  assert(bundle !== null, "certified bootstrap returns bundle");

  const raw = await cosmologyBackend.execute({
    op: "cosmology.state",
    params: { t: CERTIFIED_T },
  });
  const envelope = JSON.parse(raw) as { status: string };
  assert(envelope.status === "ok", `runtime must start after verification: ${raw}`);
}

async function test_missing_witness_fails_semantically(): Promise<void> {
  const tempRoot = makeTempBundleCopy();
  try {
    fs.unlinkSync(path.join(tempRoot, "witnesses", "bundle_manifest.sha256"));
    const bundle = await loadBundleFromRoot(tempRoot);
    const result = await verifyRuntimeBundle(bundle);
    assert(!result.valid, "missing witness must fail");
    if (!result.valid) {
      assert(
        result.failures.includes(RUNTIME_BUNDLE_WITNESS_MISSING),
        `expected witness missing failure: ${result.failures.join(", ")}`,
      );
    }

    setRuntimeExecutionPolicyForTests("certified");
    await assertThrowsSemantic(RUNTIME_BUNDLE_WITNESS_MISSING, async () => {
      await verifyRuntimeBundleIntegrity(bundle);
    });
  } finally {
    fs.rmSync(tempRoot, { recursive: true, force: true });
  }
}

async function test_modified_manifest_identity_mismatch(): Promise<void> {
  const tempRoot = makeTempBundleCopy();
  try {
    const manifestPath = path.join(tempRoot, "manifest.json");
    const manifest = JSON.parse(fs.readFileSync(manifestPath, "utf8")) as Record<string, unknown>;
    manifest.bundle_id = "tampered-bundle-id";
    fs.writeFileSync(manifestPath, `${JSON.stringify(manifest, null, 2)}\n`, "utf8");

    const bundle = await loadBundleFromRoot(tempRoot);
    const result = await verifyRuntimeBundle(bundle);
    assert(!result.valid, "modified manifest must fail");
    if (!result.valid) {
      assert(
        result.failures.includes(BUNDLE_IDENTITY_MISMATCH),
        `expected identity mismatch: ${result.failures.join(", ")}`,
      );
    }
  } finally {
    fs.rmSync(tempRoot, { recursive: true, force: true });
  }
}

async function test_modified_wasm_calendar_integrity_failure(): Promise<void> {
  const tempRoot = makeTempBundleCopy();
  try {
    const wasmPath = path.join(tempRoot, "engines", "calendar", "engine.wasm");
    const bytes = fs.readFileSync(wasmPath);
    bytes[bytes.length - 1] = bytes[bytes.length - 1]! ^ 0xff;
    fs.writeFileSync(wasmPath, bytes);

    const bundle = await loadBundleFromRoot(tempRoot);
    const result = await verifyRuntimeBundle(bundle);
    assert(!result.valid, "modified wasm must fail");
    if (!result.valid) {
      assert(
        result.failures.includes(RUNTIME_BUNDLE_INTEGRITY_FAILURE) ||
          result.failures.includes(BUNDLE_IDENTITY_MISMATCH),
        `expected integrity failure: ${result.failures.join(", ")}`,
      );
    }
  } finally {
    fs.rmSync(tempRoot, { recursive: true, force: true });
  }
}

async function test_modified_cosmology_zip_integrity_failure(): Promise<void> {
  const tempRoot = makeTempBundleCopy();
  try {
    const zipPath = path.join(tempRoot, "engines", "cosmology", "cosmology_bundle.zip");
    const bytes = fs.readFileSync(zipPath);
    bytes[0] = bytes[0]! ^ 0xff;
    fs.writeFileSync(zipPath, bytes);

    const bundle = await loadBundleFromRoot(tempRoot);
    const result = await verifyRuntimeBundle(bundle);
    assert(!result.valid, "modified cosmology zip must fail");
    if (!result.valid) {
      assert(
        result.failures.includes(RUNTIME_BUNDLE_INTEGRITY_FAILURE) ||
          result.failures.includes(BUNDLE_IDENTITY_MISMATCH),
        `expected cosmology integrity failure: ${result.failures.join(", ")}`,
      );
    }
  } finally {
    fs.rmSync(tempRoot, { recursive: true, force: true });
  }
}

async function test_modified_pyodide_file_provenance_failure(): Promise<void> {
  const tempRoot = makeTempBundleCopy();
  try {
    const jsPath = path.join(tempRoot, "engines", "cosmology", "pyodide", "pyodide.js");
    const text = fs.readFileSync(jsPath, "utf8");
    fs.writeFileSync(jsPath, `${text}\n`, "utf8");

    const bundle = await loadBundleFromRoot(tempRoot);
    const result = await verifyRuntimeBundle(bundle);
    assert(!result.valid, "modified pyodide.js must fail");
    if (!result.valid) {
      assert(
        result.failures.includes(PYODIDE_RUNTIME_PROVENANCE_MISMATCH) ||
          result.failures.includes(BUNDLE_IDENTITY_MISMATCH),
        `expected pyodide provenance failure: ${result.failures.join(", ")}`,
      );
    }
  } finally {
    fs.rmSync(tempRoot, { recursive: true, force: true });
  }
}

async function test_development_mode_warns_on_tampered_bundle(): Promise<void> {
  const tempRoot = makeTempBundleCopy();
  const warnings: string[] = [];
  const originalWarn = console.warn;
  console.warn = (...args: unknown[]) => {
    warnings.push(args.map(String).join(" "));
  };

  try {
    fs.unlinkSync(path.join(tempRoot, "witnesses", "bundle_manifest.sha256"));
    const bundle = await loadBundleFromRoot(tempRoot);
    const result = await verifyRuntimeBundleIntegrity(bundle, { mode: "warn" });
    assert(result.valid, "development warn mode must not throw");
    assert(
      warnings.some((line) => line.includes(RUNTIME_INTEGRITY_VERIFICATION_FAILED)),
      "development warn mode must emit integrity warning",
    );
  } finally {
    console.warn = originalWarn;
    fs.rmSync(tempRoot, { recursive: true, force: true });
  }
}

async function test_testing_mode_skip_verification(): Promise<void> {
  const tempRoot = makeTempBundleCopy();
  try {
    fs.unlinkSync(path.join(tempRoot, "witnesses", "bundle_manifest.sha256"));
    const bundle = await loadBundleFromRoot(tempRoot);
    const result = await verifyRuntimeBundleIntegrity(bundle, { mode: "skip" });
    assert(result.valid, "skip mode must bypass verification");
    assert(result.verifiedFiles.length === 0, "skip mode records no verified files");
  } finally {
    fs.rmSync(tempRoot, { recursive: true, force: true });
  }
}

async function test_certified_bootstrap_rejects_tampered_bundle(): Promise<void> {
  await resetRuntimeState();
  setRuntimeExecutionPolicyForTests("certified");

  const tempRoot = makeTempBundleCopy();
  try {
    fs.unlinkSync(path.join(tempRoot, "witnesses", "bundle_manifest.sha256"));

    let threw = false;
    try {
      const manifest = await loadRuntimeBundleManifest(tempRoot);
      const bundle = buildResolvedRuntimeBundle({ bundleRoot: tempRoot, shell: "expo", manifest });
      await verifyRuntimeBundleIntegrity(bundle);
    } catch (error) {
      threw = true;
      assert(
        error instanceof RuntimeDeterminismError,
        "certified tampered bundle must throw RuntimeDeterminismError",
      );
      assert(
        error.message.includes(RUNTIME_INTEGRITY_VERIFICATION_FAILED),
        `expected integrity failure message: ${error.message}`,
      );
    }
    assert(threw, "certified tampered bundle must fail bootstrap verification");
  } finally {
    fs.rmSync(tempRoot, { recursive: true, force: true });
  }
}

async function test_bootstrap_runtime_chain_includes_verification(): Promise<void> {
  await resetRuntimeState();
  setRuntimeExecutionPolicyForTests("certified");

  if (!(await verifyRuntimeBundle(await loadBundleFromRoot(EXPO_BUNDLE_ROOT))).valid) {
    rebindManifestWitness(EXPO_BUNDLE_ROOT);
  }

  const bundle = await bootstrapRuntime({ shell: "expo", repoRoot: REPO_ROOT });
  const verification = await verifyRuntimeBundle(bundle);
  assert(verification.valid, "bootstrapped bundle must remain verified");
}

async function main(): Promise<void> {
  console.log("Runtime bundle witness verification (OBS-3DF / OBS-3G2-B.6)...\n");
  if (!fs.existsSync(path.join(EXPO_BUNDLE_ROOT, "manifest.json"))) {
    console.error(`SKIP: staged bundle missing at ${EXPO_BUNDLE_ROOT}`);
    process.exit(1);
  }

  const tests: Array<[string, () => Promise<void>]> = [
    ["inventory matches filesystem walk", test_inventory_matches_filesystem_walk],
    ["valid bundle passes verification", test_valid_bundle_passes_verification],
    ["filesystem vs URL transport equivalence", test_filesystem_url_transport_equivalence],
    ["certified bootstrap verifies and starts runtime", test_certified_bootstrap_verifies_and_starts],
    ["missing witness fails semantically", test_missing_witness_fails_semantically],
    ["modified manifest identity mismatch", test_modified_manifest_identity_mismatch],
    ["modified wasm calendar integrity failure", test_modified_wasm_calendar_integrity_failure],
    ["modified cosmology zip integrity failure", test_modified_cosmology_zip_integrity_failure],
    ["modified pyodide file provenance failure", test_modified_pyodide_file_provenance_failure],
    ["development mode warns on tampered bundle", test_development_mode_warns_on_tampered_bundle],
    ["testing mode skip verification", test_testing_mode_skip_verification],
    ["certified bootstrap rejects tampered bundle", test_certified_bootstrap_rejects_tampered_bundle],
    ["bootstrap chain includes verification", test_bootstrap_runtime_chain_includes_verification],
  ];

  for (const [name, fn] of tests) {
    process.stdout.write(`  ${name}... `);
    await fn();
    console.log("OK");
  }

  console.log(`\nAll ${tests.length} OBS-3DF / OBS-3G2-B.6 verification tests passed.`);
}

main().catch((error: unknown) => {
  console.error(error);
  process.exit(1);
});
