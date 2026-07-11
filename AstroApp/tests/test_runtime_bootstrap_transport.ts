/**
 * OBS-3G2-B.6.3 / B.6.5 — Bootstrap transport selection tests.
 * Run: npx tsx tests/test_runtime_bootstrap_transport.ts (from AstroApp/)
 *
 * B.6.5: certified enforce accepts URL BundleTransport (local HTTP fixture).
 */

import fs from "node:fs";
import http from "node:http";
import os from "node:os";
import path from "node:path";
import { fileURLToPath } from "node:url";

import {
  createBundleTransport,
  FilesystemBundleTransport,
  UrlBundleTransport,
  inventoryFromManifestAndProvenance,
  isFilesystemBundleRoot,
  isUrlBundleRoot,
} from "../src/runtime/bootstrap/BundleTransport";
import {
  bootstrapRuntime,
  formatBootstrapTransportLabel,
  getLastBootstrapTransportDiagnostics,
  resetRuntimeBootstrapForTests,
  resolveDesktopBundleRoot,
  resolveExpoBundleRoot,
  resolveShellBundleRootForParity,
  resolveWebBundleRoot,
  selectBootstrapTransport,
} from "../src/runtime/bootstrap/RuntimeBootstrap";
import {
  resetRuntimeExecutionPolicyForTests,
  setRuntimeExecutionPolicyForTests,
} from "../src/runtime/bootstrap/RuntimeExecutionPolicy";
import {
  buildResolvedRuntimeBundle,
  type RuntimeBundleManifest,
} from "../src/runtime/bootstrap/ResolvedRuntimeBundle";
import {
  computeBundleManifestWitnessDigestSync,
  verifyRuntimeBundleIntegrity,
} from "../src/runtime/bootstrap/RuntimeBundleVerifier";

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
  const tempRoot = fs.mkdtempSync(path.join(os.tmpdir(), "orae-b65-url-"));
  copyDirSync(EXPO_BUNDLE_ROOT, tempRoot);
  sanitizeToCertifiedInventory(tempRoot);
  return tempRoot;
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

async function test_shell_root_transport_selection(): Promise<void> {
  const fsRoot = EXPO_BUNDLE_ROOT;
  const fsTx = selectBootstrapTransport(fsRoot);
  assert(fsTx.kind === "filesystem", `filesystem path → FilesystemBundleTransport (${fsTx.kind})`);
  assert(isFilesystemBundleRoot(fsRoot), "filesystem root predicate");
  assert(formatBootstrapTransportLabel(fsTx.kind) === "FILESYSTEM", "FILESYSTEM label");

  const assetRoot = "/assets/runtime_bundle/";
  const assetTx = selectBootstrapTransport(assetRoot);
  assert(assetTx.kind === "url", `/assets/ → UrlBundleTransport (${assetTx.kind})`);
  assert(isUrlBundleRoot(assetRoot), "asset URL predicate");
  assert(formatBootstrapTransportLabel(assetTx.kind) === "URL", "URL label");

  const httpsRoot = "https://example.com/assets/runtime_bundle/";
  const httpsTx = selectBootstrapTransport(httpsRoot);
  assert(httpsTx.kind === "url", `https → UrlBundleTransport (${httpsTx.kind})`);

  assert(
    createBundleTransport(fsRoot).kind === fsTx.kind,
    "selectBootstrapTransport must delegate to createBundleTransport",
  );
  assert(
    createBundleTransport(httpsRoot).kind === httpsTx.kind,
    "URL selection must match createBundleTransport",
  );
}

async function test_production_shell_roots_map_to_expected_transport(): Promise<void> {
  for (const shell of ["expo", "web", "desktop"] as const) {
    const root = resolveShellBundleRootForParity({ shell, repoRoot: REPO_ROOT });
    const tx = selectBootstrapTransport(root);
    assert(
      tx.kind === "filesystem",
      `${shell} parity root must be filesystem: ${root} → ${tx.kind}`,
    );
  }

  const webRoot = resolveWebBundleRoot();
  const desktopRoot = resolveDesktopBundleRoot();
  assert(webRoot.includes("/assets/runtime_bundle"), `web root: ${webRoot}`);
  assert(desktopRoot.includes("/assets/runtime_bundle"), `desktop root: ${desktopRoot}`);
  assert(selectBootstrapTransport(webRoot).kind === "url", "web packaged root → URL");
  assert(selectBootstrapTransport(desktopRoot).kind === "url", "desktop packaged root → URL");

  const expoAlias = resolveExpoBundleRoot();
  assert(expoAlias.startsWith("@/"), `expo alias: ${expoAlias}`);
  assert(selectBootstrapTransport(expoAlias).kind === "url", "expo @/ alias → URL transport kind");
}

