/**
 * OBS-3G2-B.6.6 — Launcher / CI Runtime Bundle certification CLI.
 *
 * Invokes the canonical certifyRuntimeBundleRoot entry (same pipeline as
 * RuntimeBootstrap: selectBootstrapTransport → verifyRuntimeBundleIntegrity).
 *
 * Usage (from AstroApp/):
 *   npx tsx scripts/verify_runtime_bundle.ts [bundleRoot...]
 *   npx tsx scripts/verify_runtime_bundle.ts --mode=enforce
 */

import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";

import {
  certifyRuntimeBundleRoot,
  formatRuntimeBundleCertificationReport,
} from "../src/runtime/bootstrap/RuntimeBundleCertification";
import type { BundleVerificationMode } from "../src/runtime/bootstrap/RuntimeExecutionPolicy";

const HERE = path.dirname(fileURLToPath(import.meta.url));
const ASTRO_APP = path.resolve(HERE, "..");
const REPO_ROOT = path.resolve(ASTRO_APP, "..");

function defaultBundleRoots(): string[] {
  return [
    path.join(REPO_ROOT, "dist", "runtime_bundle"),
    path.join(ASTRO_APP, "assets", "runtime_bundle"),
    path.join(REPO_ROOT, "dist", "artifacts", "frontend", "assets", "runtime_bundle"),
    path.join(REPO_ROOT, "dist", "artifacts", "desktop", "assets", "runtime_bundle"),
  ];
}

function parseMode(argv: string[]): BundleVerificationMode {
  const flag = argv.find((a) => a.startsWith("--mode="));
  if (!flag) {
    return "enforce";
  }
  const value = flag.slice("--mode=".length);
  if (value === "enforce" || value === "warn" || value === "skip") {
    return value;
  }
  throw new Error(`invalid --mode=${value} (expected enforce|warn|skip)`);
}

async function main(): Promise<void> {
  const argv = process.argv.slice(2);
  const mode = parseMode(argv);
  const rootsArg = argv.filter((a) => !a.startsWith("-"));
  const roots =
    rootsArg.length > 0 ? rootsArg.map((a) => path.resolve(a)) : defaultBundleRoots();
  const existing = roots.filter((root) => fs.existsSync(path.join(root, "manifest.json")));

  if (existing.length === 0) {
    console.error("Runtime integrity verification failed. Runtime Bundle root missing.");
    for (const root of roots) {
      console.error(`  checked: ${root}`);
    }
    process.exit(1);
  }

  let ok = true;
  for (const root of existing) {
    const report = await certifyRuntimeBundleRoot({
      bundleRoot: root,
      shell: "canonical",
      mode,
      policy: "certified",
    });
    console.log(formatRuntimeBundleCertificationReport(report));
    console.log("");
    if (report.status !== "PASS") {
      ok = false;
    }
  }

  if (!ok) {
    process.exit(1);
  }
  console.log(`Certification status: PASS (${existing.length} Runtime Bundle root(s)).`);
}

main().catch((error: unknown) => {
  const message = error instanceof Error ? error.message : String(error);
  console.error(`Runtime integrity verification failed. ${message}`);
  process.exit(1);
});
