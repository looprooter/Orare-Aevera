/**
 * OBS-3F — Single runtime certification gate.
 * Run: npm run certify-runtime (from AstroApp/)
 *      poetry run python scripts/certify_runtime.py (from repo root)
 */

import { spawnSync } from "node:child_process";
import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";

import {
  auditRuntimeDependencyClosure,
  bootstrapCertifiedOffline,
  CERTIFIED_OFFLINE_ATOMIC_T,
  ensureBundleWitnessCurrent,
  probeCalendarSnapshot,
  probeCosmologyState,
  resetOfflineCertificationRuntime,
  stableStringify,
} from "../src/runtime/bootstrap/OfflineCertification";
import { getRuntimeAttestation } from "../src/runtime/bootstrap/RuntimeCertification";
import {
  compareDeterminismVectors,
  createRuntimeAttestation,
  loadFrozenDeterminismVectors,
  nowMs,
  writeCertificationRegistry,
  writeFrozenDeterminismVectors,
  type RuntimeCertificationBenchmark,
  type DeterminismVectorSet,
} from "../src/runtime/bootstrap/RuntimeCertification";
import { resolveExpoBundleRoot } from "../src/runtime/bootstrap/ResolvedRuntimeBundle";
import { verifyRuntimeBundle } from "../src/runtime/bootstrap/RuntimeBundleVerifier";
import { setRuntimeExecutionPolicyForTests } from "../src/runtime/bootstrap/RuntimeExecutionPolicy";

const HERE = path.dirname(fileURLToPath(import.meta.url));
const ASTRO_APP = path.resolve(HERE, "..");
const REPO_ROOT = path.resolve(ASTRO_APP, "..");

const CERTIFICATION_SUITES = [
  "tests/test_runtime_bundle_verification.ts",
  "tests/offline/test_offline_runtime.ts",
  "tests/offline/test_offline_expo.ts",
  "tests/offline/test_offline_web.ts",
  "tests/offline/test_offline_desktop.ts",
  "tests/offline/test_runtime_dependency_closure.ts",
  "tests/offline/test_runtime_determinism.ts",
  "tests/test_shell_runtime_bootstrap.ts",
  "tests/test_runtime_execution_policy.ts",
  "tests/test_calendar_runtime_bundle_injection.ts",
  "tests/test_cosmology_runtime_bundle_injection.ts",
  "tests/test_runtime_abi_semantics.ts",
  "tests/test_runtime_certification_closure.ts",
] as const;

function assert(condition: boolean, message: string): void {
  if (!condition) {
    throw new Error(message);
  }
}

function runSuite(relativePath: string): void {
  const env = { ...process.env };
  delete env.EXPO_PUBLIC_RUNTIME_MODE;
  const result = spawnSync("npx", ["tsx", relativePath], {
    cwd: ASTRO_APP,
    stdio: "inherit",
    shell: true,
    env,
  });
  if (result.status !== 0) {
    throw new Error(`certification suite failed: ${relativePath}`);
  }
}

async function measureCertificationBenchmark(): Promise<{
  benchmark: RuntimeCertificationBenchmark;
  bundle: Awaited<ReturnType<typeof loadResolvedRuntimeBundle>>;
  verification: Awaited<ReturnType<typeof verifyRuntimeBundle>>;
}> {
  const { loadResolvedRuntimeBundle, validateResolvedRuntimeBundle } = await import(
    "../src/runtime/bootstrap/ResolvedRuntimeBundle"
  );
  type LoadedBundle = Awaited<ReturnType<typeof loadResolvedRuntimeBundle>>;

  await resetOfflineCertificationRuntime();
  setRuntimeExecutionPolicyForTests("certified");
  process.env.EXPO_PUBLIC_RUNTIME_MODE = "release";

  const bundleRoot = resolveExpoBundleRoot({ repoRoot: REPO_ROOT });
  const totalStart = nowMs();

  const resolveStart = nowMs();
  ensureBundleWitnessCurrent(bundleRoot);
  const bundle: LoadedBundle = await loadResolvedRuntimeBundle({ bundleRoot, shell: "expo" });
  validateResolvedRuntimeBundle(bundle);
  const bundleResolutionMs = nowMs() - resolveStart;

  const verifyStart = nowMs();
  const { verifyRuntimeBundleIntegrity } = await import("../src/runtime/bootstrap/RuntimeBundleVerifier");
  await verifyRuntimeBundleIntegrity(bundle);
  const witnessVerificationMs = nowMs() - verifyStart;

  const initStart = nowMs();
  const { initializeRuntimeFromBundle } = await import("../src/runtime/bootstrap/RuntimeBootstrap");
  await initializeRuntimeFromBundle({ runtimeBundle: bundle });
  const runtimeInitializationMs = nowMs() - initStart;

  const calendarStart = nowMs();
  await probeCalendarSnapshot(CERTIFIED_OFFLINE_ATOMIC_T);
  const calendarInitializationMs = nowMs() - calendarStart;

  const cosmologyStart = nowMs();
  await probeCosmologyState(CERTIFIED_OFFLINE_ATOMIC_T);
  const firstCosmologyQueryMs = nowMs() - cosmologyStart;

  const totalColdStartMs = nowMs() - totalStart;
  const verification = await verifyRuntimeBundle(bundle);

  return {
    bundle,
    verification,
    benchmark: {
      bundle_resolution_ms: Math.round(bundleResolutionMs),
      witness_verification_ms: Math.round(witnessVerificationMs),
      runtime_initialization_ms: Math.round(runtimeInitializationMs),
      calendar_initialization_ms: Math.round(calendarInitializationMs),
      cosmology_initialization_ms: Math.round(runtimeInitializationMs),
      first_cosmology_query_ms: Math.round(firstCosmologyQueryMs),
      total_cold_start_ms: Math.round(totalColdStartMs),
    },
  };
}

