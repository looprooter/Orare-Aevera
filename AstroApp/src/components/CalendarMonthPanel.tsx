import { ActivityIndicator, Pressable, StyleSheet, Text, View } from "react-native";

import { PanelBox } from "@/components/PanelBox";
import { CalendarCellView } from "@/components/CalendarCellView";
import { CalendarSelectorBox, type SelectorOption } from "@/components/CalendarSelectorBox";
import {
  formatPanelHeader,
  isCurrentDayCell,
  isLunarWeekAnchorPhase,
  uniqueSolarYears,
  windowsInYear,
  zodiacLabelForSign,
} from "@/lib/calendarPresentation";
import type {
  CalendarDayCell,
  CalendarMonthPanel,
  CalendarRegistrySummary,
} from "@/types/calendar";

type Props = {
  panel: CalendarMonthPanel;
  registry: CalendarRegistrySummary | null;
  /** Authoritative "now" from CalendarQueryAPI — highlights today only. */
  highlightMayanAtomicS?: number | null;
  loading?: boolean;
  onDayPress?: (day: CalendarDayCell) => void;
  onSelectYear?: (calendarSolarYearIndex: number) => void;
  onSelectMonth?: (zodiacWindowIndex: number) => void;
  onPrevMonth?: () => void;
  onNextMonth?: () => void;
};

/** Pure month panel — maps API lunar_weeks in order with zero structural computation. */
export function CalendarMonthPanelView({
  panel,
  registry,
  highlightMayanAtomicS = null,
  loading,
  onDayPress,
  onSelectYear,
  onSelectMonth,
  onPrevMonth,
  onNextMonth,
}: Props) {
  const header = formatPanelHeader(panel);

  const yearOptions: SelectorOption[] = registry
    ? uniqueSolarYears(registry).map((yearIndex) => ({
        id: String(yearIndex),
        primary: `Year ${yearIndex}`,
        isCurrent: yearIndex === panel.header.calendar_solar_year_index,
      }))
    : [];

  const yearWindows = registry
    ? windowsInYear(registry, panel.header.calendar_solar_year_index ?? -1)
    : [];

  const monthOptions: SelectorOption[] = yearWindows.map((w, i) => ({
    id: String(w.zodiac_window_index),
    primary: `Month ${i + 1}`,
    secondary: zodiacLabelForSign(w.sign),
    isCurrent: w.zodiac_window_index === panel.zodiac_window_index,
  }));

  const yearBoxLabel =
    panel.header.calendar_solar_year_index != null
      ? `Year ${panel.header.calendar_solar_year_index}`
      : header.solarYearLabel;

  return (
    <View style={styles.outer}>
      <PanelBox style={styles.panel}>
        <View style={styles.yearRow}>
          {registry ? (
            <CalendarSelectorBox
              label={yearBoxLabel}
              options={yearOptions}
              onSelect={(id) => onSelectYear?.(Number(id))}
              disabled={loading}
            />
          ) : (
            <Text style={styles.headerLine}>{header.solarYearLabel}</Text>
          )}
        </View>

        <View style={styles.header}>
          <View style={styles.monthNavRow}>
            <Pressable
              style={[styles.navArrow, loading && styles.navDisabled]}
              onPress={onPrevMonth}
              disabled={loading}
              accessibilityLabel="Previous month"
            >
              <Text style={styles.navArrowText}>←</Text>
            </Pressable>

            {registry ? (
              <CalendarSelectorBox
                label={header.monthLabel}
                options={monthOptions}
                onSelect={(id) => onSelectMonth?.(Number(id))}
                disabled={loading}
              />
            ) : (
              <Text style={styles.headerPrimary}>{header.monthLabel}</Text>
            )}

            <Pressable
              style={[styles.navArrow, loading && styles.navDisabled]}
              onPress={onNextMonth}
              disabled={loading}
              accessibilityLabel="Next month"
            >
              <Text style={styles.navArrowText}>→</Text>
            </Pressable>
          </View>

          <Text style={styles.headerZodiac}>{header.zodiacLabel}</Text>
        </View>

        <View style={styles.columnHeaderRow}>
          {panel.column_labels.map((label) => (
            <Text key={`col-${label}`} style={styles.columnHeader}>
              {label}
            </Text>
          ))}
        </View>

        {panel.lunar_weeks.map((week) => (
          <View key={`lunar-week-${week.week_index}`} style={styles.dayRow}>
            {week.days.map((day) => (
              <CalendarCellView
                key={`cell-${week.week_index}-${day.lunar_week_day_index}`}
                day={day}
                weekIndex={week.week_index}
                isToday={isCurrentDayCell(day, highlightMayanAtomicS)}
                isPhaseAnchor={isLunarWeekAnchorPhase(day.lunar_phase_label)}
                onPress={onDayPress}
              />
            ))}
          </View>
        ))}

        {loading ? (
          <View style={styles.loadingOverlay} pointerEvents="none">
            <ActivityIndicator color="#6cf" size="small" />
          </View>
        ) : null}
      </PanelBox>
    </View>
  );
}

const styles = StyleSheet.create({
  outer: {
    marginBottom: 16,
  },
  panel: {
    paddingHorizontal: 12,
    paddingVertical: 12,
  },
  yearRow: {
    alignItems: "center",
    marginBottom: 12,
    paddingBottom: 10,
    borderBottomWidth: StyleSheet.hairlineWidth,
    borderBottomColor: "#222",
  },
  header: {
    alignItems: "center",
    marginBottom: 14,
    paddingBottom: 10,
    borderBottomWidth: StyleSheet.hairlineWidth,
    borderBottomColor: "#222",
    gap: 8,
  },
  monthNavRow: {
    flexDirection: "row",
    alignItems: "center",
    justifyContent: "center",
    gap: 8,
  },
  navArrow: {
    width: 36,
    height: 36,
    borderRadius: 8,
    backgroundColor: "rgba(142, 200, 255, 0.06)",
    borderWidth: 1,
    borderColor: "rgba(142, 200, 255, 0.28)",
    alignItems: "center",
    justifyContent: "center",
  },
  navDisabled: {
    opacity: 0.45,
  },
  navArrowText: {
    color: "#fff",
    fontSize: 18,
  },
  headerLine: {
    color: "#888",
    fontSize: 12,
    letterSpacing: 0.5,
    textAlign: "center",
  },
  headerPrimary: {
    color: "#fff",
    fontSize: 18,
    fontWeight: "700",
    letterSpacing: 0.5,
  },
  headerZodiac: {
    color: "rgba(142, 200, 255, 0.75)",
    fontSize: 13,
    letterSpacing: 0.5,
  },
  columnHeaderRow: {
    flexDirection: "row",
    marginBottom: 8,
  },
  columnHeader: {
    flex: 1,
    textAlign: "center",
    color: "#555",
    fontSize: 11,
    fontWeight: "600",
  },
  dayRow: {
    flexDirection: "row",
    marginBottom: 8,
  },
  loadingOverlay: {
    position: "absolute",
    right: 8,
    top: 8,
    padding: 8,
  },
});