async function test_bootstrap_records_filesystem_diagnostics(): Promise<void> {
  resetRuntimeBootstrapForTests();
  resetRuntimeExecutionPolicyForTests();
  setRuntimeExecutionPolicyForTests("certified");

  if (!fs.existsSync(path.join(EXPO_BUNDLE_ROOT, "manifest.json"))) {
    throw new Error(`staged bundle missing: ${EXPO_BUNDLE_ROOT}`);
  }

  await bootstrapRuntime({ shell: "expo", repoRoot: REPO_ROOT });
  const diagnostics = getLastBootstrapTransportDiagnostics();
  assert(diagnostics !== null, "diagnostics recorded");
  assert(diagnostics!.transport === "FILESYSTEM", `expected FILESYSTEM: ${diagnostics!.transport}`);
  assert(diagnostics!.verification === "PASS", `expected PASS: ${diagnostics!.verification}`);
  assert(
    diagnostics!.bundleRoot === EXPO_BUNDLE_ROOT ||
      path.normalize(diagnostics!.bundleRoot) === path.normalize(EXPO_BUNDLE_ROOT),
    `bundle root mismatch: ${diagnostics!.bundleRoot}`,
  );
}

async function test_certified_enforce_accepts_url_transport(): Promise<void> {
  // OBS-3G2-B.6.5 — URL roots reach digest verification under enforce.
  const tempRoot = makeCertifiedTempBundle();
  const server = await serveBundleRoot(tempRoot);
  try {
    const manifest = JSON.parse(
      fs.readFileSync(path.join(tempRoot, "manifest.json"), "utf8"),
    ) as RuntimeBundleManifest;
    const urlTransport = new UrlBundleTransport(server.baseUrl);
    const bundle = buildResolvedRuntimeBundle({
      bundleRoot: server.baseUrl,
      shell: "web",
      manifest,
    });

    assert(selectBootstrapTransport(bundle.bundle_root).kind === "url", "URL transport selected");

    const result = await verifyRuntimeBundleIntegrity(bundle, {
      mode: "enforce",
      transport: urlTransport,
    });
    assert(result.valid, `certified URL enforce must PASS: ${JSON.stringify(result)}`);
    if (result.valid) {
      assert(result.witnessSummary.bundle_manifest_sha256.length === 64, "witness recorded");
    }

    // Filesystem regression under the same enforce mode
    const fsResult = await verifyRuntimeBundleIntegrity(
      buildResolvedRuntimeBundle({
        bundleRoot: tempRoot,
        shell: "expo",
        manifest,
      }),
      { mode: "enforce", transport: new FilesystemBundleTransport(tempRoot) },
    );
    assert(fsResult.valid, "certified filesystem enforce must still PASS");
  } finally {
    await server.close();
    fs.rmSync(tempRoot, { recursive: true, force: true });
  }
}

async function main(): Promise<void> {
  console.log("OBS-3G2-B.6.3 / B.6.5 — Bootstrap transport selection...\n");

  const tests: Array<[string, () => Promise<void>]> = [
    ["shell root transport selection", test_shell_root_transport_selection],
    ["production shell roots map to expected transport", test_production_shell_roots_map_to_expected_transport],
    ["bootstrap records filesystem diagnostics", test_bootstrap_records_filesystem_diagnostics],
    ["certified enforce accepts URL transport", test_certified_enforce_accepts_url_transport],
  ];

  for (const [name, fn] of tests) {
    process.stdout.write(`  ${name}... `);
    await fn();
    console.log("OK");
  }

  console.log(`\nAll ${tests.length} bootstrap transport tests passed.`);
}

main().catch((error: unknown) => {
  console.error(error);
  process.exit(1);
});
