import { useEffect, useState } from "react";
import { ActivityIndicator, Pressable, StyleSheet, Text, View } from "react-native";

import { formatAstNowDateTime } from "@/lib/calendarPresentation";
import type { CalendarMonthPanel, CalendarRegistrySummary } from "@/types/calendar";

type Props = {
  onNow: () => void;
  loading?: boolean;
  /** Authoritative now from CalendarQueryAPI — calendar date source. */
  nowMayanAtomicS?: number | null;
  /** Month panel at current zodiac window (from /calendar/now). */
  nowPanel?: CalendarMonthPanel | null;
  registry?: CalendarRegistrySummary | null;
};

/** AST now (day/month/year + time) + NOW — own panel above the calendar month panel. */
export function CalendarAstHeader({
  onNow,
  loading,
  nowMayanAtomicS = null,
  nowPanel = null,
  registry = null,
}: Props) {
  const [utcNow, setUtcNow] = useState(() => new Date());

  useEffect(() => {
    const id = setInterval(() => setUtcNow(new Date()), 1000);
    return () => clearInterval(id);
  }, []);

  const display = formatAstNowDateTime(nowMayanAtomicS, nowPanel, registry, utcNow);
  const astSuffix = " AST";
  const withoutAst = display.endsWith(astSuffix) ? display.slice(0, -astSuffix.length) : display;
  const lastSpace = withoutAst.lastIndexOf(" ");
  const datePart = lastSpace > 0 ? withoutAst.slice(0, lastSpace) : "";
  const timePart = lastSpace > 0 ? withoutAst.slice(lastSpace + 1) : withoutAst;

  return (
    <View style={styles.panel}>
      <View style={styles.row}>
        <View style={styles.clockWrap}>
          {datePart ? <Text style={styles.date}>{datePart} </Text> : null}
          <Text style={styles.time}>{timePart}</Text>
          <Text style={styles.astLabel}> AST</Text>
        </View>
        <Pressable style={styles.nowBtn} onPress={onNow} disabled={loading}>
          {loading ? (
            <ActivityIndicator color="#6cf" size="small" />
          ) : (
            <Text style={styles.nowText}>NOW</Text>
          )}
        </Pressable>
      </View>
    </View>
  );
}

const styles = StyleSheet.create({
  panel: {
    marginBottom: 10,
    padding: 14,
    backgroundColor: "#0a0a0a",
    borderRadius: 10,
    borderWidth: 1,
    borderColor: "#1e1e1e",
  },
  row: {
    flexDirection: "row",
    alignItems: "center",
    justifyContent: "space-between",
  },
  clockWrap: {
    flexDirection: "row",
    alignItems: "baseline",
    flex: 1,
    flexWrap: "wrap",
  },
  date: {
    color: "#aaa",
    fontSize: 15,
    fontWeight: "500",
    fontVariant: ["tabular-nums"],
  },
  time: {
    color: "#ccc",
    fontSize: 16,
    fontWeight: "600",
    fontVariant: ["tabular-nums"],
    letterSpacing: 1,
  },
  astLabel: {
    color: "#888",
    fontSize: 14,
    fontWeight: "600",
    letterSpacing: 0.5,
  },
  nowBtn: {
    minWidth: 64,
    height: 36,
    borderRadius: 8,
    backgroundColor: "#1a2a3a",
    borderWidth: 1,
    borderColor: "#2a4a6a",
    alignItems: "center",
    justifyContent: "center",
    paddingHorizontal: 12,
  },
  nowText: {
    color: "#6cf",
    fontSize: 12,
    fontWeight: "700",
    letterSpacing: 1,
  },
});
