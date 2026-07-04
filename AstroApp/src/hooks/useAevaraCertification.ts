import { useRuntimeTruth } from "@/context/RuntimeTruthProvider";

/** @deprecated Use useRuntimeTruth — retained for diagnostic panel compatibility */
export function useAevaraCertification(): {
  snapshot: ReturnType<typeof useRuntimeTruth>["snapshot"];
  loading: boolean;
  error: string | null;
  refresh: () => Promise<void>;
} {
  const truth = useRuntimeTruth();
  return {
    snapshot: truth.snapshot,
    loading: truth.loading,
    error: truth.error,
    refresh: truth.refresh,
  };
}
