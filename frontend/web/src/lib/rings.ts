// Rings, streaks and the recap (Phase 23): the API and types. The server works every ring out from what the person already
// logs (backend/services/rings.py); this file only fetches, names and colours them.
import { msg } from "./i18n";

export type RingId = "eat" | "move" | "mind";
export type Ring = { value: number; goal: number; pct: number; closed: boolean };
export type DayRings = Record<RingId, Ring> & { closed: number };
export type StreakDay = { day: string; status: "counted" | "earned" | "rest" | "frozen" | "missed" | "none" | "today"; closed: number };
export type Streak = { current: number; best: number; freezes: number; next_freeze_in: number | null; history: StreakDay[]; today_counts: boolean };
export type Overview = {
  today: string; rings: DayRings; goals: Record<RingId, number>; limits: Record<RingId, [number, number]>; week: (DayRings & { day: string })[];
  kcal_today: number; streak: Streak; rule: string;
  rest: { today: boolean; planned_weekday: boolean; weekdays: number[]; left: number }; leagues: { slug: string; name: string }[];
};
export type Recap = {
  period: "month" | "year"; start: string; end: string; today: string; first_year: number; days_logged: number; days_in_period: number;
  closed: Record<RingId, number>; perfect_days: number; counted_days: number; longest_streak: number; meals: number; kcal: number;
  workouts: number; move_minutes: number; km: number; sports: Record<string, number>; mind_minutes: number; checkins: number;
  mood_average: number | null; top_foods: { name: string; times: number }[]; best_weekday: number | null; best_month: string | null;
  series: { label: string; closed: number; perfect?: number; move?: number; rings?: Record<RingId, boolean> }[]; goals: Record<RingId, number>;
};
export type LeagueRow = { handle: string; display_name: string; character_id: string | null; me: boolean; points: number; closed: number; perfect: number; rank: number };
export type League = { club: { slug: string; name: string }; joined: boolean; can_join: boolean; week: { start: string; end: string; days_left: number };
  table: LeagueRow[]; last_week: LeagueRow[]; rule: string };

export class RingsError extends Error { constructor(message: string, readonly status: number) { super(message); } }

async function call<T>(url: string, method: string, body: unknown, fallback: string): Promise<T> {
  const response = await fetch(url, { method, cache: "no-store", credentials: "same-origin",
    headers: body === undefined ? {} : { "Content-Type": "application/json" }, ...(body === undefined ? {} : { body: JSON.stringify(body) }), signal: AbortSignal.timeout(30000) });
  const data = await response.json().catch(() => ({}));
  if (!response.ok) throw new RingsError(data.error || data.detail || fallback, response.status);
  return data as T;
}

export const ringsApi = <T>(path = "", method = "GET", body?: unknown) =>
  call<T>("/api/rings" + (path ? "/" + path : ""), method, body, msg("Rings are unavailable right now. Nothing was changed; retry in a moment."));
export const leagueApi = (slug: string, join?: boolean) =>
  call<League>(`/api/communities/${encodeURIComponent(slug)}/league`, join === undefined ? "GET" : "POST", join === undefined ? undefined : { join }, msg("The league is unavailable right now."));

/** Ring order, from the outside in (like the drawing), with their names, what they measure and their colours. */
export const RINGS: { id: RingId; name: string; unit: string; what: string; colour: string; end: string }[] = [
  { id: "eat", name: msg("Eat"), unit: msg("meals"), what: msg("Meals logged. Breakfast, lunch and dinner count once each; a snack counts when it's an hour or more after the last thing you logged."), colour: "#f97316", end: "#facc15" },
  { id: "move", name: msg("Move"), unit: msg("min"), what: msg("Active minutes: the phone's count or your workouts and GPS activities, whichever is larger, so a walk is never counted twice."), colour: "#16a34a", end: "#2dd4bf" },
  { id: "mind", name: msg("Mind"), unit: msg("min"), what: msg("Mindful minutes: courses, breathing and stories in full; sleep sounds and focus up to 10 minutes a day; 1 minute for your mood check-in."), colour: "#7c3aed", end: "#ec4899" },
];
export const ringOf = (id: RingId) => RINGS.find(r => r.id === id)!;

export const STATUS_TEXT: Record<StreakDay["status"], string> = {
  counted: msg("Counted"), earned: msg("Counted, and a freeze earned"), rest: msg("Rest day"), frozen: msg("Covered by a freeze"),
  missed: msg("Missed"), none: msg("Before your streak"), today: msg("Today, still going"),
};

/** Monday-first weekday name from the server's 0 (Monday) to 6 (Sunday). */
export const weekdayDate = (wd: number) => new Date(Date.UTC(2026, 10, 30 + wd, 12));   // 30 Nov 2026 is a Monday
