import { Pressable, StyleSheet, Text, View } from "react-native";
import { useSafeAreaInsets } from "react-native-safe-area-context";

import { useRuntimeTruthOptional } from "@/context/RuntimeTruthProvider";

/**
 * Phase 5D — attestation-driven status banner (projection only, not a gate).
 */
export function RuntimeTruthBanner() {
  const insets = useSafeAreaInsets();
  const truth = useRuntimeTruthOptional();

  if (!truth || truth.loading || !truth.banner) {
    return null;
  }

  return (
    <View style={[styles.banner, { paddingTop: insets.top + 4 }]}>
      <Text style={styles.title}>{truth.banner.title}</Text>
      <Text style={styles.detail} numberOfLines={4}>
        {truth.banner.detail}
      </Text>
      {truth.summaryLine ? (
        <Text style={styles.summary} numberOfLines={2}>
          {truth.summaryLine}
        </Text>
      ) : null}
      <Pressable style={styles.button} onPress={() => void truth.refresh()}>
        <Text style={styles.buttonText}>Refresh attestation</Text>
      </Pressable>
    </View>
  );
}

const styles = StyleSheet.create({
  banner: {
    backgroundColor: "#1a1a2a",
    borderBottomWidth: 1,
    borderBottomColor: "#334",
    paddingHorizontal: 16,
    paddingBottom: 10,
  },
  title: { color: "#fa0", fontWeight: "700", fontSize: 13, marginBottom: 4 },
  detail: { color: "#ccc", fontSize: 11, marginBottom: 6 },
  summary: { color: "#8af", fontSize: 10, fontFamily: "monospace", marginBottom: 8 },
  button: {
    alignSelf: "flex-start",
    backgroundColor: "#252535",
    paddingHorizontal: 12,
    paddingVertical: 6,
    borderRadius: 4,
  },
  buttonText: { color: "#8af", fontSize: 12, fontWeight: "600" },
});
