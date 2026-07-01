/** Contract version metadata (Option C — no runtime deps). */

export const ENGINE_CONTRACT_VERSION = "1.0.0";

/** Future compatibility gate; currently accepts all versions. */
export function isContractCompatible(_version: string): boolean {
  return true;
}
