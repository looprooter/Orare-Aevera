/** Graph-driven calendar types — sourced from CalendarQueryAPI only. */

export type AstCalendarDate = {
  day: number;
  month: number;
  year: number;
  ordinal: number;
  panel_index: number | null;
};

export type CalendarDayCell = {
  /** Authoritative day number from ZodiacDayInstance (1..N). */
  day_ordinal: number | null;
  /** Backward-compatible alias for day_ordinal. */
  day_index?: number | null;
  lunar_week_day_index?: number | null;
  lunar_week_index?: number | null;
  start_mayan_atomic_s: number | null;
  end_mayan_atomic_s: number | null;
  /** Indexer-assigned illumination label — shown inside the cell only. */
  lunar_phase_label?: string | null;
  /** Event-graph quarter-phase instant (mayan_atomic_s) — Day Inspector canonical source. */
  lunar_phase_event_mayan_atomic_s?: number | null;
  calendar_solar_year_index: number | null;
  zodiac_sign: string | null;
  zodiac_window_index: number | null;
  in_month: boolean;
  is_overflow: boolean;
  is_overflow_prev?: boolean;
  is_overflow_next?: boolean;
  is_padding?: boolean;
  style?: {
    opacity?: number;
    emphasize_anchor?: boolean;
    is_padding?: boolean;
  };
};

export type LunarWeekRow = {
  week_index: number;
  lunar_week_index?: number;
  week_length: number;
  days: CalendarDayCell[];
};

export type CalendarMonthPanel = {
  zodiac_window_index: number;
  /** Fixed 9-column UI frame (alias of grid_columns). */
  panel_width?: number;
  grid_columns?: number;
  mayan_atomic_s?: number;
  header: {
    calendar_solar_year_index: number | null;
    solar_year_label: string;
    month_number: number;
    month_label: string;
    zodiac_sign: string;
    zodiac_label: string;
  };
  column_labels: string[];
  lunar_weeks: LunarWeekRow[];
  window: {
    cycle_index: number;
    sign: string;
    start_mayan_atomic_s: number;
    end_mayan_atomic_s: number;
    duration_days: number;
  };
};

export type CalendarSnapshot = {
  mayan_atomic_s: number;
  temporal_state: {
    position: {
      mayan_atomic_s: number;
      calendar_model_id: string;
      cosmology_version: string;
      active_solar_sign: string | null;
      active_season: string | null;
      lunar_phase_label: string | null;
      metadata: Record<string, unknown>;
    };
    structure: Record<string, unknown>;
    placeholder: boolean;
  };
  lookup: Record<string, unknown>;
  zodiac_window_index: number | null;
  calendar_solar_year_index: number | null;
};

export type CalendarNowResponse = {
  mayan_atomic_s: number;
  zodiac_window_index: number | null;
  calendar_solar_year_index: number | null;
  snapshot: CalendarSnapshot;
  month_panel: CalendarMonthPanel | null;
};

export type CalendarNavigateResponse = {
  zodiac_window_index: number;
  mayan_atomic_s: number;
  calendar_solar_year_index?: number;
  month_panel: CalendarMonthPanel;
};

export type CalendarUiState = {
  currentTime: number;
  currentMonthIndex: number;
  currentYearIndex: number | null;
  viewMode: "calendar" | "cosmology";
};

export type CalendarRegistryWindow = {
  zodiac_window_index: number;
  cycle_index: number;
  sign: string;
  start_mayan_atomic_s: number;
  end_mayan_atomic_s: number;
  calendar_solar_year_index: number | null;
};

export type CalendarRegistrySummary = {
  mode: string;
  provider: string;
  solar_year_count: number;
  zodiac_window_count: number;
  zodiac_windows: CalendarRegistryWindow[];
};
