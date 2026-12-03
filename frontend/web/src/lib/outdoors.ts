// GPS outdoors (Phase 12): saved routes, the heatmap, running plans, live location links, and the maths behind the street map and
// the voice-guided run. The server measures and adapts (backend routers/outdoors.py); this file asks it and draws or speaks the answer.
import { msg, t } from "@/lib/i18n";
import type { Sport } from "@/lib/activities";

export type LatLon = [number, number];
export type SavedRoute = { id: string; name: string; sport: Sport; distance_m: number; loop: boolean; created_at: string; points?: LatLon[]; preview?: LatLon[] };
export type Zone = "easy" | "long" | "tempo" | "interval" | "race";
export type Step = { kind: "warmup" | "run" | "recover" | "walk" | "cooldown"; distance_m?: number; duration_s?: number; zone?: Zone; pace_s?: number; band_s?: number };
export type RunType = "easy" | "long" | "tempo" | "intervals" | "runwalk" | "race";
export type PlanRun = { key: string; week: number; day: number; date: string; type: RunType; steps: Step[]; metres: number; seconds: number;
  status: "done" | "missed" | "today" | "planned"; result: { completed: number; pace_ratio: number | null; verdict: "fast" | "on" | "slow" | null; activity_id: string; effort: number | null } | null };
export type PlanChange = { on: string; why: "faster" | "hard" | "missed"; from?: number; to?: number; count?: number };
export type Goal = "5k" | "10k" | "half" | "marathon";
export type Plan = { id: string; goal: Goal; level: "new" | "regular"; days: 3 | 4 | 5; weeks: number; week: number; start_date: string; status: string;
  paces: Record<Zone, number>; predicted_s: number; p5_source: "typed" | "gps" | "default"; runs: PlanRun[]; done: number; total: number; next: PlanRun | null; changes: PlanChange[] };
export type LiveView = { name: string; sport: Sport; started_at: string; status: "waiting" | "live" | "quiet" | "finished"; updated_at: string | null;
  seconds_since_update: number | null; trail: [number, number, number][]; progress: { distance_m: number; elapsed_s: number; accuracy_m: number; paused: boolean } | null; expires_at: string };
export type SummaryNote = { kind: string; [k: string]: string | number | null | undefined };

export class OutdoorsError extends Error { constructor(message: string, readonly status: number) { super(message); } }
export async function outdoors<T>(path: string, method = "GET", body?: unknown): Promise<T> {
  const r = await fetch("/api/outdoors/" + path, { method, headers: body === undefined ? {} : { "Content-Type": "application/json" },
    ...(body === undefined ? {} : { body: JSON.stringify(body) }), signal: AbortSignal.timeout(20000) });
  if (r.status === 204) return undefined as T;
  const data = await r.json().catch(() => ({}));
  if (!r.ok) throw new OutdoorsError(data.error || msg("This is unavailable right now. Nothing was changed; retry in a moment."), r.status);
  return data as T;
}
export async function liveView(token: string): Promise<LiveView> {
  const r = await fetch("/api/live/" + encodeURIComponent(token), { cache: "no-store", signal: AbortSignal.timeout(15000) });
  const data = await r.json().catch(() => ({}));
  if (!r.ok) throw new OutdoorsError(data.error || msg("This live link has ended or does not exist."), r.status);
  return data as LiveView;
}

// ── Distances ────────────────────────────────────────────────────────────────
const R = 6371008.8, rad = (d: number) => d * Math.PI / 180;
export function metres(a: LatLon, b: LatLon) {
  const h = Math.sin(rad(b[0] - a[0]) / 2) ** 2 + Math.cos(rad(a[0])) * Math.cos(rad(b[0])) * Math.sin(rad(b[1] - a[1]) / 2) ** 2;
  return 2 * R * Math.asin(Math.min(1, Math.sqrt(h)));
}
export const pathLength = (points: LatLon[], loop = false) => {
  const pts = loop && points.length > 2 ? [...points, points[0]] : points;
  return pts.slice(1).reduce((s, p, i) => s + metres(pts[i], p), 0);
};
/** How far a position is from a route, and how far along the route its nearest point is (for "off route" and "metres to go"). */
export function nearestOnRoute(points: LatLon[], at: LatLon) {
  let best = { off: Infinity, along: 0 }, along = 0;
  const kx = 111320 * Math.cos(rad(at[0])), ky = 110540;
  for (let i = 1; i < points.length; i++) {
    const a = points[i - 1], b = points[i], seg = metres(a, b);
    const ax = (a[1] - at[1]) * kx, ay = (a[0] - at[0]) * ky, bx = (b[1] - at[1]) * kx, by = (b[0] - at[0]) * ky;
    const dx = bx - ax, dy = by - ay, len2 = dx * dx + dy * dy;
    const u = len2 ? Math.max(0, Math.min(1, -(ax * dx + ay * dy) / len2)) : 0;
    const off = Math.hypot(ax + u * dx, ay + u * dy);
    if (off < best.off) best = { off, along: along + u * seg };
    along += seg;
  }
  return { ...best, total: along };
}

