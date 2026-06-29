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

import { getApiBaseUrl, getHealth } from "@/engine/facadeDev";

type BackendContextValue = {
  runtimeMode: "dev";
  apiBaseUrl: string;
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

export function BackendProviderDev({ children }: { children: ReactNode }) {
  const insets = useSafeAreaInsets();
  const [engineReady, setEngineReady] = useState<boolean | null>(null);
  const [engineChecking, setEngineChecking] = useState(true);
  const apiBaseUrl = useMemo(() => getApiBaseUrl(), []);

  const retryHealthCheck = useCallback(async () => {
    setEngineChecking(true);
    try {
      const health = await getHealth();
      setEngineReady(health.status === "ok");
    } catch {
      setEngineReady(false);
    } finally {
      setEngineChecking(false);
    }
  }, []);

  useEffect(() => {
    retryHealthCheck();
  }, [retryHealthCheck]);

  const value = useMemo(
    () => ({
      runtimeMode: "dev" as const,
      apiBaseUrl,
      engineReady,
      engineChecking,
      retryHealthCheck,
    }),
    [apiBaseUrl, engineReady, engineChecking, retryHealthCheck],
  );

  return (
    <BackendContext.Provider value={value}>
      {engineReady === false && !engineChecking ? (
        <View style={[styles.banner, { paddingTop: insets.top + 4 }]}>
          <Text style={styles.bannerTitle}>Dev API not reachable</Text>
          <Text style={styles.bannerText} numberOfLines={3}>
            {`Cannot connect to ${apiBaseUrl}. Start FastAPI: poetry run python -m api.server`}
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
