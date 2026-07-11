/** Runtime Bundle Identity invariants. */

import fs from "node:fs";
import path from "node:path";

import {
  buildResolvedRuntimeBundle,
  loadRuntimeBundleManifest,
  validateResolvedRuntimeBundle,
} from "../../src/runtime/bootstrap/ResolvedRuntimeBundle";
import { computeBundleManifestWitnessDigestSync } from "../../src/runtime/bootstrap/RuntimeBundleVerifier";
import { PYODIDE_INDEX_REQUIRED } from "./contract_constants";
import { assertInvariant, type InvariantResult, runInvariant } from "./harness";
import { resolveInvariantBundleRoot } from "./paths";

export async function runIdentityInvariants(): Promise<InvariantResult[]> {
  const category = "Bundle Identity";
  return [
    await runInvariant(category, "bundle root resolvable", () => {
      resolveInvariantBundleRoot();
    }),
    await runInvariant(category, "manifest loads and validates", async () => {
      const root = resolveInvariantBundleRoot();
      const manifest = await loadRuntimeBundleManifest(root);
      const bundle = buildResolvedRuntimeBundle({
        bundleRoot: root,
        shell: "expo",
        manifest,
      });
      validateResolvedRuntimeBundle(bundle);
      assertInvariant(Boolean(manifest.bundle_id), "manifest.bundle_id required");
      assertInvariant(manifest.runtime_version === "1.0", "runtime_version must be 1.0");
    }),
    await runInvariant(category, "witness digest deterministic (double compute)", () => {
      const root = resolveInvariantBundleRoot();
      const a = computeBundleManifestWitnessDigestSync(root);
      const b = computeBundleManifestWitnessDigestSync(root);
      assertInvariant(a === b, "witness digest not stable across repeated compute");
      assertInvariant(/^[a-f0-9]{64}$/.test(a), "witness digest must be sha256 hex");
    }),
    await runInvariant(category, "recorded witness matches live digest", () => {
      const root = resolveInvariantBundleRoot();
      const recorded = fs
        .readFileSync(path.join(root, "witnesses", "bundle_manifest.sha256"), "utf8")
        .trim();
      const live = computeBundleManifestWitnessDigestSync(root);
      assertInvariant(recorded === live, "recorded witness != live digest");
    }),
    await runInvariant(category, "certified Pyodide index members present", () => {
      const root = resolveInvariantBundleRoot();
      const pyodide = path.join(root, "engines", "cosmology", "pyodide");
      for (const name of PYODIDE_INDEX_REQUIRED) {
        assertInvariant(
          fs.existsSync(path.join(pyodide, name)),
          `missing certified member: ${name}`,
        );
      }
    }),
  ];
}
