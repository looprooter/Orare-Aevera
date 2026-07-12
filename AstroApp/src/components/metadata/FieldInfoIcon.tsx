import { useState } from "react";
import { Pressable, StyleSheet, Text, View } from "react-native";

import { FieldTooltipPanel } from "@/components/metadata/FieldTooltipPanel";
import { resolveAevaraLabel } from "@/lib/presentation/aevaraPresentationContract";
import type { FieldTooltipPayload } from "@/types/fieldMetadata";

type Props = {
  fieldId: string;
  value: unknown;
  tooltip: FieldTooltipPayload | null;
  /** Same UI label shown next to the icon (preferred). */
  displayLabel?: string;
};

export function FieldInfoIcon({ fieldId, value, tooltip, displayLabel }: Props) {
  const [open, setOpen] = useState(false);

  if (!tooltip) {
    return null;
  }

  const label = displayLabel ?? resolveAevaraLabel(fieldId);

  return (
    <View>
      <Pressable
        style={styles.iconBtn}
        onPress={() => setOpen((v) => !v)}
        accessibilityRole="button"
        accessibilityLabel={`${label} field information`}
      >
        <Text style={styles.icon}>ℹ</Text>
      </Pressable>
      {open ? (
        <FieldTooltipPanel
          fieldId={fieldId}
          value={value}
          tooltip={tooltip}
          displayLabel={label}
          variant="astronomy"
        />
      ) : null}
    </View>
  );
}

const styles = StyleSheet.create({
  iconBtn: {
    paddingHorizontal: 6,
    paddingVertical: 2,
  },
  icon: {
    color: "#6af",
    fontSize: 12,
    fontFamily: "monospace",
  },
});
