import { useState } from "react";
import { Pressable, StyleSheet, Text, View } from "react-native";

import { FieldTooltipPanel } from "@/components/metadata/FieldTooltipPanel";
import type { FieldTooltipPayload } from "@/types/fieldMetadata";

type Props = {
  fieldId: string;
  value: unknown;
  tooltip: FieldTooltipPayload | null;
};

export function FieldInfoIcon({ fieldId, value, tooltip }: Props) {
  const [open, setOpen] = useState(false);

  if (!tooltip) {
    return null;
  }

  return (
    <View>
      <Pressable
        style={styles.iconBtn}
        onPress={() => setOpen((v) => !v)}
        accessibilityRole="button"
        accessibilityLabel={`${fieldId} field information`}
      >
        <Text style={styles.icon}>ℹ</Text>
      </Pressable>
      {open ? (
        <FieldTooltipPanel
          fieldId={fieldId}
          value={value}
          tooltip={tooltip}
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
