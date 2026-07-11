/** Bootstrap path invariants — single certification pipeline. */

import fs from "node:fs";
import path from "node:path";

import {
  selectBootstrapTransport,
} from "../../src/runtime/bootstrap/RuntimeBootstrap";
import {
  buildResolvedRuntimeBundle,
  loadRuntimeBundleManifest,
  validateResolvedRuntimeBundle,
} from "../../src/runtime/bootstrap/ResolvedRuntimeBundle";
import { verifyRuntimeBundleIntegrity } from "../../src/runtime/bootstrap/RuntimeBundleVerifier";
import { assertInvariant, type InvariantResult, runInvariant } from "./harness";
import { readText, REPO_ROOT, resolveInvariantBundleRoot } from "./paths";

export async function runBootstrapInvariants(): Promise<InvariantResult[]> {
  const category = "Bootstrap Path";
  const bootstrapSrc = path.join(
    REPO_ROOT,
    "AstroApp",
    "src",
    "runtime",
    "bootstrap",
    "RuntimeBootstrap.ts",
  );
  const certifySrc = path.join(
    REPO_ROOT,
    "AstroApp",
    "src",
    "runtime",
    "bootstrap",
    "RuntimeBundleCertification.ts",
  );

  return [
    await runInvariant(category, "selectBootstrapTransport delegates to createBundleTransport", () => {
      const text = readText(bootstrapSrc);
      assertInvariant(
        text.includes("export function selectBootstrapTransport"),
        "selectBootstrapTransport missing",
      );
      assertInvariant(
        /selectBootstrapTransport[\s\S]*?return createBundleTransport\(bundleRoot\)/.test(text),
        "selectBootstrapTransport must return createBundleTransport(bundleRoot)",
      );
    }),
    await runInvariant(category, "bootstrapRuntime uses selectBootstrapTransport → verifyRuntimeBundleIntegrity", () => {
      const text = readText(bootstrapSrc);
      assertInvariant(
        text.includes("selectBootstrapTransport(bundle.bundle_root)"),
        "bootstrap must call selectBootstrapTransport",
      );
      assertInvariant(
        text.includes("verifyRuntimeBundleIntegrity(bundle, { transport })"),
        "bootstrap must call verifyRuntimeBundleIntegrity with transport",
      );
      assertInvariant(
        !text.includes("computeBundleManifestWitnessDigestSync("),
        "bootstrap must not use sync witness helper as alternate verifier",
      );
    }),
    await runInvariant(category, "certifyRuntimeBundleRoot uses identical pipeline", () => {
      const text = readText(certifySrc);
      assertInvariant(
        text.includes("selectBootstrapTransport(bundle.bundle_root)"),
        "certify must call selectBootstrapTransport",
      );
      assertInvariant(
        text.includes("verifyRuntimeBundleIntegrity(bundle, { transport, mode })"),
        "certify must call verifyRuntimeBundleIntegrity",
      );
      assertInvariant(
        text.includes("No parallel verifier") || text.includes("No launcher-specific"),
        "certify module must document single-pipeline constraint",
      );
    }),
    await runInvariant(category, "live certify path PASS via selectBootstrapTransport", async () => {
      const root = resolveInvariantBundleRoot();
      const manifest = await loadRuntimeBundleManifest(root);
      const bundle = buildResolvedRuntimeBundle({
        bundleRoot: root,
        shell: "expo",
        manifest,
      });
      validateResolvedRuntimeBundle(bundle);
      const transport = selectBootstrapTransport(bundle.bundle_root);
      assertInvariant(transport.kind === "filesystem", "staged root must use filesystem transport");
      const verification = await verifyRuntimeBundleIntegrity(bundle, {
        transport,
        mode: "enforce",
      });
      if (!verification.valid) {
        throw new Error(`bootstrap integrity FAIL: ${verification.failures.join("; ")}`);
      }
    }),
    await runInvariant(category, "no shell-specific verifier modules", () => {
      const bootstrapDir = path.join(REPO_ROOT, "AstroApp", "src", "runtime", "bootstrap");
      const forbidden = [
        "ShellVerifier.ts",
        "ExpoVerifier.ts",
        "WebVerifier.ts",
        "DesktopVerifier.ts",
        "AlternateVerifier.ts",
      ];
      for (const name of forbidden) {
        assertInvariant(
          !fs.existsSync(path.join(bootstrapDir, name)),
          `forbidden alternate verifier present: ${name}`,
        );
      }
    }),
  ];
}
