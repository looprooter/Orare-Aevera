import type { ReactNode } from "react";

/** Release stub — dev provider must not be bundled in offline builds. */
export function BackendProviderDev(_props: { children: ReactNode }) {
  throw new Error("Dev BackendProvider unavailable in release builds");
}

export function useBackend(): never {
  throw new Error("Dev useBackend unavailable in release builds");
}
