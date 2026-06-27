import { useState } from "react";
import { Pressable, StyleSheet, Text, View } from "react-native";

import { getAevaraSectionLevelStyle } from "@/lib/presentation/aevaraPresentationContract";
import { sectionBoxStyle } from "@/lib/observatoryTheme";

type Props = {
  title: string;
  defaultOpen?: boolean;
  children: React.ReactNode;
};

export function ObservatoryAccordion({ title, defaultOpen = false, children }: Props) {
  const [open, setOpen] = useState(defaultOpen);

  return (
    <View style={styles.wrap}>
      <Pressable
        style={({ pressed }) => [
          styles.sectionButton,
          sectionBoxStyle(open),
          open && styles.sectionButtonOpen,
          pressed && styles.sectionButtonPressed,
        ]}
        onPress={() => setOpen((v) => !v)}
        accessibilityRole="button"
        accessibilityState={{ expanded: open }}
      >
        <Text style={[styles.sectionButtonText, open && styles.sectionButtonTextOpen]}>
          {title}
        </Text>
      </Pressable>
      {open ? <View style={styles.body}>{children}</View> : null}
    </View>
  );
}

const panelTypo = getAevaraSectionLevelStyle("panel");

const styles = StyleSheet.create({
  wrap: {
    marginBottom: 12,
  },
  sectionButton: {
    paddingHorizontal: 14,
    paddingVertical: 12,
  },
  sectionButtonOpen: {
    borderBottomLeftRadius: 0,
    borderBottomRightRadius: 0,
  },
  sectionButtonPressed: {
    opacity: 0.88,
  },
  sectionButtonText: {
    ...panelTypo,
    textAlign: "center",
  },
  sectionButtonTextOpen: {
    color: panelTypo.color,
  },
  body: {
    paddingHorizontal: 12,
    paddingVertical: 10,
    backgroundColor: "#050505",
    borderWidth: 1,
    borderTopWidth: 0,
    borderColor: "rgba(142, 200, 255, 0.18)",
    borderBottomLeftRadius: 8,
    borderBottomRightRadius: 8,
  },
});
