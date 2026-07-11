/** OBS-3DB — Runtime bundle bootstrap contract (distribution infrastructure). */

export {
  BUNDLE_MANIFEST_FILENAME,
  BUNDLE_WITNESS_FILENAME,
  RESOLVED_RUNTIME_BUNDLE_SCHEMA,
  RUNTIME_BUNDLE_MANIFEST_SCHEMA,
  buildResolvedRuntimeBundle,
  joinBundlePath,
  loadResolvedRuntimeBundle,
  loadRuntimeBundleManifest,
  resolveDesktopBundle,
  resolveDesktopBundleRoot,
  resolveExpoBundle,
  resolveExpoBundleRoot,
  resolveWebBundle,
  resolveWebBundleRoot,
  resolveWitnessPaths,
  validateResolvedRuntimeBundle,
  validateRuntimeBundleManifest,
} from "./ResolvedRuntimeBundle";

export {
  allowsArtifactDiscovery,
  allowsTestFixtureOverride,
  assertArtifactDiscoveryAllowed,
  assertCertifiedRuntimeBundle,
  BUNDLE_IDENTITY_MISMATCH,
  BUNDLE_VERIFICATION_MODES,
  CERTIFIED_BUNDLE_REQUIRED_MESSAGE,
  CERTIFIED_FIXTURE_FORBIDDEN_MESSAGE,
  DISCOVERY_FORBIDDEN_MESSAGE,
  getBundleVerificationMode,
  getRuntimeExecutionContext,
  getRuntimeExecutionPolicy,
  PYODIDE_RUNTIME_PROVENANCE_MISMATCH,
  requiresBundleVerification,
  requiresResolvedRuntimeBundle,
  resetRuntimeExecutionPolicyForTests,
  RUNTIME_BUNDLE_INTEGRITY_FAILURE,
  RUNTIME_BUNDLE_WITNESS_MISSING,
  RUNTIME_INTEGRITY_VERIFICATION_FAILED,
  setRuntimeExecutionPolicyForTests,
} from "./RuntimeExecutionPolicy";

export type {
  BundleVerificationMode,
  RuntimeExecutionContext,
  RuntimeExecutionPolicy,
} from "./RuntimeExecutionPolicy";

export {
  bundleSupportsVerification,
  computeBundleManifestWitnessDigest,
  computeBundleManifestWitnessDigestSync,
  verifyRuntimeBundle,
  verifyRuntimeBundleIntegrity,
} from "./RuntimeBundleVerifier";

export {
  createBundleTransport,
  FilesystemBundleTransport,
  UrlBundleTransport,
  inventoryFromManifestAndProvenance,
  isFilesystemBundleRoot,
  isUrlBundleRoot,
} from "./BundleTransport";

export type { BundleTransport, BundleTransportKind } from "./BundleTransport";

export {
  certifyRuntimeBundleRoot,
  formatRuntimeBundleCertificationReport,
} from "./RuntimeBundleCertification";

export type {
  CertifyRuntimeBundleRootOptions,
  RuntimeBundleCertificationReport,
} from "./RuntimeBundleCertification";

export {
  assertRuntimeBundleTransportEquivalence,
  compareRuntimeBundleTransportEquivalence,
} from "./RuntimeBundleTransportEquivalence";

export type {
  CompareRuntimeBundleTransportEquivalenceInput,
  TransportEquivalenceFailure,
  TransportEquivalenceLayer,
  TransportEquivalenceResult,
  TransportEquivalenceSuccess,
} from "./RuntimeBundleTransportEquivalence";


export type {
  RuntimeBundleVerificationFailure,
  RuntimeBundleVerificationResult,
  RuntimeBundleVerificationSuccess,
} from "./RuntimeBundleVerifier";

export {
  bootstrapAndInitializeRuntime,
  bootstrapRuntime,
  detectRuntimeShell,
  formatBootstrapTransportLabel,
  getBootstrappedRuntimeBundle,
  getLastBootstrapTransportDiagnostics,
  initializeRuntimeFromBundle,
  resetRuntimeBootstrapForTests,
  resolveExpoRuntimeBundle,
  resolveShellBundleRootForParity,
  resolveShellRuntimeBundle,
  selectBootstrapTransport,
  RUNTIME_BOOTSTRAP_FAILED,
  RUNTIME_BUNDLE_MANIFEST_MISSING,
  RUNTIME_BUNDLE_UNAVAILABLE,
} from "./RuntimeBootstrap";

export type {
  BootstrapRuntimeOptions,
  BootstrapTransportDiagnostics,
  InitializeRuntimeOptions,
  ProductionRuntimeShell,
} from "./RuntimeBootstrap";

export {
  CERTIFIED_RUNTIME_IDENTITY_SCHEMA,
  compareDeterminismVectors,
  createRuntimeAttestation,
  getRuntimeAttestation,
  loadFrozenDeterminismVectors,
  resetRuntimeAttestationForTests,
  RUNTIME_ATTESTATION_SCHEMA,
  RUNTIME_CERTIFICATION_MANIFEST_SCHEMA,
  writeCertificationRegistry,
  writeFrozenDeterminismVectors,
} from "./RuntimeCertification";

export type {
  CertifiedRuntimeIdentity,
  DeterminismVectorSet,
  RuntimeAttestation,
  RuntimeCertificationBenchmark,
  RuntimeCertificationManifest,
} from "./RuntimeCertification";

export type {
  CalendarEngineHandles,
  CosmologyEngineHandles,
  ResolvedRuntimeBundle,
  ResolvedRuntimeBundleWitnessPaths,
  ResolvedShell,
  RuntimeBundleManifest,
} from "./ResolvedRuntimeBundle";
