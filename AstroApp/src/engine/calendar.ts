import { getEngine } from "@/engine/core";
import type { CalendarNowResponse } from "@/types/calendar";

export async function getCalendar(): Promise<CalendarNowResponse> {
  return getEngine().getCalendar();
}

export async function getObservatory(t?: number) {
  return getEngine().getObservatory(t);
}
