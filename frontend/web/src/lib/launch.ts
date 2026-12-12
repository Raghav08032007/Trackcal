// Launch (Phase 20): the API (backend routers/launch.py), the crash reporter, and the published accuracy record shown on
// /how-accurate. Every number in RECORD comes from a benchmark in docs/ (named in `source`); update both together.
import { msg } from "./i18n";

export async function launch<T>(path: string, method = "GET", body?: unknown): Promise<T> {
  const response = await fetch("/api/launch/" + path, { method, headers: body === undefined ? {} : { "Content-Type": "application/json" },
    ...(body === undefined ? {} : { body: JSON.stringify(body) }), signal: AbortSignal.timeout(30000) });
  const data = await response.json().catch(() => ({}));
  if (!response.ok) throw new Error(data.error || data.detail || msg("This is unavailable right now. Nothing was changed; retry in a moment."));
  return data as T;
}

// ── Crash reporting ────────────────────────────────────────────────────────────────────────────────────────────────

const sent = new Set<string>();
let budget = 10;   // at most 10 reports per page load, each distinct error once

/** Send one error to the team's error list. Only the error's kind, message, the page path (no query) and the top of the
 *  stack go; the server scrubs emails, numbers and tokens again. Never throws. */
export function reportError(error: unknown, where = typeof location !== "undefined" ? location.pathname : "/") {
  try {
    const e = error instanceof Error ? error : new Error(typeof error === "string" ? error : JSON.stringify(error)?.slice(0, 300) ?? "Unknown");
    const key = `${e.name}|${e.message}|${where}`;
    if (sent.has(key) || budget <= 0) return;
    sent.add(key); budget -= 1;
    const body = JSON.stringify({ kind: e.name || "Error", message: (e.message || "").slice(0, 2000), where: where.split("?")[0].slice(0, 500),
      stack: (e.stack || "").split("\n").slice(0, 12).join("\n").slice(0, 8000), release: RELEASE });
    void fetch("/api/launch/errors", { method: "POST", headers: { "Content-Type": "application/json" }, body, keepalive: true }).catch(() => {});
  } catch { /* reporting must never cause another error */ }
}

const RELEASE = typeof document !== "undefined" ? (document.querySelector<HTMLScriptElement>("script[type=module][src]")?.src.match(/index-([\w-]+)\.js/)?.[1] ?? "dev") : "test";
const NOISE = /ResizeObserver loop|Script error\.?$|Load failed|Failed to fetch|NetworkError|AbortError|The user aborted|cancelled/i;

/** Catch errors nothing else caught (production builds only). Browser-extension and network noise is left out. */
export function watchErrors() {
  window.addEventListener("error", event => { if (!NOISE.test(event.message || "")) reportError(event.error ?? event.message); });
  window.addEventListener("unhandledrejection", event => { const r = event.reason; if (!NOISE.test(String(r?.message ?? r))) reportError(r); });
}

// ── Ratings, beta ──────────────────────────────────────────────────────────────────────────────────────────────────

export const PLAY_STORE = "https://play.google.com/store/apps/details?id=app.trackcal";
export type RatingResult = { id: string; stars: number | null; store: boolean };
export const INTERESTS: [string, string][] = [["food", msg("Food photos and search")], ["camera", msg("Camera workouts")], ["workouts", msg("Plans and classes")],
  ["yoga", msg("Yoga and breathing")], ["sleep", msg("Sleep and habits")], ["glucose", msg("Glucose and meals")], ["lab", msg("Blood reports")],
  ["family", msg("Families")], ["coach", msg("Coaches and dietitians")], ["languages", msg("My language")]];

// ── The published accuracy record ──────────────────────────────────────────────────────────────────────────────────

export type Kind = "real" | "sample" | "simulated";
export type Measure = { id: string; area: string; what: string; result: string; target: string; meets: boolean; sample: string; kind: Kind; date: string;
  weak?: string; source: string };

export const KIND_TEXT: Record<Kind, string> = { real: msg("Real photos or questions"), sample: msg("Sample documents we made"), simulated: msg("Simulated data") };

