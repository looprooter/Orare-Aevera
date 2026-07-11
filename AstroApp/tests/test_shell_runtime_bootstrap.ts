/**
 * OBS-3DE — Shell runtime bundle bootstrap tests (Node).
 * Run: npx tsx tests/test_shell_runtime_bootstrap.ts (from AstroApp/)
 */

import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";

import {
  getInjectedCalendarRuntimeBundleForTests,
  resetCalendarBackendForTests,
} from "../src/engine/runtime/backends/calendarBackend";
import {
  cosmologyBackend,
  getInjectedCosmologyRuntimeBundleForTests,
  resetCosmologyBackendForTests,
} from "../src/engine/runtime/backends/cosmologyBackend";
import { resetRuntimeKernelForTests } from "../src/engine/runtime/kernel/RuntimeKernel";
import {
  bootstrapAndInitializeRuntime,
  bootstrapRuntime,
  getBootstrappedRuntimeBundle,
  resetRuntimeBootstrapForTests,
  resolveShellBundleRootForParity,
  resolveShellRuntimeBundle,
  RUNTIME_BOOTSTRAP_FAILED,
  RUNTIME_BUNDLE_MANIFEST_MISSING,
} from "../src/runtime/bootstrap/RuntimeBootstrap";
import { resolveExpoBundleRoot, resolveWebBundleRoot } from "../src/runtime/bootstrap/ResolvedRuntimeBundle";
import {
  resetRuntimeExecutionPolicyForTests,
  setRuntimeExecutionPolicyForTests,
} from "../src/runtime/bootstrap/RuntimeExecutionPolicy";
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

async function resetRuntimeState(): Promise<void> {
  resetRuntimeBootstrapForTests();
  resetRuntimeExecutionPolicyForTests();
  resetEngineArtifactsCache();
  await resetCalendarBackendForTests();
  await resetCosmologyBackendForTests();
  await resetCosmologySubstrateForTests();
  resetRuntimeKernelForTests();
}

async function resetEngineArtifactsCache(): Promise<void> {
  const { resetEngineArtifactsCacheForTests } = await import("../src/engine/resolveEngineArtifacts");
  resetEngineArtifactsCacheForTests();
}

async function test_expo_bundle_root_resolves(): Promise<void> {
  await resetRuntimeState();
  setRuntimeExecutionPolicyForTests("certified");

  const bundle = await resolveShellRuntimeBundle({ shell: "expo", repoRoot: REPO_ROOT });
  assert(bundle.shell === "expo", "expo shell");
  assert(fs.existsSync(bundle.engines.calendar.wasm), "calendar wasm");
  assert(fs.existsSync(bundle.engines.cosmology.cosmology_bundle), "cosmology zip");
}

async function test_expo_bootstrap_initializes_runtime(): Promise<void> {
  await resetRuntimeState();
  setRuntimeExecutionPolicyForTests("certified");

  const bundle = await bootstrapAndInitializeRuntime({ shell: "expo", repoRoot: REPO_ROOT });
  assert(bundle !== null, "certified bootstrap must return bundle");
  assert(
    getBootstrappedRuntimeBundle()?.manifest.bundle_id === bundle!.manifest.bundle_id,
    "bootstrap must remember bundle",
  );
  assert(
    getInjectedCalendarRuntimeBundleForTests()?.manifest.bundle_id === bundle!.manifest.bundle_id,
    "calendar backend must receive bundle",
  );
  assert(
    getInjectedCosmologyRuntimeBundleForTests()?.manifest.bundle_id === bundle!.manifest.bundle_id,
    "cosmology backend must receive bundle",
  );

  const raw = await cosmologyBackend.execute({
    op: "cosmology.state",
    params: { t: CERTIFIED_T },
  });
  const envelope = JSON.parse(raw) as { status: string };
  assert(envelope.status === "ok", `post-bootstrap execute failed: ${raw}`);
}

async function test_web_static_path_resolves(): Promise<void> {
  await resetRuntimeState();

  const webRoot = resolveShellBundleRootForParity({ shell: "web", repoRoot: REPO_ROOT });
  const urlRoot = resolveWebBundleRoot();
  assert(urlRoot.includes("/assets/runtime_bundle"), `web root must be static asset path: ${urlRoot}`);

  if (fs.existsSync(path.join(webRoot, "manifest.json"))) {
    const bundle = await resolveShellRuntimeBundle({ shell: "web", repoRoot: REPO_ROOT });
    assert(bundle.shell === "web", "web shell");
    assert(fs.existsSync(bundle.engines.calendar.wasm), "web calendar wasm");
  } else {
    const manifest = await import("../src/runtime/bootstrap/ResolvedRuntimeBundle").then((m) =>
      m.loadRuntimeBundleManifest(EXPO_BUNDLE_ROOT),
    );
    const bundle = await import("../src/runtime/bootstrap/ResolvedRuntimeBundle").then((m) =>
      m.buildResolvedRuntimeBundle({ bundleRoot: EXPO_BUNDLE_ROOT, shell: "web", manifest }),
    );
    assert(bundle.shell === "web", "web descriptor shape");
    assert(bundle.manifest.bundle_id.length > 0, "web manifest bundle_id");
  }
}