// ── Web Mercator tiles (the street map) ─────────────────────────────────────
export const TILE = 256;
/** OpenStreetMap's own tiles are fine for testing and light use with attribution; set VITE_MAP_TILES to a paid tile host
 *  (MapTiler, Stadia) for production and add its address to img-src in the Caddyfile. Not a secret. */
export const TILE_URL: string = (import.meta.env.VITE_MAP_TILES as string | undefined) || "https://tile.openstreetmap.org/{z}/{x}/{y}.png";
export const TILE_ATTRIBUTION = "© OpenStreetMap contributors";
export const worldX = (lon: number, z: number) => (lon + 180) / 360 * TILE * 2 ** z;
export const worldY = (lat: number, z: number) => { const s = Math.sin(rad(Math.max(-85.05, Math.min(85.05, lat)))); return (0.5 - Math.log((1 + s) / (1 - s)) / (4 * Math.PI)) * TILE * 2 ** z; };
export const lonAt = (x: number, z: number) => x / (TILE * 2 ** z) * 360 - 180;
export const latAt = (y: number, z: number) => { const n = Math.PI - 2 * Math.PI * y / (TILE * 2 ** z); return 180 / Math.PI * Math.atan(Math.sinh(n)); };
export const tileUrl = (z: number, x: number, y: number) => TILE_URL.replace("{z}", String(z)).replace("{x}", String(x)).replace("{y}", String(y));
/** The zoom and centre that fit these points in a width × height box with some padding. */
export function fit(points: LatLon[], width: number, height: number, pad = 28, maxZoom = 17) {
  if (!points.length) return { zoom: 3, lat: 20, lon: 78 };
  const lats = points.map(p => p[0]), lons = points.map(p => p[1]);
  const [s, n, w, e] = [Math.min(...lats), Math.max(...lats), Math.min(...lons), Math.max(...lons)];
  let zoom = maxZoom;
  for (; zoom > 2; zoom--) {
    if (worldX(e, zoom) - worldX(w, zoom) <= width - pad * 2 && worldY(s, zoom) - worldY(n, zoom) <= height - pad * 2) break;
  }
  return { zoom, lat: latAt((worldY(s, zoom) + worldY(n, zoom)) / 2, zoom), lon: (w + e) / 2 };
}

// ── Street map opt-in ───────────────────────────────────────────────────────
const STREETS = "trackcal:map:streets";
/** The street map loads pictures of the area from the tile host, so it is off until the person turns it on (remembered here). */
export function streetsOn() { try { return localStorage.getItem(STREETS) === "on"; } catch { return false; } }
export function setStreets(on: boolean) { try { localStorage.setItem(STREETS, on ? "on" : "off"); } catch { /* remembered for this visit */ } }

