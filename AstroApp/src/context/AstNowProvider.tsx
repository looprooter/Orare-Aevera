/**
 * Shared AST "now" lifecycle — event-driven day rollover only.
 *
 * Startup → resolve calendar.now + calendar.ast once.
 * Sleep until today's end_mayan_atomic_s.
 * Recompute once → schedule the next boundary.
 *
 * No continuous polling. No calendar/COSMOLOGY algorithm changes.
 */

import {
  createContext,
  useCallback,
  useContext,
  useEffect,
  useMemo,
  useRef,
  useState,
  type ReactNode,
} from "react";
import { AppState, type AppStateStatus } from "react-native";

import { fetchAstCalendarAt } from "@/lib/calendarApi";
import {
  findTodayDayEndMayanAtomic,
  msUntilAstDayRollover,
} from "@/lib/astNowBoundary";
import { getCalendar } from "@/engine/facade";
import type { AstCalendarDate, CalendarMonthPanel } from "@/types/calendar";

type RefreshReason = "startup" | "rollover" | "manual" | "resume";

export type AstNowContextValue = {
  astNow: AstCalendarDate | null;
  mayanAtomicS: number | null;
  /** Month panel from the latest calendar.now (current AST day authority). */
  monthPanel: CalendarMonthPanel | null;
  /** Zodiac window for the current AST now (fallback when month_panel is absent). */
  zodiacWindowIndex: number | null;
  /** End of the current AST day (mayan atomic seconds), when known. */
  dayEndMayanAtomicS: number | null;
  loading: boolean;
  error: string | null;
  /** Increments on every successful resolve (startup + rollover + manual). */
  generation: number;
  /** Increments only when a scheduled day-boundary refresh succeeds. */
  dayEpoch: number;
  /** Resolve authoritative AST now and reschedule the next boundary. */
  refresh: () => Promise<void>;
};

const AstNowContext = createContext<AstNowContextValue | null>(null);

export function AstNowProvider({ children }: { children: ReactNode }) {
  const [astNow, setAstNow] = useState<AstCalendarDate | null>(null);
  const [mayanAtomicS, setMayanAtomicS] = useState<number | null>(null);
  const [monthPanel, setMonthPanel] = useState<CalendarMonthPanel | null>(null);
  const [zodiacWindowIndex, setZodiacWindowIndex] = useState<number | null>(null);
  const [dayEndMayanAtomicS, setDayEndMayanAtomicS] = useState<number | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [generation, setGeneration] = useState(0);
  const [dayEpoch, setDayEpoch] = useState(0);

  const timerRef = useRef<ReturnType<typeof setTimeout> | null>(null);
  const dayEndMsRef = useRef<number | null>(null);
  const refreshInFlightRef = useRef<Promise<void> | null>(null);
  const mountedRef = useRef(true);
  const errorRetryUsedRef = useRef(false);
  const refreshRef = useRef<(reason?: RefreshReason) => Promise<void>>(async () => {});

  const clearSchedule = useCallback(() => {
    if (timerRef.current != null) {
      clearTimeout(timerRef.current);
      timerRef.current = null;
    }
  }, []);

  const scheduleAt = useCallback(
    (delayMs: number, reason: RefreshReason) => {
      clearSchedule();
      dayEndMsRef.current = Date.now() + delayMs;
      timerRef.current = setTimeout(() => {
        void refreshRef.current(reason);
      }, delayMs);
    },
    [clearSchedule],
  );

  const refresh = useCallback(
    async (reason: RefreshReason = "manual") => {
      if (refreshInFlightRef.current) {
        return refreshInFlightRef.current;
      }

      const run = (async () => {
        if (reason === "startup" || reason === "manual") {
          setLoading(true);
        }
        setError(null);
        try {
          const data = await getCalendar();
          const ast = await fetchAstCalendarAt(data.mayan_atomic_s);
          if (!mountedRef.current) return;

          const panel = data.month_panel ?? null;
          const dayEnd =
            panel != null ? findTodayDayEndMayanAtomic(panel, ast) : null;

          setAstNow(ast);
          setMayanAtomicS(data.mayan_atomic_s);
          setMonthPanel(panel);
          setZodiacWindowIndex(data.zodiac_window_index ?? null);
          setDayEndMayanAtomicS(dayEnd);
          setGeneration((g) => g + 1);
          if (reason === "rollover") {
            setDayEpoch((e) => e + 1);
          }
          setError(null);
          errorRetryUsedRef.current = false;

          const delay = msUntilAstDayRollover(dayEnd);
          if (delay != null) {
            clearSchedule();
            dayEndMsRef.current = Date.now() + delay;
            timerRef.current = setTimeout(() => {
              void refreshRef.current("rollover");
            }, delay);
          } else {
            // Boundary unknown — do not poll; wait for resume/manual NOW.
            clearSchedule();
            dayEndMsRef.current = null;
          }
        } catch (e) {
          if (!mountedRef.current) return;
          setError(e instanceof Error ? e.message : String(e));
          // Single deferred retry after failure — not a polling loop.
          if (!errorRetryUsedRef.current) {
            errorRetryUsedRef.current = true;
            scheduleAt(60_000, reason === "rollover" ? "rollover" : "manual");
          } else {
            clearSchedule();
            dayEndMsRef.current = null;
          }
        } finally {
          if (mountedRef.current) setLoading(false);
          refreshInFlightRef.current = null;
        }
      })();

      refreshInFlightRef.current = run;
      return run;
    },
    [clearSchedule, scheduleAt],
  );

  refreshRef.current = refresh;

  useEffect(() => {
    mountedRef.current = true;
    void refreshRef.current("startup");
    return () => {
      mountedRef.current = false;
      clearSchedule();
    };
  }, [clearSchedule]);

  useEffect(() => {
    const onAppState = (next: AppStateStatus) => {
      if (next !== "active") return;
      const endMs = dayEndMsRef.current;
      if (endMs == null || Date.now() >= endMs) {
        void refreshRef.current("resume");
      }
    };
    const sub = AppState.addEventListener("change", onAppState);
    return () => sub.remove();
  }, []);

  const value = useMemo<AstNowContextValue>(
    () => ({
      astNow,
      mayanAtomicS,
      monthPanel,
      zodiacWindowIndex,
      dayEndMayanAtomicS,
      loading,
      error,
      generation,
      dayEpoch,
      refresh: () => refresh("manual"),
    }),
    [
      astNow,
      mayanAtomicS,
      monthPanel,
      zodiacWindowIndex,
      dayEndMayanAtomicS,
      loading,
      error,
      generation,
      dayEpoch,
      refresh,
    ],
  );

  return <AstNowContext.Provider value={value}>{children}</AstNowContext.Provider>;
}

export function useAstNow(): AstNowContextValue {
  const ctx = useContext(AstNowContext);
  if (!ctx) {
    throw new Error("useAstNow must be used within AstNowProvider");
  }
  return ctx;
}

export function useAstNowOptional(): AstNowContextValue | null {
  return useContext(AstNowContext);
}
