import { getEngine } from "@/engine/core";
import type { CalendarNowResponse } from "@/types/calendar";

export async function getCalendar(): Promise<CalendarNowResponse> {
  return getEngine().getCalendar();
}
