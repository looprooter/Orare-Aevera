/** Launcher ↔ RuntimeBootstrap parity invariants. */

import fs from "node:fs";
import os from "node:os";
import path from "node:path";

import {
  certifyRuntimeBundleRoot,
} from "../../src/runtime/bootstrap/RuntimeBundleCertification";
import {
  formatBootstrapTransportLabel,
  selectBootstrapTransport,
} from "../../src/runtime/bootstrap/RuntimeBootstrap";
import {
  buildResolvedRuntimeBundle,
  loadRuntimeBundleManifest,
  validateResolvedRuntimeBundle,
} from "../../src/runtime/bootstrap/ResolvedRuntimeBundle";
import {
  RUNTIME_INTEGRITY_VERIFICATION_FAILED,
} from "../../src/runtime/bootstrap/RuntimeExecutionPolicy";
import { verifyRuntimeBundleIntegrity } from "../../src/runtime/bootstrap/RuntimeBundleVerifier";
import { RuntimeDeterminismError } from "../../src/runtime/runtimeDeterminismError";
import { assertInvariant, type InvariantResult, runInvariant } from "./harness";
import {
  copyDirSync,
  rebindManifestWitness,
  resolveInvariantBundleRoot,
} from "./paths";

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

export async function runLauncherInvariants(): Promise<InvariantResult[]> {
  const category = "Launcher Parity";
  return [
    await runInvariant(category, "launcher PASS matches bootstrap PASS", async () => {
      const root = resolveInvariantBundleRoot();
      const launcher = await certifyRuntimeBundleRoot({
        bundleRoot: root,
        shell: "expo",
        mode: "enforce",
        policy: "certified",
      });
      assertInvariant(launcher.status === "PASS", `launcher FAIL: ${launcher.failures.join(" ")}`);

      const bootstrap = await bootstrapIntegrityPath(root);
      assertInvariant(bootstrap.verification.valid, "bootstrap integrity must PASS");
      assertInvariant(
        formatBootstrapTransportLabel(bootstrap.transport.kind) === launcher.transport,
        "transport labels must match",
      );
      if (bootstrap.verification.valid) {
        assertInvariant(
          bootstrap.verification.witnessSummary.bundle_manifest_sha256 === launcher.witnessDigest,
          "witness digests must match",
        );
        assertInvariant(
          bootstrap.verification.bundleId === launcher.bundleId,
          "bundle identity must match",
        );
      }
    }),
    await runInvariant(category, "launcher FAIL matches bootstrap RuntimeDeterminismError", async () => {
      const root = resolveInvariantBundleRoot();
      const tempRoot = fs.mkdtempSync(path.join(os.tmpdir(), "orae-inv-launcher-"));
      try {
        copyDirSync(root, tempRoot);
        rebindManifestWitness(tempRoot);
        fs.unlinkSync(path.join(tempRoot, "witnesses", "bundle_manifest.sha256"));

        const launcher = await certifyRuntimeBundleRoot({
          bundleRoot: tempRoot,
          shell: "expo",
          mode: "enforce",
          policy: "certified",
        });
        assertInvariant(launcher.status === "FAIL", "launcher must FAIL without witness");
        assertInvariant(
          launcher.failures.some((f) => f.includes(RUNTIME_INTEGRITY_VERIFICATION_FAILED)),
          `launcher failure categories: ${launcher.failures.join(" | ")}`,
        );

        let bootstrapThrew = false;
        try {
          await bootstrapIntegrityPath(tempRoot);
        } catch (error) {
          bootstrapThrew = true;
          assertInvariant(
            error instanceof RuntimeDeterminismError,
            "bootstrap throws RuntimeDeterminismError",
          );
          assertInvariant(
            error.message.includes(RUNTIME_INTEGRITY_VERIFICATION_FAILED),
            `bootstrap message: ${error.message}`,
          );
        }
        assertInvariant(bootstrapThrew, "bootstrap must throw on missing witness");
      } finally {
        fs.rmSync(tempRoot, { recursive: true, force: true });
      }
    }),
  ];
}
