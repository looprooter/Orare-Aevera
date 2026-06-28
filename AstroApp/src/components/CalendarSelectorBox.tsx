import { useState } from "react";
import {
  Modal,
  Pressable,
  ScrollView,
  StyleSheet,
  Text,
  View,
} from "react-native";

import { staticPanelBoxStyle } from "@/lib/observatoryTheme";

export type SelectorOption = {
  id: string;
  primary: string;
  secondary?: string;
  isCurrent?: boolean;
};

type Props = {
  label: string;
  options: SelectorOption[];
  onSelect: (id: string) => void;
  disabled?: boolean;
};

const SELECTOR_BLUE = "rgba(142, 200, 255, 0.72)";

/** Bordered selector panel — opens modal list; no dropdown arrow affordance (UI-FIX-1). */
export function CalendarSelectorBox({ label, options, onSelect, disabled }: Props) {
  const [open, setOpen] = useState(false);

  return (
    <>
      <Pressable
        style={({ pressed, hovered }) => [
          styles.box,
          staticPanelBoxStyle({ pressed, hovered: Boolean(hovered) }),
          disabled && styles.boxDisabled,
          pressed && styles.boxPressed,
        ]}
        onPress={() => setOpen(true)}
        disabled={disabled}
        accessibilityRole="button"
      >
        <Text style={styles.boxText}>{label}</Text>
      </Pressable>

      <Modal visible={open} transparent animationType="fade" onRequestClose={() => setOpen(false)}>
        <Pressable style={styles.backdrop} onPress={() => setOpen(false)}>
          <View style={styles.menu} onStartShouldSetResponder={() => true}>
            <ScrollView style={styles.menuScroll} keyboardShouldPersistTaps="handled">
              {options.map((opt) => (
                <Pressable
                  key={opt.id}
                  style={({ pressed, hovered }) => [
                    styles.menuItem,
                    (pressed || hovered) && styles.menuItemActive,
                  ]}
                  onPress={() => {
                    setOpen(false);
                    onSelect(opt.id);
                  }}
                >
                  <View style={styles.menuRow}>
                    <Text style={styles.menuPrimary}>{opt.primary}</Text>
                    {opt.isCurrent ? <Text style={styles.currentTag}>CURRENT</Text> : null}
                  </View>
                  {opt.secondary ? (
                    <Text style={styles.menuSecondary}>{opt.secondary}</Text>
                  ) : null}
                </Pressable>
              ))}
            </ScrollView>
          </View>
        </Pressable>
      </Modal>
    </>
  );
}

const styles = StyleSheet.create({
  box: {
    paddingHorizontal: 14,
    paddingVertical: 8,
    alignSelf: "center",
  },
  boxDisabled: {
    opacity: 0.5,
  },
  boxPressed: {
    opacity: 0.92,
  },
  boxText: {
    color: SELECTOR_BLUE,
    fontSize: 13,
    fontWeight: "600",
    letterSpacing: 0.5,
    textAlign: "center",
  },
  backdrop: {
    flex: 1,
    backgroundColor: "rgba(0,0,0,0.65)",
    justifyContent: "center",
    paddingHorizontal: 24,
  },
  menu: {
    backgroundColor: "#0a0a0a",
    borderRadius: 12,
    borderWidth: 1,
    borderColor: "rgba(142, 200, 255, 0.28)",
    maxHeight: 360,
    overflow: "hidden",
  },
  menuScroll: {
    maxHeight: 360,
  },
  menuItem: {
    paddingHorizontal: 16,
    paddingVertical: 12,
    borderBottomWidth: StyleSheet.hairlineWidth,
    borderBottomColor: "#1a1a1a",
  },
  menuItemActive: {
    backgroundColor: "rgba(142, 200, 255, 0.06)",
  },
  menuRow: {
    flexDirection: "row",
    alignItems: "center",
    justifyContent: "space-between",
    gap: 12,
  },
  menuPrimary: {
    color: SELECTOR_BLUE,
    fontSize: 14,
    fontWeight: "600",
    flex: 1,
  },
  menuSecondary: {
    color: "#666",
    fontSize: 12,
    marginTop: 2,
  },
  currentTag: {
    color: "rgba(94, 184, 255, 0.85)",
    fontSize: 10,
    fontWeight: "700",
    letterSpacing: 0.8,
  },
});
