import {
  createContext,
  useContext,
  useMemo,
  type ReactNode,
} from "react";

import { RuntimeTruthBanner } from "@/components/diagnostics/RuntimeTruthBanner";
import { RuntimeTruthProvider, useRuntimeTruth } from "@/context/RuntimeTruthProvider";
import { RuntimeBootstrapProvider } from "@/runtime/bootstrap/RuntimeBootstrapProvider";
import { PyodideHost } from "@/runtime/PyodideHost";
import { STAGE, stagePass } from "@/runtime/stageLog";

type BackendContextValue = {
  runtimeMode: "release";
  apiBaseUrl: null;
  /** Kernel-derived readiness projection — not an independent health check */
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
      engineReady: truth.engineReady,
      engineChecking: truth.loading,
      retryHealthCheck: truth.refresh,
    }),
    [truth.engineReady, truth.loading, truth.refresh],
  );

  return (
    <BackendContext.Provider value={value}>
      <RuntimeTruthBanner />
      {children}
    </BackendContext.Provider>
  );
}

export function BackendProviderRelease({ children }: { children: ReactNode }) {
  stagePass(STAGE.BACKEND_PROVIDER, "release provider tree");
  return (
    <>
      {/* R-2: WebView Pyodide host must mount before certified bootstrap. */}
      <PyodideHost />
      <RuntimeBootstrapProvider>
        <RuntimeTruthProvider>
          <BackendReleaseInner>{children}</BackendReleaseInner>
        </RuntimeTruthProvider>
      </RuntimeBootstrapProvider>
    </>
  );
}
