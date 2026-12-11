// Glucose and meals (Phase 19): the API (backend routers/glucose.py) and small helpers for the page.
import { msg } from "./i18n";

export type Level = "steady" | "moderate" | "spike" | "unknown";
export type MealResponse = {
  meal_id: string; at: string; name: string; foods: string[]; carbs: number | null; baseline: number | null; peak: number | null; rise: number | null;
  peak_minutes: number | null; back_minutes: number | null; level: Level; overlap: boolean; readings: number; curve: [number, number][]; sure: boolean; suggest: string | null;
};
export type FoodRow = { food: string; meals: number; rise: number; without: number | null; sure: boolean };
export type Stats = { readings: number; average?: number; lowest?: number; highest?: number; sensor?: boolean; lows?: number; very_lows?: number; days?: number;
  in_range?: number; below?: number; above?: number; variability?: number | null };
export type Summary = {
  range: { kind: RangeKind; low: number; high: number }; stats: Stats; safety: "ok" | "low" | "urgent" | "high"; meals: MealResponse[];
  foods: { spike: FoodRow[]; steady: FoodRow[] }; unlogged: { at: string; rise: number }[]; days: number; timezone: string;
  readings: [string, number][]; sources: { source: string; readings: number }[]; typed: { id: string; at: string; mg_dl: number; relation: string }[]; total: number;
};
export type RangeKind = "standard" | "diabetes";
export type Unit = "mg/dL" | "mmol/L";
export type ImportResult = { source: string; unit: string; added: number; already: number; skipped: number; from: string; to: string };

export class GlucoseError extends Error { constructor(message: string, readonly status: number) { super(message); } }
export async function glucose<T>(path: string, method = "GET", body?: unknown): Promise<T> {
  const response = await fetch("/api/glucose/" + path, { method, headers: body === undefined ? {} : { "Content-Type": "application/json" },
    ...(body === undefined ? {} : { body: JSON.stringify(body) }), signal: AbortSignal.timeout(60000) });
  const data = await response.json().catch(() => ({}));
  if (!response.ok) throw new GlucoseError(data.error || data.detail || msg("Glucose is unavailable right now. Nothing was changed; retry in a moment."), response.status);
  return data as T;
}

export const MMOL = 18.016;
/** A value in the person's unit: whole mg/dL, or mmol/L to one decimal. */
export const inUnit = (mg: number, unit: Unit) => unit === "mmol/L" ? (mg / MMOL).toFixed(1) : String(Math.round(mg));
/** A rise in the person's unit (a difference, so mmol/L keeps one decimal). */
export const riseIn = (mg: number, unit: Unit) => unit === "mmol/L" ? (mg / MMOL).toFixed(1) : String(Math.round(mg));

/** Where each source's readings came from, in words (the server stores these labels). */
export const SOURCE_KEYS: Record<string, string> = { "Typed in": "manual", "LibreView": "libreview", "Dexcom Clarity": "dexcom", "CSV file": "csv" };
export const SOURCE_NAMES: Record<string, string> = { "Health Connect": msg("Health Connect"), "Typed in": msg("Typed in"), "LibreView": "LibreView",
  "Dexcom Clarity": "Dexcom Clarity", "CSV file": msg("CSV file") };

/** The local days that have readings, newest first. */
export function daysWithReadings(s: Summary): string[] {
  return [...new Set(s.readings.map(r => r[0].slice(0, 10)))].sort().reverse();
}

/** Minutes as "45 min" or "2 h 5 min" parts for t(). */
export function duration(minutes: number) { const h = Math.floor(minutes / 60), m = Math.round(minutes % 60); return { h, m }; }

/** The readings and meals of one local day, with minutes since midnight for the chart. */
export function dayView(s: Summary, day: string) {
  const mins = (at: string) => Number(at.slice(11, 13)) * 60 + Number(at.slice(14, 16));
  return {
    points: s.readings.filter(r => r[0].startsWith(day)).map(([at, v]) => ({ at, minute: mins(at), value: v })),
    meals: s.meals.filter(m => m.at.startsWith(day)).map(m => ({ ...m, minute: mins(m.at) })),
  };
}