export const RECORD: Measure[] = [
  { id: "search", area: msg("Food search"), what: msg("Typing an everyday food name gives the right food, calories and first portion"), result: "97/100", target: "100/100", meets: false,
    sample: msg("188 everyday Indian foods"), kind: "real", date: "2026-11-29", source: "docs/FOOD_ACCURACY.md" },
  { id: "restaurant", area: msg("Restaurant dishes"), what: msg("Calories within ±20% of the lab value"), result: "92%", target: "90%", meets: true,
    sample: msg("100 dishes typed the way people say them"), kind: "real", date: "2026-11-29", source: "docs/PHASE_PLAN.md (Phase 6)" },
  { id: "photo", area: msg("Food photos"), what: msg("The right dish named first, or among the one-tap choices"), result: "67% · 81%", target: "90%", meets: false,
    sample: msg("36 photos of 16 Indian dishes"), kind: "real", date: "2026-11-27", weak: msg("Mutton or chicken in biryani, plain rotis, butter chicken or paneer. A free AI model reads the photos."),
    source: "docs/FOOD_PHOTO_ACCURACY.md" },
  { id: "reps", area: msg("Camera rep counting"), what: msg("Sets counted within one rep; half reps and standing still never counted"), result: "88%", target: "95%", meets: false,
    sample: msg("Every camera exercise, 12 sets each, from different angles"), kind: "simulated", date: "2026-12-02",
    weak: msg("Superman lifts, side bends, pull-ups and plank shoulder taps."), source: "docs/REP_ACCURACY.md" },
  { id: "yoga", area: msg("Yoga poses"), what: msg("The right pose recognised in each moment of a hold"), result: "97%", target: "90%", meets: true,
    sample: msg("164 videos: 41 poses, two coaches, two camera angles"), kind: "simulated", date: "2026-11-28", source: "docs/PHASE_PLAN.md (Phase 2)" },
  { id: "chat", area: msg("AI nutrition chat"), what: msg("Answers that are helpful and correct; unsafe advice"), result: "95% · 0", target: "90% · 0", meets: true,
    sample: msg("100 real questions"), kind: "real", date: "2026-11-28", source: "docs/phase4-chat-bench.md" },
  { id: "lab", area: msg("Blood reports"), what: msg("Values read correctly from a PDF and from a photo; wrong values"), result: "100% · 99.2% · 0", target: "98% · 0", meets: true,
    sample: msg("20 reports in six layouts, 126 values"), kind: "sample", date: "2026-12-05", source: "docs/LAB-ACCURACY.md" },
  { id: "glucose", area: msg("Glucose after meals"), what: msg("A meal's rise within 15 mg/dL of the true rise"), result: "98–99%", target: "95%", meets: true,
    sample: msg("14 days × 5 people × 2 sensors, 507 meals"), kind: "simulated", date: "2026-12-11", source: "docs/GLUCOSE-ACCURACY.md" },
  { id: "cycle", area: msg("Period predictions"), what: msg("Next period within ±2 days for regular cycles, from 3 months of logs"), result: "75%", target: "85%", meets: false,
    sample: msg("1,000 simulated people, logged the way people really log"), kind: "simulated", date: "2026-12-12", weak: msg("Irregular cycles: 30% within ±2 days."),
    source: "docs/CYCLE-ACCURACY.md" },
  { id: "mood", area: msg("Mood trend"), what: msg("The trend's direction matches the person's own diary, after one week and after two"), result: "62.5% · 70.6%", target: "80%", meets: false,
    sample: msg("1,000 simulated people with a daily diary and check-ins at another time of day"), kind: "simulated", date: "2026-12-12", weak: msg("After one week many people have only 5 or 6 check-ins."),
    source: "docs/MIND-ACCURACY.md" },
  { id: "rings", area: msg("Daily rings"), what: msg("Each ring closes on the days the person's own diary and training log say the goal was met"), result: "98.9%", target: "95%", meets: true,
    sample: msg("30 sample days of meals, workouts, GPS activities and calm minutes, against a hand-kept diary"), kind: "sample", date: "2026-12-12",
    weak: msg("A workout logged by hand on a day the phone counted a different walk: the larger is kept, not both."), source: "docs/RINGS-ACCURACY.md" },
  { id: "workplace", area: msg("Points and company reports"), what: msg("Points follow the published rules from verified movement, and a company sees only groups of 5 or more people"), result: "100%", target: msg("A real pilot"), meets: false,
    sample: msg("A simulated company of 20 staff in 4 teams over 30 days: 600 days of points, 2 team standings and 20 weekly figures, worked out by hand"), kind: "simulated", date: "2026-12-12",
    weak: msg("Simulated only: the month with a real company of 20 people is still to come. A team's weekly average can still move when one person joins or leaves."), source: "docs/WORK-PILOT.md" },
  { id: "gps", area: msg("GPS distance"), what: msg("Distance of a run or walk"), result: "1% · 3.5%", target: "3%", meets: false,
    sample: msg("A steady 5 km and a winding city route, with GPS noise"), kind: "simulated", date: "2026-12-03", weak: msg("Winding city streets with tall buildings."),
    source: "docs/PHASE_PLAN.md (Phase 12)" },
];

/** What has not been measured with real people yet: said plainly on the page. */
export const NOT_YET: string[] = [msg("Rep counting with real people on camera (volunteer recordings)"), msg("200 barcode scans on real phones"),
  msg("Two weeks with a real glucose sensor"), msg("20 real blood reports, names blacked out"), msg("Distance against a reference watch on real runs"),
  msg("Three months of real cycles from volunteers"), msg("A week of real mood diaries from 10 testers")];

export type LiveArea = { area: "food_photo" | "camera_reps" | "barcode_coverage"; enough: boolean; samples: number; kept_unchanged?: number; within_target?: number;
  median_abs_error_pct?: number; within_one_rep?: number; found?: number };
export type Live = { days: number; min_samples: number; areas: LiveArea[] };
