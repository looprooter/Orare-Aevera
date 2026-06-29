import type { ReactNode } from "react";

import { BackendProviderRelease } from "@/context/BackendProviderRelease";

export { useBackend } from "@/context/BackendProviderRelease";

/**
 * Dev vs release provider — dev branch eliminated at release build time (Phase 27C.5).
 */
export function BackendProvider({ children }: { children: ReactNode }) {
  if (process.env.EXPO_PUBLIC_RUNTIME_MODE === "dev") {
    const { BackendProviderDev } = require("@/context/BackendProviderDev") as typeof import("@/context/BackendProviderDev");
    return <BackendProviderDev>{children}</BackendProviderDev>;
  }
  return <BackendProviderRelease>{children}</BackendProviderRelease>;
}