async function test_desktop_embedded_path_resolves(): Promise<void> {
  await resetRuntimeState();

  const desktopRoot = resolveShellBundleRootForParity({ shell: "desktop", repoRoot: REPO_ROOT });
  if (fs.existsSync(path.join(desktopRoot, "manifest.json"))) {
    const bundle = await resolveShellRuntimeBundle({ shell: "desktop", repoRoot: REPO_ROOT });
    assert(bundle.shell === "desktop", "desktop shell");
  } else {
    const { loadRuntimeBundleManifest, buildResolvedRuntimeBundle } = await import(
      "../src/runtime/bootstrap/ResolvedRuntimeBundle"
    );
    const manifest = await loadRuntimeBundleManifest(EXPO_BUNDLE_ROOT);
    const bundle = buildResolvedRuntimeBundle({
      bundleRoot: EXPO_BUNDLE_ROOT,
      shell: "desktop",
      manifest,
    });
    assert(bundle.shell === "desktop", "desktop descriptor shape");
  }
}

async function test_bundle_parity_across_shells(): Promise<void> {
  const { loadRuntimeBundleManifest, buildResolvedRuntimeBundle } = await import(
    "../src/runtime/bootstrap/ResolvedRuntimeBundle"
  );
  const manifest = await loadRuntimeBundleManifest(EXPO_BUNDLE_ROOT);

  const shells = ["expo", "web", "desktop"] as const;
  const bundles = shells.map((shell) =>
    buildResolvedRuntimeBundle({ bundleRoot: EXPO_BUNDLE_ROOT, shell, manifest }),
  );

  const bundleId = bundles[0]!.manifest.bundle_id;
  for (const bundle of bundles) {
    assert(bundle.manifest.bundle_id === bundleId, "bundle_id parity");
    assert(bundle.engines.calendar.wasm.endsWith("engine.wasm"), "calendar wasm handle");
    assert(bundle.engines.cosmology.cosmology_bundle.endsWith("cosmology_bundle.zip"), "cosmology zip");
  }
}

async function test_certified_missing_bundle_semantic_failure(): Promise<void> {
  await resetRuntimeState();
  setRuntimeExecutionPolicyForTests("certified");

  const badRoot = path.join(REPO_ROOT, "__missing_runtime_bundle_repo__");
  let threw = false;
  try {
    await bootstrapRuntime({ shell: "expo", repoRoot: badRoot });
  } catch (error) {
    threw = true;
    const message = error instanceof RuntimeDeterminismError ? error.message : String(error);
    assert(message.includes(RUNTIME_BOOTSTRAP_FAILED), "semantic bootstrap failure");
    assert(
      message.includes(RUNTIME_BUNDLE_MANIFEST_MISSING) || message.includes("manifest"),
      "manifest missing semantics",
    );
  }
  assert(threw, "certified bootstrap must fail without bundle");
}

async function test_development_bootstrap_optional(): Promise<void> {
  await resetRuntimeState();
  setRuntimeExecutionPolicyForTests("development");

  const bundle = await bootstrapAndInitializeRuntime({
    shell: "expo",
    repoRoot: REPO_ROOT,
  });
  assert(bundle !== null, "development should bootstrap when bundle staged");
}

async function main(): Promise<void> {
  console.log("Shell runtime bundle bootstrap (OBS-3DE)...\n");
  if (!fs.existsSync(path.join(EXPO_BUNDLE_ROOT, "manifest.json"))) {
    console.error(`SKIP: staged bundle missing at ${EXPO_BUNDLE_ROOT}`);
    process.exit(1);
  }

  try {
    await test_expo_bundle_root_resolves();
    await test_expo_bootstrap_initializes_runtime();
    await test_web_static_path_resolves();
    await test_desktop_embedded_path_resolves();
    await test_bundle_parity_across_shells();
    await test_certified_missing_bundle_semantic_failure();
    await test_development_bootstrap_optional();
    console.log("\nSHELL_RUNTIME_BOOTSTRAP_OK");
  } finally {
    await resetRuntimeState();
  }
}

main().catch((error) => {
  console.error("\nShell runtime bootstrap FAILED:", error);
  process.exit(1);
});
