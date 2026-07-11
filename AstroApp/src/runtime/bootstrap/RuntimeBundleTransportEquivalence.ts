/**
 * OBS-3G2-B.6.4 — Runtime Bundle FS ↔ URL transport equivalence gate.
 *
 * Proves that, for identical Runtime Bundle bytes, transport medium does not
 * affect certification identity. Does not change witness algorithm or policy.
 */

import { RuntimeDeterminismError } from "@/runtime/runtimeDeterminismError";

import {
  FilesystemBundleTransport,
  UrlBundleTransport,
  inventoryFromManifestAndProvenance,
  type BundleTransport,
} from "./BundleTransport";
import {
  BUNDLE_MANIFEST_FILENAME,
  buildResolvedRuntimeBundle,
  type ResolvedShell,
  type RuntimeBundleManifest,
} from "./ResolvedRuntimeBundle";
import {
  computeBundleManifestWitnessDigest,
  verifyRuntimeBundle,
  type RuntimeBundleVerificationResult,
} from "./RuntimeBundleVerifier";

export type TransportEquivalenceLayer = "inventory" | "witness" | "certification";

export type TransportEquivalenceSuccess = {
  ok: true;
  filesystemRoot: string;
  urlRoot: string;
  inventoryCount: number;
  witnessDigest: string;
  filesystemVerification: RuntimeBundleVerificationResult;
  urlVerification: RuntimeBundleVerificationResult;
};

export type TransportEquivalenceFailure = {
  ok: false;
  layer: TransportEquivalenceLayer;
  detail: string;
  filesystemRoot: string;
  urlRoot: string;
  filesystemInventory?: string[];
  urlInventory?: string[];
  filesystemDigest?: string;
  urlDigest?: string;
  filesystemVerification?: RuntimeBundleVerificationResult;
  urlVerification?: RuntimeBundleVerificationResult;
};

export type TransportEquivalenceResult = TransportEquivalenceSuccess | TransportEquivalenceFailure;

export type CompareRuntimeBundleTransportEquivalenceInput = {
  filesystemRoot: string;
  urlRoot: string;
  /** Optional preloaded manifest (must match both roots). */
  manifest?: RuntimeBundleManifest;
  filesystemTransport?: BundleTransport;
  urlTransport?: BundleTransport;
  shell?: ResolvedShell;
};

function diffLists(left: string[], right: string[]): { onlyLeft: string[]; onlyRight: string[] } {
  const rightSet = new Set(right);
  const leftSet = new Set(left);
  return {
    onlyLeft: left.filter((item) => !rightSet.has(item)),
    onlyRight: right.filter((item) => !leftSet.has(item)),
  };
}

/**
 * Compare FS vs URL transport certification identity for the same bundle bytes.
 * Does not throw — returns which layer diverged.
 */
