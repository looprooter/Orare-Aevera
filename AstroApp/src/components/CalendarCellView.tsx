import { Pressable, StyleSheet, Text, View } from "react-native";

import type { CalendarDayCell } from "@/types/calendar";

type Props = {
  day: CalendarDayCell;
  weekIndex: number;
  isToday: boolean;
  /** Lunar phase anchor — indexer quarter label on this cell only. */
  isPhaseAnchor?: boolean;
  onPress?: (day: CalendarDayCell) => void;
};

/**
 * Pure cell renderer — displays canon style + fields only.
 * Opacity comes exclusively from day.style.opacity (zodiac emphasis).
 */
export function CalendarCellView({ day, weekIndex, isToday, isPhaseAnchor = false, onPress }: Props) {
  const opacity = day.style?.opacity ?? 1;
  const isPadding = day.is_padding === true || day.style?.is_padding === true;

  if (isPadding) {
    return (
      <View
        style={[styles.cell, styles.cellPadding, { opacity }]}
        accessibilityLabel={`padding-${weekIndex}-${day.lunar_week_day_index}`}
      />
    );
  }

  const dayLabel = day.day_ordinal != null ? String(day.day_ordinal) : "·";
  const phaseLabel = day.lunar_phase_label ?? null;

  return (
    <Pressable
      style={[
        styles.cell,
        isPhaseAnchor && styles.cellPhaseAnchor,
        isToday && styles.cellToday,
        { opacity },
      ]}
      onPress={() => onPress?.(day)}
      disabled={day.start_mayan_atomic_s == null}
    >
      <Text style={[styles.dayNum, isToday && styles.dayNumToday]}>{dayLabel}</Text>
      {phaseLabel ? (
        <Text style={[styles.phase, isToday && styles.phaseToday]} numberOfLines={1}>
          {phaseLabel}
        </Text>
      ) : null}
    </Pressable>
  );
}

const TODAY_BLUE = "#5eb8ff";

const styles = StyleSheet.create({
  cell: {
    flex: 1,
    minHeight: 52,
    margin: 2,
    borderRadius: 8,
    backgroundColor: "#111",
    borderWidth: 1,
    borderColor: "#1a1a1a",
    paddingVertical: 6,
    paddingHorizontal: 2,
    alignItems: "center",
    justifyContent: "center",
  },
  cellPadding: {
    backgroundColor: "transparent",
    borderStyle: "dashed",
    borderColor: "#1a1a1e",
  },
  cellPhaseAnchor: {
    borderColor: "rgba(142, 200, 255, 0.38)",
    borderWidth: 1.5,
    backgroundColor: "rgba(142, 200, 255, 0.07)",
  },
  cellToday: {
    borderColor: TODAY_BLUE,
    borderWidth: 1.5,
    backgroundColor: "#0d1520",
    shadowColor: TODAY_BLUE,
    shadowOffset: { width: 0, height: 0 },
    shadowOpacity: 0.45,
    shadowRadius: 6,
    elevation: 3,
  },
  dayNum: {
    color: "#e8e8e8",
    fontSize: 15,
    fontWeight: "600",
  },
  dayNumToday: {
    color: TODAY_BLUE,
    fontWeight: "700",
  },
  phase: {
    color: "#555",
    fontSize: 8,
    marginTop: 2,
    textAlign: "center",
  },
  phaseToday: {
    color: TODAY_BLUE,
  },
});
