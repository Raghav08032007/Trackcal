// Calm mind (Phase 22): the API, the types, the words for moods and feelings, and the helplines. The server seals every
// check-in (services/mind.py); the companion's chat is never stored, only kept on this page while it is open.
import { msg } from "./i18n";

export type Feeling = "calm" | "grateful" | "happy" | "hopeful" | "energetic" | "tired" | "stressed" | "anxious" | "sad" | "angry" | "lonely" | "overwhelmed";
export type Checkin = { mood: number; feelings: Feeling[]; note?: string };
export type Trend = { average_7: number | null; average_prev_7: number | null; count_7: number; direction: "up" | "down" | "steady" | null; best_weekday: number | null;
  by_weekday: Record<string, number>; feelings: Feeling[]; sleep: { rested: number; short: number; difference: number } | null; streak: number; low: boolean };
export type Overview = { today: string; checkin: Checkin | null; minor: boolean; days: { day: string; mood: number; feelings: Feeling[] }[]; trend: Trend;
  courses: Record<string, number[]>; course_today: string[]; minutes_week: Record<string, number>; recent: { kind: string; item: string; minutes: number; day: string }[];
  low_notice: string | null };
export type Turn = { role: "user" | "assistant"; text: string; suggest?: Suggestion };
export type Suggestion = "breathe" | "course" | "sleep" | "focus" | "checkin" | "none";
export type Reply = { reply: string; suggest: Suggestion; safety: "crisis" | "urgent" | "minor" | "fallback" | null; helplines: boolean };

export class MindError extends Error { constructor(message: string, readonly status: number) { super(message); } }

export async function mindApi<T>(path: string, method = "GET", body?: unknown): Promise<T> {
  const response = await fetch("/api/mind" + (path ? "/" + path : ""), { method, cache: "no-store", credentials: "same-origin",
    headers: body === undefined ? {} : { "Content-Type": "application/json" }, ...(body === undefined ? {} : { body: JSON.stringify(body) }), signal: AbortSignal.timeout(40000) });
  const data = await response.json().catch(() => ({}));
  if (!response.ok) throw new MindError(data.error || data.detail || msg("Calm mind is unavailable right now. Nothing was changed; retry in a moment."), response.status);
  return data as T;
}

export const MOODS: { value: number; label: string; colour: string }[] = [
  { value: 1, label: msg("Very low"), colour: "#e11d48" }, { value: 2, label: msg("Low"), colour: "#f97316" }, { value: 3, label: msg("Okay"), colour: "#eab308" },
  { value: 4, label: msg("Good"), colour: "#22c55e" }, { value: 5, label: msg("Great"), colour: "#0d9488" },
];
export const moodLabel = (value: number) => MOODS[Math.min(4, Math.max(0, Math.round(value) - 1))].label;

export const FEELING_TEXT: Record<Feeling, string> = {
  calm: msg("Calm"), grateful: msg("Grateful"), happy: msg("Happy"), hopeful: msg("Hopeful"), energetic: msg("Energetic"), tired: msg("Tired"),
  stressed: msg("Stressed"), anxious: msg("Anxious"), sad: msg("Sad"), angry: msg("Angry"), lonely: msg("Lonely"), overwhelmed: msg("Overwhelmed"),
};
export const FEELINGS = Object.keys(FEELING_TEXT) as Feeling[];

/** Where each companion suggestion leads. */
export const SUGGESTION: Record<Exclude<Suggestion, "none">, { label: string; href: string }> = {
  breathe: { label: msg("Try slow breathing"), href: "/yoga?tab=breathing" }, course: { label: msg("Open a course"), href: "/mind?tab=courses" },
  sleep: { label: msg("Sleep sounds and stories"), href: "/mind?tab=sleep" }, focus: { label: msg("Focus sounds"), href: "/mind?tab=focus" },
  checkin: { label: msg("Check in your mood"), href: "/mind" },
};

/** Free, any time. Check the numbers before each release; findahelpline.com lists the rest of the world. */
export const HELPLINES: { where: string; name: string; number: string; tel: string }[] = [
  { where: msg("India"), name: "Tele-MANAS", number: "14416", tel: "14416" },
  { where: msg("United States and Canada"), name: "988 Suicide & Crisis Lifeline", number: "988", tel: "988" },
  { where: msg("UK and Ireland"), name: "Samaritans", number: "116 123", tel: "116123" },
  { where: msg("Australia"), name: "Lifeline", number: "13 11 14", tel: "131114" },
];
export const FIND_A_HELPLINE = "https://findahelpline.com";

/** Mood bars for the last `n` days, oldest first, with null where there was no check-in. */
export function lastDays(days: Overview["days"], today: string, n = 30): { day: string; mood: number | null }[] {
  const byDay = new Map(days.map(d => [d.day, d.mood])), end = new Date(today + "T12:00:00Z"), out = [];
  for (let i = n - 1; i >= 0; i--) { const d = new Date(end.getTime() - i * 86400000).toISOString().slice(0, 10); out.push({ day: d, mood: byDay.get(d) ?? null }); }
  return out;
}

/** A 7-day average under each day (null until 3 of the 7 days have a check-in), for the line over the bars. */
export function rolling(points: { mood: number | null }[], width = 7): (number | null)[] {
  return points.map((_, i) => { const w = points.slice(Math.max(0, i - width + 1), i + 1).map(p => p.mood).filter((m): m is number => m !== null); return w.length >= 3 ? w.reduce((a, b) => a + b, 0) / w.length : null; });
}