export async function compareRuntimeBundleTransportEquivalence(
  input: CompareRuntimeBundleTransportEquivalenceInput,
): Promise<TransportEquivalenceResult> {
  const filesystemTransport =
    input.filesystemTransport ?? new FilesystemBundleTransport(input.filesystemRoot);
  const urlTransport = input.urlTransport ?? new UrlBundleTransport(input.urlRoot);

  const filesystemInventory = await filesystemTransport.listFiles();
  const urlInventory = await urlTransport.listFiles();

  // URL inventory must match manifest+provenance reconstruction (no FS walk leakage).
  const manifestText = await filesystemTransport.readText(BUNDLE_MANIFEST_FILENAME);
  const manifest =
    input.manifest ?? (JSON.parse(manifestText) as RuntimeBundleManifest);
  const provenanceRel = manifest.engines.cosmology.interpreter.witness_ref;
  const provenance = JSON.parse(await filesystemTransport.readText(provenanceRel)) as {
    files?: Array<{ name?: string }>;
  };
  const reconstructed = inventoryFromManifestAndProvenance(manifest, provenance);

  if (JSON.stringify(urlInventory) !== JSON.stringify(reconstructed)) {
    const { onlyLeft, onlyRight } = diffLists(urlInventory, reconstructed);
    return {
      ok: false,
      layer: "inventory",
      detail: `URL listFiles diverged from manifest/provenance inventory. URL-only: [${onlyLeft.join(", ")}] reconstructed-only: [${onlyRight.join(", ")}]`,
      filesystemRoot: input.filesystemRoot,
      urlRoot: input.urlRoot,
      filesystemInventory,
      urlInventory,
    };
  }

  if (JSON.stringify(filesystemInventory) !== JSON.stringify(urlInventory)) {
    const { onlyLeft, onlyRight } = diffLists(filesystemInventory, urlInventory);
    return {
      ok: false,
      layer: "inventory",
      detail: `FS inventory ≠ URL inventory. FS-only: [${onlyLeft.join(", ")}] URL-only: [${onlyRight.join(", ")}]`,
      filesystemRoot: input.filesystemRoot,
      urlRoot: input.urlRoot,
      filesystemInventory,
      urlInventory,
    };
  }

  const filesystemDigest = await computeBundleManifestWitnessDigest(
    input.filesystemRoot,
    filesystemTransport,
  );
  const urlDigest = await computeBundleManifestWitnessDigest(input.urlRoot, urlTransport);

  if (filesystemDigest !== urlDigest) {
    return {
      ok: false,
      layer: "witness",
      detail: `FS witness ${filesystemDigest} ≠ URL witness ${urlDigest}`,
      filesystemRoot: input.filesystemRoot,
      urlRoot: input.urlRoot,
      filesystemInventory,
      urlInventory,
      filesystemDigest,
      urlDigest,
    };
  }

  const shell = input.shell ?? "expo";
  const filesystemBundle = buildResolvedRuntimeBundle({
    bundleRoot: input.filesystemRoot,
    shell,
    manifest,
  });
  const urlBundle = buildResolvedRuntimeBundle({
    bundleRoot: input.urlRoot,
    shell: shell === "canonical" ? "web" : shell,
    manifest,
  });

  const filesystemVerification = await verifyRuntimeBundle(filesystemBundle, filesystemTransport);
  const urlVerification = await verifyRuntimeBundle(urlBundle, urlTransport);

  if (filesystemVerification.valid !== urlVerification.valid) {
    return {
      ok: false,
      layer: "certification",
      detail: `certification validity diverged: FS=${filesystemVerification.valid} URL=${urlVerification.valid}`,
      filesystemRoot: input.filesystemRoot,
      urlRoot: input.urlRoot,
      filesystemDigest,
      urlDigest,
      filesystemVerification,
      urlVerification,
    };
  }

  if (filesystemVerification.valid && urlVerification.valid) {
    if (
      filesystemVerification.witnessSummary.bundle_manifest_sha256 !==
      urlVerification.witnessSummary.bundle_manifest_sha256
    ) {
      return {
        ok: false,
        layer: "certification",
        detail: "certification witness summary diverged across transports",
        filesystemRoot: input.filesystemRoot,
        urlRoot: input.urlRoot,
        filesystemDigest,
        urlDigest,
        filesystemVerification,
        urlVerification,
      };
    }
  } else if (!filesystemVerification.valid && !urlVerification.valid) {
    const fsFailures = [...filesystemVerification.failures].sort().join("|");
    const urlFailures = [...urlVerification.failures].sort().join("|");
    if (fsFailures !== urlFailures) {
      return {
        ok: false,
        layer: "certification",
        detail: `failure categories diverged: FS=[${fsFailures}] URL=[${urlFailures}]`,
        filesystemRoot: input.filesystemRoot,
        urlRoot: input.urlRoot,
        filesystemDigest,
        urlDigest,
        filesystemVerification,
        urlVerification,
      };
    }
  }

  return {
    ok: true,
    filesystemRoot: input.filesystemRoot,
    urlRoot: input.urlRoot,
    inventoryCount: filesystemInventory.length,
    witnessDigest: filesystemDigest,
    filesystemVerification,
    urlVerification,
  };
}

/**
 * Named certification gate: throw if FS and URL transports disagree on identity.
 */
export async function assertRuntimeBundleTransportEquivalence(
  input: CompareRuntimeBundleTransportEquivalenceInput,
): Promise<TransportEquivalenceSuccess> {
  const result = await compareRuntimeBundleTransportEquivalence(input);
  if (result.ok) {
    return result;
  }
  throw new RuntimeDeterminismError(
    `Runtime Bundle transport equivalence failed at ${result.layer}: ${result.detail}`,
  );
}
