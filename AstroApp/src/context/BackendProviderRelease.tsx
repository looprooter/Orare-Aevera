import {
  createContext,
  useCallback,
  useContext,
  useEffect,
  useMemo,
  useState,
  type ReactNode,
} from "react";
import { Pressable, StyleSheet, Text, View } from "react-native";
import { useSafeAreaInsets } from "react-native-safe-area-context";

import { getHealth } from "@/engine/facade";
import { AevaranLockError } from "@/platform/aevaraState";
import { verifyRuntimeIdentity } from "@/platform/runtimeIdentity";
import { emitBootstrapTrace } from "@/runtime/bootstrapTrace";
import { resolveInstallRoot } from "@/runtime/installRoot";
import { RuntimeDeterminismError } from "@/runtime/runtimeDeterminismError";
import { assertValidInstallation } from "@/runtime/validateInstallation";

type BackendContextValue = {
  runtimeMode: "release";
  apiBaseUrl: null;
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

export function BackendProviderRelease({ children }: { children: ReactNode }) {
  const insets = useSafeAreaInsets();
  const [engineReady, setEngineReady] = useState<boolean | null>(null);
  const [engineChecking, setEngineChecking] = useState(true);

  const [engineError, setEngineError] = useState<string | null>(null);

  const retryHealthCheck = useCallback(async () => {
    setEngineChecking(true);
    setEngineError(null);
    try {
      await emitBootstrapTrace();
      await resolveInstallRoot();
      await assertValidInstallation();
      await verifyRuntimeIdentity();
      const health = await getHealth();
      setEngineReady(health.status === "ok");
    } catch (error) {
      setEngineReady(false);
      if (error instanceof AevaranLockError || error instanceof RuntimeDeterminismError) {
        setEngineError(error.message);
      }
    } finally {
      setEngineChecking(false);
    }
  }, []);

  useEffect(() => {
    retryHealthCheck();
  }, [retryHealthCheck]);

  const value = useMemo(
    () => ({
      runtimeMode: "release" as const,
      apiBaseUrl: null,
      engineReady,
      engineChecking,
      retryHealthCheck,
    }),
    [engineReady, engineChecking, retryHealthCheck],
  );

  return (
    <BackendContext.Provider value={value}>
      {engineReady === false && !engineChecking ? (
        <View style={[styles.banner, { paddingTop: insets.top + 4 }]}>
          <Text style={styles.bannerTitle}>Embedded engine unavailable</Text>
          <Text style={styles.bannerText} numberOfLines={6}>
            {engineError ??
              "Release mode requires the bundled Orae engine. Reinstall or rebuild the app."}
          </Text>
          <Pressable style={styles.bannerButton} onPress={retryHealthCheck}>
            <Text style={styles.bannerButtonText}>Retry</Text>
          </Pressable>
        </View>
      ) : null}
      {children}
    </BackendContext.Provider>
  );
}

const styles = StyleSheet.create({
  banner: {
    backgroundColor: "#2a1515",
    borderBottomWidth: 1,
    borderBottomColor: "#552222",
    paddingHorizontal: 16,
    paddingBottom: 10,
  },
  bannerTitle: {
    color: "#f88",
    fontWeight: "700",
    fontSize: 13,
    marginBottom: 4,
  },
  bannerText: {
    color: "#ccc",
    fontSize: 11,
    marginBottom: 8,
  },
  bannerButton: {
    alignSelf: "flex-start",
    backgroundColor: "#3a2020",
    paddingHorizontal: 12,
    paddingVertical: 6,
    borderRadius: 4,
  },
  bannerButtonText: {
    color: "#f88",
    fontSize: 12,
    fontWeight: "600",
  },
});
