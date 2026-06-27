import { StyleSheet, Text, View } from "react-native";

import {
  formatAstDate,
  formatLunarPhaseDisplay,
  formatUtcDateOnly,
  formatUtcTimeAstFromMayanAtomic,
} from "@/lib/calendarPresentation";
import type {
  CalendarDayCell,
  CalendarMonthPanel,
  CalendarRegistrySummary,
} from "@/types/calendar";

type Props = {
  day: CalendarDayCell | null;
  panel: CalendarMonthPanel | null;
  registry: CalendarRegistrySummary | null;
};

export function CalendarDayInspector({ day, panel, registry }: Props) {
  if (!day || !panel) {
    return null;
  }

  const phase = formatLunarPhaseDisplay(day.lunar_phase_label);
  const utcDate = formatUtcDateOnly(day.start_mayan_atomic_s);
  const phaseEventTime = formatUtcTimeAstFromMayanAtomic(
    day.lunar_phase_event_mayan_atomic_s,
  );

  return (
    <View style={styles.inspector}>
      <Text style={styles.sectionTitle}>Day inspector</Text>

      <View style={styles.field}>
        <Text style={styles.fieldLabel}>Date (AST)</Text>
        <Text style={styles.fieldValue}>{formatAstDate(day, panel, registry)}</Text>
        {utcDate ? <Text style={styles.fieldSubValue}>{utcDate}</Text> : null}
      </View>

      <View style={styles.field}>
        <Text style={styles.fieldLabel}>Lunar phase</Text>
        <Text style={styles.fieldValue}>{phase ?? "—"}</Text>
        {phaseEventTime ? <Text style={styles.fieldSubValue}>{phaseEventTime}</Text> : null}
      </View>
    </View>
  );
}

const styles = StyleSheet.create({
  inspector: {
    marginTop: 4,
    padding: 14,
    backgroundColor: "#0a0a0a",
    borderRadius: 10,
    borderWidth: 1,
    borderColor: "#1e1e1e",
  },
  sectionTitle: {
    color: "#666",
    fontSize: 11,
    fontWeight: "700",
    letterSpacing: 1,
    textTransform: "uppercase",
    marginBottom: 12,
  },
  field: {
    marginBottom: 12,
  },
  fieldLabel: {
    color: "#555",
    fontSize: 10,
    textTransform: "uppercase",
    letterSpacing: 0.6,
    marginBottom: 4,
  },
  fieldValue: {
    color: "#ddd",
    fontSize: 14,
    lineHeight: 20,
  },
  fieldSubValue: {
    color: "#888",
    fontSize: 12,
    lineHeight: 18,
    marginTop: 4,
    fontVariant: ["tabular-nums"],
  },
});
