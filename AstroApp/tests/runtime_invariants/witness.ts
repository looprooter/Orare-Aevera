/** Witness invariants — algorithm stability and transport independence. */

import fs from "node:fs";
import path from "node:path";

import {
  FilesystemBundleTransport,
  UrlBundleTransport,
} from "../../src/runtime/bootstrap/BundleTransport";
import {
  computeBundleManifestWitnessDigest,
  computeBundleManifestWitnessDigestSync,
} from "../../src/runtime/bootstrap/RuntimeBundleVerifier";
import { assertInvariant, type InvariantResult, runInvariant } from "./harness";
import {
  makeCertifiedTempBundle,
  rebindManifestWitness,
  resolveInvariantBundleRoot,
  startStaticBundleServer,
} from "./paths";

export async function runWitnessInvariants(): Promise<InvariantResult[]> {
  const category = "Witness Integrity";
  return [
    await runInvariant(category, "sync digest matches recorded witness", () => {
      const root = resolveInvariantBundleRoot();
      const recorded = fs
        .readFileSync(path.join(root, "witnesses", "bundle_manifest.sha256"), "utf8")
        .trim();
      assertInvariant(
        recorded === computeBundleManifestWitnessDigestSync(root),
        "sync digest != recorded witness",
      );
    }),
    await runInvariant(category, "async FS digest matches sync digest", async () => {
      const root = resolveInvariantBundleRoot();
      const sync = computeBundleManifestWitnessDigestSync(root);
      const tx = new FilesystemBundleTransport(root);
      const asyncDigest = await computeBundleManifestWitnessDigest(root, tx);
      assertInvariant(sync === asyncDigest, "async FS digest != sync digest");
    }),
    await runInvariant(category, "URL transport digest matches filesystem", async () => {
      const tmp = makeCertifiedTempBundle();
      try {
        const sync = computeBundleManifestWitnessDigestSync(tmp);
        const server = await startStaticBundleServer(tmp);
        try {
          const urlTx = new UrlBundleTransport(server.baseUrl);
          const urlDigest = await computeBundleManifestWitnessDigest(server.baseUrl, urlTx);
          assertInvariant(sync === urlDigest, "URL witness != filesystem witness");
        } finally {
          await server.close();
        }
      } finally {
        fs.rmSync(tmp, { recursive: true, force: true });
      }
    }),
    await runInvariant(category, "rebind of identical tree yields identical witness", () => {
      const tmp = makeCertifiedTempBundle();
      try {
        const before = fs
          .readFileSync(path.join(tmp, "witnesses", "bundle_manifest.sha256"), "utf8")
          .trim();
        rebindManifestWitness(tmp);
        const after = fs
          .readFileSync(path.join(tmp, "witnesses", "bundle_manifest.sha256"), "utf8")
          .trim();
        assertInvariant(before === after, "rebind changed witness on identical tree");
      } finally {
        fs.rmSync(tmp, { recursive: true, force: true });
      }
    }),
  ];
}