// ── Words ───────────────────────────────────────────────────────────────────
export const GOALS: { id: Goal; title: string; weeks: number }[] = [
  { id: "5k", title: msg("5 km"), weeks: 8 }, { id: "10k", title: msg("10 km"), weeks: 10 }, { id: "half", title: msg("Half marathon"), weeks: 12 }, { id: "marathon", title: msg("Marathon"), weeks: 16 },
];
export const RUN_TYPES: Record<RunType, string> = { easy: msg("Easy run"), long: msg("Long run"), tempo: msg("Tempo run"), intervals: msg("Intervals"), runwalk: msg("Run-walk"), race: msg("Race day") };
export const RUN_HINTS: Record<RunType, string> = {
  easy: msg("Relaxed, at a pace you could chat at. Most of your running should feel like this."),
  long: msg("Your longest run of the week, slow and steady. It builds the engine for race day."),
  tempo: msg("Comfortably hard: you could say a few words, not sentences. It teaches you to hold a faster pace."),
  intervals: msg("Fast repeats with easy recoveries between. They make your top speed feel easier."),
  runwalk: msg("Short runs with walks between. Each week the runs grow, until you run the whole time."),
  race: msg("The day you trained for. Start a little slower than goal pace and finish strong."),
};
export const goalTitle = (g: Goal) => t(GOALS.find(x => x.id === g)?.title ?? g);
export function paceText(s: number) { const m = Math.floor(s / 60), r = Math.round(s % 60); return `${m}:${String(r === 60 ? 0 : r).padStart(2, "0")}`; }
export function clock(seconds: number) {
  const s = Math.round(seconds), h = Math.floor(s / 3600), m = Math.floor(s % 3600 / 60);
  return h ? `${h}:${String(m).padStart(2, "0")}:${String(s % 60).padStart(2, "0")}` : `${m}:${String(s % 60).padStart(2, "0")}`;
}
export const distanceText = (m: number) => m >= 1000 ? t("{n} km", { n: +(m / 1000).toFixed(m % 1000 ? 1 : 0) }) : t("{n} m", { n: Math.round(m) });
/** Seconds as words for the voice: "90" → "1 minute 30 seconds". */
export function spokenTime(s: number) {
  const m = Math.floor(s / 60), r = Math.round(s % 60);
  if (!m) return t("{count} seconds", { count: r });
  return r ? t("{minutes} and {seconds}", { minutes: t("{count} minutes", { count: m }), seconds: t("{count} seconds", { count: r }) }) : t("{count} minutes", { count: m });
}
export const spokenPace = (s: number) => { const m = Math.floor(s / 60), sec = Math.round(s % 60); return sec ? t("{m} minutes {sec} per kilometre", { m, sec }) : t("{m} minutes per kilometre", { m }); };
const spokenDistance = (m: number) => m >= 1000 ? t("{count} kilometres", { count: +(m / 1000).toFixed(1) }) : t("{count} metres", { count: Math.round(m) });

/** What the coach says at the start of a step. */
export function stepLine(s: Step) {
  const amount = s.distance_m ? spokenDistance(s.distance_m) : spokenTime(s.duration_s ?? 0);
  switch (s.kind) {
    case "warmup": return t("Warm up: {amount}, easy.", { amount });
    case "cooldown": return t("Cool down: {amount}, easy.", { amount });
    case "recover": return t("Recover: jog or walk gently for {amount}.", { amount });
    case "walk": return t("Walk for {amount}.", { amount });
    default: return s.pace_s ? s.distance_m ? t("Run {amount} at {pace}.", { amount, pace: spokenPace(s.pace_s) }) : t("Run for {amount} at {pace}.", { amount, pace: spokenPace(s.pace_s) }) : t("Run for {amount}.", { amount });
  }
}
export const STEP_TITLES: Record<Step["kind"], string> = { warmup: msg("Warm up"), run: msg("Run"), recover: msg("Recover"), walk: msg("Walk"), cooldown: msg("Cool down") };

// ── The voice-guided run ────────────────────────────────────────────────────
export type GuideEvent = { type: "step"; index: number; line: string } | { type: "pace"; line: string; tone: "faster" | "slower" | "on" }
  | { type: "half"; line: string } | { type: "soon"; line: string } | { type: "done"; line: string };
type Sample = { m: number; s: number };
const PACE_WINDOW_S = 30, CUE_EVERY_S = 45, SETTLE_S = 20;

/** Walks through a planned run's steps from the live distance and moving time. Distance steps end by metres, timed steps by time.
 *  Pace is judged over the last 30 seconds, only on running steps with a target, after 20 seconds to settle, and at most every
 *  45 seconds, so the voice helps rather than nags. Each step's own metres and seconds are kept for grading intervals. */
