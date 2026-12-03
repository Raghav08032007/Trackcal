// The Wear OS watch (Phase 13): the watch shows a short code (or a QR code that opens /watch?code=…), the person approves it
// here while signed in, and the watch collects its own key. Backend: routers/watch.py.
import { msg } from "@/lib/i18n";

export type WatchKind = "run" | "walk" | "ride" | "strength" | "hiit" | "yoga" | "other";
export type LinkedWatch = { id: string; label: string; linked_at: string; last_seen_at: string | null };
export type WatchWorkout = { id: string; kind: WatchKind; name: string; started_at: string; seconds: number; reps: number;
  avg_hr: number | null; max_hr: number | null; kcal: number; kcal_source: "watch" | "heart_rate" | "estimate"; hr: [number, number][] };
export type WatchStatus = { watches: LinkedWatch[]; workouts: WatchWorkout[] };

/** The letters a watch code can have: no vowels, and none of 0 O 1 I L (backend ALPHABET). */
const LETTERS = /[^BCDFGHJKMNPQRSTVWXZ2-9]/g;
/** Upper-cases, drops anything a code can't contain, and adds the dash: "bcdf ghjk" -> "BCDF-GHJK". */
export function formatCode(typed: string) {
  const clean = typed.toUpperCase().replace(LETTERS, "").slice(0, 8);
  return clean.length > 4 ? `${clean.slice(0, 4)}-${clean.slice(4)}` : clean;
}
export const codeComplete = (code: string) => code.replace("-", "").length === 8;

async function watchRequest<T>(path: string, method = "GET", body?: unknown): Promise<T> {
  const r = await fetch("/api/watch/" + path, { method, headers: body ? { "Content-Type": "application/json" } : {}, ...(body ? { body: JSON.stringify(body) } : {}),
    signal: AbortSignal.timeout(15000) });
  const data = await r.json().catch(() => ({}));
  if (!r.ok) throw new Error(data.error || data.detail || msg("Watch linking is unavailable right now. Nothing was changed; retry in a moment."));
  return data as T;
}
export const watchStatus = () => watchRequest<WatchStatus>("status");
export const approveWatch = (code: string) => watchRequest<{ approved: boolean; label: string }>("approve", "POST", { code });
export const unlinkWatch = (id: string) => watchRequest<{ unlinked: boolean }>(`devices/${id}`, "DELETE");

export const KCAL_SOURCE = { watch: msg("measured by your watch"), heart_rate: msg("from your heart rate"), estimate: msg("estimated from the workout") } as const;
