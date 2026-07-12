import { useCallback, useEffect, useState } from "react";
import {
  ActivityIndicator,
  Pressable,
  ScrollView,
  StyleSheet,
  Text,
  View,
} from "react-native";
import { SafeAreaView } from "react-native-safe-area-context";

import { CalendarAstHeader } from "@/components/CalendarAstHeader";
import { CalendarDayInspector } from "@/components/CalendarDayInspector";
import { CalendarMonthPanelView } from "@/components/CalendarMonthPanel";
import { useAstNow } from "@/context/AstNowProvider";
import {
  fetchCalendarMonth,
  fetchCalendarRegistry,
  navigateCalendarMonth,
} from "@/lib/calendarApi";
import { firstWindowInYear } from "@/lib/calendarPresentation";
import { aevaraFontSize } from "@/lib/presentation/aevaraPresentationContract";
import type { CalendarDayCell, CalendarMonthPanel, CalendarRegistrySummary } from "@/types/calendar";

export default function CalendarScreen() {
  const {
    astNow,
    monthPanel: nowMonthPanel,
    zodiacWindowIndex,
    loading: astLoading,
    error: astError,
    generation,
    refresh: refreshAstNow,
  } = useAstNow();

  const [panel, setPanel] = useState<CalendarMonthPanel | null>(null);
  const [registry, setRegistry] = useState<CalendarRegistrySummary | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [selectedDay, setSelectedDay] = useState<CalendarDayCell | null>(null);

  const applyPanel = useCallback((next: CalendarMonthPanel) => {
    setPanel(next);
  }, []);

  const loadMonth = useCallback(
    async (index: number) => {
      setLoading(true);
      setError(null);
      try {
        const data = await fetchCalendarMonth(index);
        applyPanel(data);
      } catch (e) {
        setError(e instanceof Error ? e.message : String(e));
      } finally {
        setLoading(false);
      }
    },
    [applyPanel],
  );

  /** Manual NOW — shared AST resolve + jump view to the current month. */
  const loadNow = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      await refreshAstNow();
    } catch (e) {
      setError(e instanceof Error ? e.message : String(e));
    } finally {
      setLoading(false);
    }
  }, [refreshAstNow]);

  // Apply authoritative current-month panel whenever shared AST now advances
  // (startup, day rollover, manual NOW, or resume catch-up).
  useEffect(() => {
    if (generation === 0) return;
    if (nowMonthPanel) {
      applyPanel(nowMonthPanel);
      setError(null);
      setLoading(false);
      return;
    }
    if (zodiacWindowIndex != null) {
      void loadMonth(zodiacWindowIndex);
    }
  }, [generation, nowMonthPanel, zodiacWindowIndex, applyPanel, loadMonth]);

  useEffect(() => {
    if (astError) {
      setError(astError);
      setLoading(false);
    }
  }, [astError]);

  useEffect(() => {
    fetchCalendarRegistry()
      .then(setRegistry)
      .catch(() => setRegistry(null));
  }, []);

  const onPrevMonth = useCallback(async () => {
    if (panel == null) return;
    setLoading(true);
    setError(null);
    try {
      const nav = await navigateCalendarMonth(panel.zodiac_window_index, -1);
      applyPanel(nav.month_panel);
    } catch (e) {
      setError(e instanceof Error ? e.message : String(e));
    } finally {
      setLoading(false);
    }
  }, [panel, applyPanel]);

  const onNextMonth = useCallback(async () => {
    if (panel == null) return;
    setLoading(true);
    setError(null);
    try {
      const nav = await navigateCalendarMonth(panel.zodiac_window_index, 1);
      applyPanel(nav.month_panel);
    } catch (e) {
      setError(e instanceof Error ? e.message : String(e));
    } finally {
      setLoading(false);
    }
  }, [panel, applyPanel]);

  const onSelectYear = useCallback(
    async (calendarSolarYearIndex: number) => {
      if (registry == null) return;
      const target = firstWindowInYear(registry, calendarSolarYearIndex);
      if (target == null) return;
      await loadMonth(target);
    },
    [registry, loadMonth],
  );

  const onSelectMonth = useCallback(
    async (zodiacWindowIndex: number) => {
      await loadMonth(zodiacWindowIndex);
    },
    [loadMonth],
  );

  useEffect(() => {
    setSelectedDay(null);
  }, [panel?.zodiac_window_index]);

  const busy = loading || (astLoading && !panel);

  if (!panel && busy) {
    return (
      <SafeAreaView style={styles.safe}>
        <View style={styles.center}>
          <ActivityIndicator color="#6cf" />
          <Text style={styles.loadingText}>Loading graph calendar...</Text>
        </View>
      </SafeAreaView>
    );
  }

  return (
    <SafeAreaView style={styles.safe}>
      <ScrollView
        style={styles.scroll}
        contentContainerStyle={styles.content}
        showsVerticalScrollIndicator={false}
      >
        <View style={styles.titleRow}>
          <Text style={styles.title}>Aevaran Calendar</Text>
          <Text style={styles.subtitle}>Tropical zodiac aligned calendar system</Text>
        </View>

        {error ? (
          <View style={styles.errorBox}>
            <Text style={styles.errorTitle}>Backend not reachable</Text>
            <Text style={styles.errorText}>{error}</Text>
            <Pressable style={styles.button} onPress={loadNow}>
              <Text style={styles.buttonText}>Retry</Text>
            </Pressable>
          </View>
        ) : null}

        {panel ? (
          <>
            <CalendarAstHeader
              onNow={loadNow}
              loading={busy}
              astNow={astNow}
            />

            <CalendarMonthPanelView
              panel={panel}
              registry={registry}
              astNow={astNow}
              loading={busy}
              onDayPress={setSelectedDay}
              onSelectYear={onSelectYear}
              onSelectMonth={onSelectMonth}
              onPrevMonth={onPrevMonth}
              onNextMonth={onNextMonth}
            />

            <CalendarDayInspector day={selectedDay} panel={panel} registry={registry} />
          </>
        ) : null}
      </ScrollView>
    </SafeAreaView>
  );
}

const styles = StyleSheet.create({
  safe: { flex: 1, backgroundColor: "#000" },
  scroll: { flex: 1 },
  content: { paddingHorizontal: 20, paddingBottom: 40 },
  center: { flex: 1, alignItems: "center", justifyContent: "center", gap: 12 },
  loadingText: { color: "#666", fontSize: aevaraFontSize("variable") },
  titleRow: {
    marginTop: 8,
    marginBottom: 4,
  },
  title: {
    color: "#fff",
    fontSize: 22,
    fontWeight: "700",
  },
  subtitle: {
    color: "#666",
    fontSize: aevaraFontSize("variable"),
    marginTop: 4,
    marginBottom: 4,
  },
  errorBox: {
    backgroundColor: "#111",
    borderRadius: 8,
    padding: 16,
    borderWidth: 1,
    borderColor: "#331111",
    marginBottom: 16,
  },
  errorTitle: {
    color: "#f66",
    fontSize: aevaraFontSize("section"),
    fontWeight: "600",
    marginBottom: 8,
  },
  errorText: {
    color: "#aaa",
    fontSize: aevaraFontSize("variable"),
    marginBottom: 12,
    fontFamily: "monospace",
  },
  button: {
    alignSelf: "flex-start",
    backgroundColor: "#1a2a3a",
    paddingHorizontal: 16,
    paddingVertical: 8,
    borderRadius: 6,
  },
  buttonText: { color: "#6cf", fontSize: aevaraFontSize("subsection") },
});
