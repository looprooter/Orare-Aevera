import { useState } from "react";
import { Pressable, StyleSheet, Text, View } from "react-native";

import { ObservatoryDataTree } from "@/components/ObservatoryDataTree";
import { metadataForDisplay } from "@/lib/fieldMetadata";
import { OBS_ACCENT, sectionBoxStyle } from "@/lib/observatoryTheme";
import type { FieldMetadata } from "@/types/fieldMetadata";

type Props = {
  fieldId: string;
  metadata: FieldMetadata;
  fieldMetadata?: Record<string, FieldMetadata>;
  depth: number;
};

export function MetadataCollapsible({ fieldId, metadata, fieldMetadata, depth }: Props) {
  const [open, setOpen] = useState(false);

  return (
    <View style={{ paddingLeft: depth * 10, marginTop: 4 }}>
      <Pressable
        style={({ pressed }) => [
          styles.header,
          sectionBoxStyle(open),
          pressed && styles.headerPressed,
        ]}
        onPress={() => setOpen((v) => !v)}
        accessibilityRole="button"
        accessibilityState={{ expanded: open }}
      >
        <Text style={styles.label}>metadata</Text>
        <Text style={styles.hint}>{fieldId}</Text>
      </Pressable>
      {open ? (
        <ObservatoryDataTree
          data={metadataForDisplay(metadata)}
          depth={depth + 1}
          fieldMetadata={fieldMetadata}
        />
      ) : null}
    </View>
  );
}

const styles = StyleSheet.create({
  header: {
    flexDirection: "row",
    alignItems: "center",
    justifyContent: "space-between",
    paddingHorizontal: 10,
    paddingVertical: 6,
    gap: 8,
  },
  headerPressed: {
    opacity: 0.88,
  },
  label: {
    color: OBS_ACCENT,
    fontSize: 12,
    fontWeight: "600",
    letterSpacing: 0.3,
  },
  hint: {
    color: "#556",
    fontSize: 10,
    fontFamily: "monospace",
    flex: 1,
    textAlign: "right",
  },
});
