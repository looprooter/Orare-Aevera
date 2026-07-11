/** BundleTransport invariants — FS ≡ URL. */

import fs from "node:fs";

import {
  createBundleTransport,
  FilesystemBundleTransport,
  UrlBundleTransport,
} from "../../src/runtime/bootstrap/BundleTransport";
import { assertRuntimeBundleTransportEquivalence } from "../../src/runtime/bootstrap/RuntimeBundleTransportEquivalence";
import { assertInvariant, type InvariantResult, runInvariant } from "./harness";
import {
  makeCertifiedTempBundle,
  resolveInvariantBundleRoot,
  startStaticBundleServer,
} from "./paths";

export async function runTransportInvariants(): Promise<InvariantResult[]> {
  const category = "BundleTransport";
  return [
    await runInvariant(category, "transport selection deterministic for FS root", () => {
      const root = resolveInvariantBundleRoot();
      const a = createBundleTransport(root);
      const b = createBundleTransport(root);
      assertInvariant(a.kind === "filesystem", "expected filesystem transport");
      assertInvariant(a.kind === b.kind, "transport kind not deterministic");
    }),
    await runInvariant(category, "FS ↔ URL equivalence gate PASS", async () => {
      const tmp = makeCertifiedTempBundle();
      try {
        const server = await startStaticBundleServer(tmp);
        try {
          await assertRuntimeBundleTransportEquivalence({
            filesystemRoot: tmp,
            urlRoot: server.baseUrl,
            filesystemTransport: new FilesystemBundleTransport(tmp),
            urlTransport: new UrlBundleTransport(server.baseUrl),
            shell: "expo",
          });
        } finally {
          await server.close();
        }
      } finally {
        fs.rmSync(tmp, { recursive: true, force: true });
      }
    }),
  ];
}
