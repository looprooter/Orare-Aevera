import { useCallback, useEffect, useRef, useState } from "react";
import {
  ActivityIndicator,
  Pressable,
  ScrollView,
  StyleSheet,
  Text,
  View,
} from "react-native";
import { SafeAreaView } from "react-native-safe-area-context";

import { AstronomyPlatform } from "@/components/observatory/AstronomyPlatform";
import { AstrologyPlatform } from "@/components/observatory/AstrologyPlatform";
import { DeveloperPlatform } from "@/components/observatory/DeveloperPlatform";
import {
  PlatformSelector,
  type ObservatoryPlatformId,
} from "@/components/observatory/PlatformSelector";
import { useAstNow } from "@/context/AstNowProvider";
import { useFieldMetadata } from "@/hooks/useFieldMetadata";
import { fetchFieldMetadataRegistry } from "@/lib/cosmicApi";
import { aevaraFontSize } from "@/lib/presentation/aevaraPresentationContract";
import {
  guardEnginePresentation,
  isUnresolvedContractError,
  logUnresolvedDetails,
  renderEmptyState,
} from "@/lib/renderEmptyState";
import { getCosmologyLive } from "@/engine/facade";
import type { FieldMetadata } from "@/types/fieldMetadata";
import type { ObservatoryPlatforms } from "@/types/cosmologyLive";

export default function ObservatoryScreen() {
  const { dayEpoch, mayanAtomicS } = useAstNow();
  const [platforms, setPlatforms] = useState<ObservatoryPlatforms | null>(null);
  const [platform, setPlatform] = useState<ObservatoryPlatformId>("astrology");
  const [fieldMetadataRegistry, setFieldMetadataRegistry] = useState<Record<
    string,
    FieldMetadata
  > | null>(null);
  const fieldMetadataApi = useFieldMetadata(fieldMetadataRegistry);
  const metadataLoadedRef = useRef(false);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  /**
   * Field info icons require cosmology.metadata.fields.
   * Do not permanently empty the registry on first failure — Pyodide/Runtime
   * may still be warming while cosmology.live later succeeds.
   */
  const ensureFieldMetadata = useCallback(async () => {
    if (metadataLoadedRef.current) return;
    try {
      const res = await fetchFieldMetadataRegistry();
      const fields = res?.fields;
      if (fields && typeof fields === "object" && Object.keys(fields).length > 0) {
        setFieldMetadataRegistry(fields);
        metadataLoadedRef.current = true;
      }
    } catch {
      // Retry on the next live refresh cycle.
    }
  }, []);

  const load = useCallback(
    async (isRefresh = false, t?: number | null) => {
      if (!isRefresh) setLoading(true);
      if (!isRefresh) setError(null);
      try {
        const data = await getCosmologyLive(t ?? undefined);
        const observatory = guardEnginePresentation(data.view_model.observatory, null);
        if (!observatory) {
          throw new Error("Engine state unavailable");
        }
        setPlatforms(observatory);
        setError(null);
        await ensureFieldMetadata();
      } catch (e) {
        if (!isRefresh) setPlatforms(null);
        if (isUnresolvedContractError(e)) {
          logUnresolvedDetails(e.details);
        }
        setError(e instanceof Error ? e.message : String(e));
      } finally {
        setLoading(false);
      }
    },
    [ensureFieldMetadata],
  );

  useEffect(() => {
    load(false);
    // Live planetary refresh — independent of AST date boundary scheduling.
    const id = setInterval(() => load(true), 5000);
    return () => clearInterval(id);
  }, [load]);

  // Shared AST day rollover: one cosmology refresh aligned to calendar.now.
  useEffect(() => {
    if (dayEpoch === 0) return;
    void load(true, mayanAtomicS);
  }, [dayEpoch, mayanAtomicS, load]);

  return (
    <SafeAreaView style={styles.safe}>
      <ScrollView
        style={styles.scroll}
        contentContainerStyle={styles.content}
        showsVerticalScrollIndicator={false}
      >
        <View style={styles.headerRow}>
          <View style={styles.headerText}>
            <Text style={styles.title}>Aevaran Observatory</Text>
            <Text style={styles.subtitle}>
              Aevaran Engine v1 — real-time predictive observatory
            </Text>
          </View>
          <PlatformSelector selected={platform} onSelect={setPlatform} />
        </View>

        {loading && !platforms && !error ? (
          <View style={styles.loadingBox}>
            <ActivityIndicator color="#8af" />
            <Text style={styles.loadingText}>Loading observatory…</Text>
          </View>
        ) : null}

        {error ? (
          <View style={styles.errorBox}>
            <Text style={styles.errorTitle}>Observatory unavailable</Text>
            <Text style={styles.errorText}>{renderEmptyState(error)}</Text>
            <Pressable style={styles.button} onPress={() => load(false)}>
              <Text style={styles.buttonText}>Retry</Text>
            </Pressable>
          </View>
        ) : null}

        {platforms ? (
          <>
            {platform === "developer" ? (
              <DeveloperPlatform
                sections={platforms.developer}
                fieldMetadata={fieldMetadataApi.registry}
              />
            ) : null}
            {platform === "astronomy" ? (
              <AstronomyPlatform
                platform={platforms.astronomy}
                fieldMetadata={fieldMetadataApi.registry}
              />
            ) : null}
            {platform === "astrology" ? (
              <AstrologyPlatform
                platform={platforms.astrology}
                fieldMetadata={fieldMetadataApi.registry}
              />
            ) : null}
          </>
        ) : null}
      </ScrollView>
    </SafeAreaView>
  );
}

const styles = StyleSheet.create({
  safe: { flex: 1, backgroundColor: "#000000" },
  scroll: { flex: 1 },
  content: { paddingHorizontal: 16, paddingBottom: 40 },
  headerRow: {
    flexDirection: "row",
    alignItems: "flex-start",
    justifyContent: "space-between",
    gap: 12,
    marginTop: 8,
  },
  headerText: { flex: 1 },
  title: {
    color: "#ffffff",
    fontSize: 22,
    fontWeight: "700",
  },
  subtitle: { color: "#666", fontSize: 12, marginTop: 4 },
  loadingBox: { alignItems: "center", marginVertical: 24 },
  loadingText: { color: "#888", marginTop: 8, fontSize: 12 },
  errorBox: {
    backgroundColor: "#111",
    borderRadius: 8,
    padding: 16,
    borderWidth: 1,
    borderColor: "#331111",
    marginBottom: 16,
  },
  errorTitle: {
    color: "#f66",
    fontSize: aevaraFontSize("section"),
    fontWeight: "600",
    marginBottom: 8,
  },
  errorText: {
    color: "#aaa",
    fontSize: aevaraFontSize("variable"),
    marginBottom: 12,
    fontFamily: "monospace",
  },
  button: {
    alignSelf: "flex-start",
    backgroundColor: "#1a2a3a",
    paddingHorizontal: 16,
    paddingVertical: 8,
    borderRadius: 6,
  },
  buttonText: { color: "#8af", fontSize: aevaraFontSize("subsection") },
});
