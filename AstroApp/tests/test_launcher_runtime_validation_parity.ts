/**
 * OBS-3G2-B.6.6 — Launcher ↔ RuntimeBootstrap certification parity.
 * Run: npx tsx tests/test_launcher_runtime_validation_parity.ts (from AstroApp/)
 */

import fs from "node:fs";
import os from "node:os";
import path from "node:path";
import { fileURLToPath } from "node:url";

import {
  certifyRuntimeBundleRoot,
  formatRuntimeBundleCertificationReport,
} from "../src/runtime/bootstrap/RuntimeBundleCertification";
import {
  formatBootstrapTransportLabel,
  selectBootstrapTransport,
} from "../src/runtime/bootstrap/RuntimeBootstrap";
import {
  buildResolvedRuntimeBundle,
  loadRuntimeBundleManifest,
  resolveExpoBundleRoot,
  validateResolvedRuntimeBundle,
} from "../src/runtime/bootstrap/ResolvedRuntimeBundle";
import {
  BUNDLE_IDENTITY_MISMATCH,
  RUNTIME_INTEGRITY_VERIFICATION_FAILED,
} from "../src/runtime/bootstrap/RuntimeExecutionPolicy";
import {
  computeBundleManifestWitnessDigestSync,
  verifyRuntimeBundleIntegrity,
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

async function bootstrapIntegrityPath(bundleRoot: string) {
  const manifest = await loadRuntimeBundleManifest(bundleRoot);
  const bundle = buildResolvedRuntimeBundle({
    bundleRoot,
    shell: "expo",
    manifest,
  });
  validateResolvedRuntimeBundle(bundle);
  const transport = selectBootstrapTransport(bundle.bundle_root);
  const verification = await verifyRuntimeBundleIntegrity(bundle, {
    transport,
    mode: "enforce",
  });
  return { bundle, transport, verification };
}

async function test_launcher_matches_bootstrap_pass(): Promise<void> {
  const launcher = await certifyRuntimeBundleRoot({
    bundleRoot: EXPO_BUNDLE_ROOT,
    shell: "expo",
    mode: "enforce",
    policy: "certified",
  });
  assert(launcher.status === "PASS", `launcher must PASS: ${launcher.failures.join(" ")}`);

  const bootstrap = await bootstrapIntegrityPath(EXPO_BUNDLE_ROOT);
  assert(bootstrap.verification.valid, "bootstrap integrity must PASS");
  assert(
    formatBootstrapTransportLabel(bootstrap.transport.kind) === launcher.transport,
    "transport labels must match",
  );
  if (bootstrap.verification.valid) {
    assert(
      bootstrap.verification.witnessSummary.bundle_manifest_sha256 === launcher.witnessDigest,
      "witness digests must match",
    );
    assert(bootstrap.verification.bundleId === launcher.bundleId, "bundle identity must match");
  }

  const report = formatRuntimeBundleCertificationReport(launcher);
  assert(report.includes("Runtime Bundle location:"), "report location");
  assert(report.includes("Transport:"), "report transport");
  assert(report.includes("Runtime policy:"), "report policy");
  assert(report.includes("Bundle identity:"), "report identity");
  assert(report.includes("Certification status: PASS"), "report status");
}

async function test_launcher_matches_bootstrap_fail(): Promise<void> {
  const tempRoot = fs.mkdtempSync(path.join(os.tmpdir(), "orae-launcher-parity-"));
  try {
    copyDirSync(EXPO_BUNDLE_ROOT, tempRoot);
    rebindManifestWitness(tempRoot);
    fs.unlinkSync(path.join(tempRoot, "witnesses", "bundle_manifest.sha256"));

    const launcher = await certifyRuntimeBundleRoot({
      bundleRoot: tempRoot,
      shell: "expo",
      mode: "enforce",
      policy: "certified",
    });
    assert(launcher.status === "FAIL", "launcher must FAIL without witness");
    assert(
      launcher.failures.some(
        (f) =>
          f.includes(RUNTIME_INTEGRITY_VERIFICATION_FAILED) ||
          f.includes("witness") ||
          f.includes(BUNDLE_IDENTITY_MISMATCH),
      ),
      `launcher failure categories: ${launcher.failures.join(" | ")}`,
    );

    let bootstrapThrew = false;
    try {
      await bootstrapIntegrityPath(tempRoot);
    } catch (error) {
      bootstrapThrew = true;
      assert(error instanceof RuntimeDeterminismError, "bootstrap throws RuntimeDeterminismError");
      assert(
        error.message.includes(RUNTIME_INTEGRITY_VERIFICATION_FAILED),
        `bootstrap message: ${error.message}`,
      );
      // Same failure family as launcher report
      assert(
        launcher.failures.some((f) => f.includes(RUNTIME_INTEGRITY_VERIFICATION_FAILED)),
        "launcher and bootstrap share Runtime integrity failure wording",
      );
    }
    assert(bootstrapThrew, "bootstrap must reject the same tampered bundle");
  } finally {
    fs.rmSync(tempRoot, { recursive: true, force: true });
  }
}

async function main(): Promise<void> {
  console.log("OBS-3G2-B.6.6 — Launcher / bootstrap certification parity...\n");
  if (!fs.existsSync(path.join(EXPO_BUNDLE_ROOT, "manifest.json"))) {
    console.error(`SKIP: staged bundle missing at ${EXPO_BUNDLE_ROOT}`);
    process.exit(1);
  }

  const tests: Array<[string, () => Promise<void>]> = [
    ["launcher PASS matches bootstrap integrity", test_launcher_matches_bootstrap_pass],
    ["launcher FAIL matches bootstrap rejection", test_launcher_matches_bootstrap_fail],
  ];

  for (const [name, fn] of tests) {
    process.stdout.write(`  ${name}... `);
    await fn();
    console.log("OK");
  }

  console.log(`\nAll ${tests.length} OBS-3G2-B.6.6 parity tests passed.`);
}

main().catch((error: unknown) => {
  console.error(error);
  process.exit(1);
});