async function collectDeterminismVectors(): Promise<DeterminismVectorSet> {
  await resetOfflineCertificationRuntime();
  await bootstrapCertifiedOffline({ shell: "expo", repoRoot: REPO_ROOT });
  return {
    atomic_t: CERTIFIED_OFFLINE_ATOMIC_T,
    calendar_snapshot: await probeCalendarSnapshot(CERTIFIED_OFFLINE_ATOMIC_T),
    cosmology_state: await probeCosmologyState(CERTIFIED_OFFLINE_ATOMIC_T),
  };
}

function printBenchmark(benchmark: RuntimeCertificationBenchmark): void {
  console.log("\nRuntime Certification Benchmark\n");
  console.log(`  Bundle resolution:        ${benchmark.bundle_resolution_ms}ms`);
  console.log(`  Witness verification:   ${benchmark.witness_verification_ms}ms`);
  console.log(`  Runtime initialization: ${benchmark.runtime_initialization_ms}ms`);
  console.log(`  Calendar initialization:${benchmark.calendar_initialization_ms}ms`);
  console.log(`  Cosmology initialization: ${benchmark.cosmology_initialization_ms}ms`);
  console.log(`  First cosmology query:    ${benchmark.first_cosmology_query_ms}ms`);
  console.log(`  Total cold start:         ${benchmark.total_cold_start_ms}ms`);
}

async function main(): Promise<void> {
  const updateVectors = process.argv.includes("--update-vectors");
  const skipSuites = process.argv.includes("--skip-suites");

  console.log("OBS-3F — Runtime Certification Gate\n");

  const expoBundleRoot = resolveExpoBundleRoot({ repoRoot: REPO_ROOT });
  if (!fs.existsSync(path.join(expoBundleRoot, "manifest.json"))) {
    console.error(`Staged runtime bundle missing at ${expoBundleRoot}`);
    process.exit(1);
  }

  ensureBundleWitnessCurrent(expoBundleRoot);

  console.log("Phase 1 — Benchmark + determinism vectors...");
  const { benchmark, bundle, verification } = await measureCertificationBenchmark();
  printBenchmark(benchmark);

  const liveVectors = await collectDeterminismVectors();
  let frozenVectors = loadFrozenDeterminismVectors(REPO_ROOT, CERTIFIED_OFFLINE_ATOMIC_T);

  if (!frozenVectors) {
    if (updateVectors) {
      const vectorDir = writeFrozenDeterminismVectors(REPO_ROOT, liveVectors);
      console.log(`\nFrozen determinism vectors written: ${vectorDir}`);
      frozenVectors = liveVectors;
    } else {
      throw new Error(
        "Frozen determinism vectors missing — run with --update-vectors to establish baseline",
      );
    }
  }

  const vectorCompare = compareDeterminismVectors(liveVectors, frozenVectors, stableStringify);
  assert(vectorCompare.calendarMatch, "calendar.snapshot determinism vector mismatch");
  assert(vectorCompare.cosmologyMatch, "cosmology.state determinism vector mismatch");
  console.log("\nDeterminism vectors: MATCH");

  const attestation = createRuntimeAttestation({
    bundle,
    verification,
    shell: "expo",
    policy: "certified",
    offline: true,
    deterministic: true,
  });

  const attestationFromBootstrap = getRuntimeAttestation();
  if (attestationFromBootstrap) {
    assert(attestationFromBootstrap.bundle_id === bundle.manifest.bundle_id, "bootstrap attestation");
  }

  console.log("\nRuntime attestation:");
  console.log(
    JSON.stringify(
      {
        status: attestation.status,
        bundle_id: attestation.bundle_id,
        integrity: attestation.integrity,
        offline: attestation.offline,
        deterministic: attestation.deterministic,
      },
      null,
      2,
    ),
  );

  const dependencyAudit = auditRuntimeDependencyClosure(REPO_ROOT);

  const registryRoot = writeCertificationRegistry({
    repoRoot: REPO_ROOT,
    bundle,
    verification,
    attestation,
    benchmark,
    dependencyAudit,
    determinism: liveVectors,
    shellsCertified: ["expo", "web", "desktop"],
  });
  console.log(`\nCertification registry: ${registryRoot}`);

  if (!skipSuites) {
    console.log("\nPhase 2 — Certification test suites...");
    for (const suite of CERTIFICATION_SUITES) {
      process.stdout.write(`  ${path.basename(suite)}... `);
      runSuite(suite);
      console.log("OK");
    }
  }

  console.log("\nCERTIFY_RUNTIME_OK");
  delete process.env.EXPO_PUBLIC_RUNTIME_MODE;
}

main().catch((error: unknown) => {
  console.error(error);
  process.exit(1);
});
