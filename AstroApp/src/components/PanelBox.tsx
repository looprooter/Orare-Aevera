import { useState } from "react";
import {
  Pressable,
  StyleSheet,
  Text,
  View,
  type StyleProp,
  type ViewStyle,
} from "react-native";

import { getAevaraSectionLevelStyle } from "@/lib/presentation/aevaraPresentationContract";
import { OBS_ACCENT, panelBoxStyle, staticPanelBoxStyle } from "@/lib/observatoryTheme";

type PanelVariant = "blue-accent";

type PanelBoxProps = {
  children: React.ReactNode;
  style?: StyleProp<ViewStyle>;
  variant?: PanelVariant;
  onPress?: () => void;
};

/** Static bordered container — blue accent panel without expansion. */
export function PanelBox({ children, style, variant = "blue-accent", onPress }: PanelBoxProps) {
  if (onPress) {
    return (
      <Pressable
        style={({ pressed, hovered }) => [
          staticPanelBoxStyle({ pressed, hovered: Boolean(hovered) }),
          style,
        ]}
        onPress={onPress}
        accessibilityRole="button"
      >
        {children}
      </Pressable>
    );
  }

  return <View style={[staticPanelBoxStyle(), style]}>{children}</View>;
}

type ExpandablePanelProps = {
  title: string;
  subtitle?: string;
  expanded?: boolean;
  defaultExpanded?: boolean;
  onToggle?: (next: boolean) => void;
  children?: React.ReactNode;
  variant?: PanelVariant;
  titleAlign?: "center" | "left";
  style?: StyleProp<ViewStyle>;
};

/** Icon-free expandable section — entire header panel toggles open/closed. */
export function ExpandablePanel({
  title,
  subtitle,
  expanded,
  defaultExpanded = false,
  onToggle,
  children,
  variant = "blue-accent",
  titleAlign = "center",
  style,
}: ExpandablePanelProps) {
  const [internalOpen, setInternalOpen] = useState(defaultExpanded);
  const open = expanded ?? internalOpen;

  const toggle = () => {
    const next = !open;
    if (expanded === undefined) {
      setInternalOpen(next);
    }
    onToggle?.(next);
  };

  if (variant !== "blue-accent") {
    return null;
  }

  const panelTypo = getAevaraSectionLevelStyle("panel");

  return (
    <View style={[styles.wrap, style]}>
      <Pressable
        style={({ pressed, hovered }) => [
          styles.header,
          panelBoxStyle(open, { pressed, hovered: Boolean(hovered) }),
          open && styles.headerOpen,
          pressed && styles.headerPressed,
        ]}
        onPress={toggle}
        accessibilityRole="button"
        accessibilityState={{ expanded: open }}
      >
        <View style={[styles.titleRow, titleAlign === "left" && styles.titleRowLeft]}>
          <Text
            style={[
              styles.title,
              panelTypo,
              titleAlign === "center" && styles.titleCenter,
            ]}
          >
            {title}
          </Text>
          {subtitle ? <Text style={styles.subtitle}>{subtitle}</Text> : null}
        </View>
      </Pressable>
      {open && children ? <View style={styles.body}>{children}</View> : null}
    </View>
  );
}

const styles = StyleSheet.create({
  wrap: {
    marginBottom: 12,
  },
  header: {
    paddingHorizontal: 14,
    paddingVertical: 12,
  },
  headerOpen: {
    borderBottomLeftRadius: 0,
    borderBottomRightRadius: 0,
  },
  headerPressed: {
    opacity: 0.92,
  },
  titleRow: {
    alignItems: "center",
    gap: 4,
  },
  titleRowLeft: {
    alignItems: "flex-start",
  },
  title: {
    color: OBS_ACCENT,
  },
  titleCenter: {
    textAlign: "center",
    width: "100%",
  },
  subtitle: {
    color: "#556",
    fontSize: 10,
    fontFamily: "monospace",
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
