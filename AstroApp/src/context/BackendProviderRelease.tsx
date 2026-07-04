import {
  createContext,
  useContext,
  useMemo,
  type ReactNode,
} from "react";

import { RuntimeTruthBanner } from "@/components/diagnostics/RuntimeTruthBanner";
import { RuntimeTruthProvider, useRuntimeTruth } from "@/context/RuntimeTruthProvider";

type BackendContextValue = {
  runtimeMode: "release";
  apiBaseUrl: null;
  /** Projection from L2 Oracle attestation — not an independent health check */
  engineReady: boolean | null;
  engineChecking: boolean;
  retryHealthCheck: () => Promise<void>;
};

const BackendContext = createContext<BackendContextValue | null>(null);

export function useBackend(): BackendContextValue {
  const ctx = useContext(BackendContext);
  if (!ctx) {
    throw new Error("useBackend must be used within BackendProvider");
  }
  return ctx;
}

function BackendReleaseInner({ children }: { children: ReactNode }) {
  const truth = useRuntimeTruth();

  const value = useMemo(
    (): BackendContextValue => ({
      runtimeMode: "release",
      apiBaseUrl: null,
      engineReady: truth.oracleExecuting,
      engineChecking: truth.loading,
      retryHealthCheck: truth.refresh,
    }),
    [truth.oracleExecuting, truth.loading, truth.refresh],
  );

  return (
    <BackendContext.Provider value={value}>
      <RuntimeTruthBanner />
      {children}
    </BackendContext.Provider>
  );
}

export function BackendProviderRelease({ children }: { children: ReactNode }) {
  return (
    <RuntimeTruthProvider>
      <BackendReleaseInner>{children}</BackendReleaseInner>
    </RuntimeTruthProvider>
  );
}