export class Guide {
  index = 0; private startM = 0; private startS = 0; private samples: Sample[] = []; private lastCue = -Infinity; private half = false; private soon = false; private onSaid = false;
  results: { metres: number; seconds: number }[] = [];
  constructor(readonly steps: Step[]) {}
  get step(): Step | undefined { return this.steps[this.index]; }
  get finished() { return this.index >= this.steps.length; }
  begin(): GuideEvent[] { return this.step ? [{ type: "step", index: 0, line: stepLine(this.step) }] : []; }
  /** Left in this step: metres for a distance step, seconds for a timed one. */
  left(m: number, s: number) {
    const st = this.step; if (!st) return null;
    return st.distance_m ? { metres: Math.max(0, st.distance_m - (m - this.startM)) } : { seconds: Math.max(0, (st.duration_s ?? 0) - (s - this.startS)) };
  }
  /** m: distance so far; s: moving seconds so far (both from the start of the run). */
  update(m: number, s: number): GuideEvent[] {
    const out: GuideEvent[] = [], st = this.step;
    if (!st) return out;
    this.samples.push({ m, s }); this.samples = this.samples.filter(x => s - x.s <= PACE_WINDOW_S + 5);
    const doneM = m - this.startM, doneS = s - this.startS;
    const total = st.distance_m ?? st.duration_s ?? 0, done = st.distance_m ? doneM : doneS;
    if (done >= total) {
      this.results.push({ metres: Math.round(doneM), seconds: Math.round(doneS) });
      this.index++; this.startM = m; this.startS = s; this.half = this.soon = this.onSaid = false; this.lastCue = s;
      const next = this.step;
      out.push(next ? { type: "step", index: this.index, line: stepLine(next) } : { type: "done", line: t("All steps done. Great work. Finish when you're ready.") });
      return out;
    }
    if (!st.distance_m && total - done <= 10 && total >= 60 && !this.soon) { this.soon = true; out.push({ type: "soon", line: t("10 seconds left.") }); }
    if (st.distance_m && total - done <= 100 && total >= 400 && !this.soon) { this.soon = true; out.push({ type: "soon", line: t("100 metres to go.") }); }
    if (st.kind === "run" && total >= (st.distance_m ? 1600 : 240) && done >= total / 2 && !this.half) { this.half = true; out.push({ type: "half", line: t("Halfway.") }); return out; }
    if (st.kind === "run" && st.pace_s && st.band_s && doneS >= SETTLE_S && s - this.lastCue >= CUE_EVERY_S) {
      const first = this.samples.find(x => s - x.s <= PACE_WINDOW_S && x.s >= this.startS);
      if (first && s - first.s >= 15 && m - first.m > 20) {
        const now = (s - first.s) / ((m - first.m) / 1000);
        if (now < st.pace_s - st.band_s) { out.push({ type: "pace", tone: "slower", line: t("A little fast. Ease off to {pace}.", { pace: spokenPace(st.pace_s) }) }); this.lastCue = s; }
        else if (now > st.pace_s + st.band_s) { out.push({ type: "pace", tone: "faster", line: t("A little slow. Pick it up to {pace}.", { pace: spokenPace(st.pace_s) }) }); this.lastCue = s; }
        else if (!this.onSaid) { out.push({ type: "pace", tone: "on", line: t("Right on pace.") }); this.onSaid = true; this.lastCue = s; }
      }
    }
    return out;
  }
  /** Ending early: the current step counts as far as it went. */
  close(m: number, s: number) { if (this.step && (m - this.startM > 0 || s - this.startS > 0)) this.results.push({ metres: Math.round(m - this.startM), seconds: Math.round(s - this.startS) }); }
}

// ── Summary notes in words ──────────────────────────────────────────────────
export function noteText(n: SummaryNote) {
  const sport = String(n.sport ?? "run"), ride = sport === "ride";
  switch (n.kind) {
    case "plan": return n.verdict === "on" ? t("Planned {type} done, right on the target pace.", { type: t(RUN_TYPES[n.type as RunType] ?? "Run").toLowerCase() })
      : n.verdict === "fast" ? t("Planned {type} done, faster than the target. Save the speed for the hard days.", { type: t(RUN_TYPES[n.type as RunType] ?? "Run").toLowerCase() })
      : n.verdict === "slow" ? t("Planned {type} done, slower than the target. That's fine on a tired day.", { type: t(RUN_TYPES[n.type as RunType] ?? "Run").toLowerCase() })
      : t("Planned {type} done.", { type: t(RUN_TYPES[n.type as RunType] ?? "Run").toLowerCase() });
    case "faster_than_usual": return ride ? t("Quicker than your usual ride.") : t("About {n} s per km faster than your usual pace.", { n: n.seconds });
    case "slower_than_usual": return ride ? t("Easier than your usual ride.") : t("About {n} s per km slower than your usual pace: an easy day counts too.", { n: n.seconds });
    case "usual_pace": return t("Right at your usual pace.");
    case "negative_split": return t("You finished stronger: the second half was {n} s per km faster.", { n: n.seconds });
    case "positive_split": return t("You slowed by {n} s per km in the second half. Starting a little easier often helps.", { n: n.seconds });
    case "even_pacing": return t("Very even pacing: your kilometres were within {n} s of each other.", { n: n.seconds });
    case "fastest_km": return ride ? t("Your fastest kilometre was km {km}.", { km: n.km }) : t("Your fastest kilometre was km {km}, at {pace} /km.", { km: n.km, pace: paceText(Number(n.pace_s)) });
    case "climb": return t("You climbed {n} m ({per} m per km), so the effort was harder than the pace shows.", { n: n.metres, per: n.per_km });
    case "longest_this_month": return t("Your longest in the last month: {n} km.", { n: n.km });
    case "record": return t("New personal record: {label}.", { label: String(n.label) });
    case "first": return t("Your first one is in. Next time, this summary compares it with this one.");
    default: return "";
  }
}
