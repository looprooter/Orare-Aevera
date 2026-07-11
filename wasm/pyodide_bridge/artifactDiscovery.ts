/**
 * OBS-3DD — artifact discovery gate messages (pyodide_bridge; mirrors bootstrap policy).
 */

export const DISCOVERY_FORBIDDEN_MESSAGE =
  "Artifact discovery is not permitted in certified runtime.";

export const CERTIFIED_PACKAGE_REQUIRED_MESSAGE =
  "Certified Runtime cannot execute without a resolved runtime package. Runtime Bundle required.";

export function assertArtifactDiscoveryAllowed(allowDiscovery: boolean | undefined): void {
  if (allowDiscovery === false) {
    throw new Error(DISCOVERY_FORBIDDEN_MESSAGE);
  }
}

export function assertRuntimePackageOrDiscovery(
  runtimePackage: unknown,
  allowDiscovery: boolean | undefined,
): void {
  if (runtimePackage) {
    return;
  }
  if (allowDiscovery === false) {
    throw new Error(CERTIFIED_PACKAGE_REQUIRED_MESSAGE);
  }
}
