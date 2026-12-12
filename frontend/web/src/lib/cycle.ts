// Cycle tracking (Phase 21): the API (backend routers/cycle.py), the words for each choice, and the calendar.
// The PIN's 15-minute unlock token lives in this tab's sessionStorage only and travels in the X-Cycle-Unlock header.
import { msg } from "./i18n";

export type Flow = "none" | "spotting" | "light" | "medium" | "heavy";
export type Mode = "cycle" | "pregnancy" | "postpartum" | "perimenopause";
export type Phase = "menstrual" | "follicular" | "fertile" | "luteal";
export type Entry = { flow: Flow; symptoms: string[]; moods: string[]; lh: "positive" | "negative" | null; pregnancy_test: "positive" | "negative" | null; temperature: number | null; note: string | null };
export type Settings = { mode: Mode; cycle_length: number; period_length: number; contraception: string; due_date: string | null; birth_date: string | null; breastfeeding: boolean; goal: "track" | "conceive" | "avoid" };
export type Forecast = { next_start: string | null; spread: number; length: number; regular: boolean | null; variation: number | null; cycles: number; luteal: number; luteal_learned: boolean;
  ovulation: string | null; fertile: [string, string] | null; late_by: number };
export type Flags = { locked: boolean; pin_set: boolean; hidden: boolean; pin_locked: boolean; has_password: boolean };
export type Overview = Flags & ({ set_up: false; adult: boolean } | {
  set_up: true; adult: boolean; settings: Settings; today: string; phase: Phase | null; cycle_day: number | null; forecast: Forecast;
  upcoming: { start: string; ovulation: string | null; fertile: [string, string] | null }[]; history: { start: string; length: number | null; period: number }[];
  averages: { cycle: number | null; period: number | null }; days: Record<string, Entry>; top_symptoms: string[]; notices: string[];
  pregnancy: { due_date: string; week: number; day: number; trimester: number; days_left: number } | null;
  postpartum: { weeks: number; stage: string } | null;
  perimenopause: { days_since_period: number | null; big_changes: number; hot_flushes_30d: number; night_sweats_30d: number; poor_sleep_30d: number; stage: string } | null });
export type Ready = Extract<Overview, { set_up: true }>;
export type Share = { id: string; shows: string[]; accepted: boolean; code_expires: string | null; name: string | null };
export type PartnerView = { name: string; shows: string[]; paused: boolean; today?: string; next_start?: string | null; spread?: number; fertile?: [string, string] | null; phase?: Phase | null; cycle_day?: number | null; moods?: string[] };

const TOKEN = "trackcal:cycle:unlock";
export const HIDDEN = "trackcal:cycle:hidden";   // "1" hides cycle tracking from Today, search and the Me page on this device
export const ON = "trackcal:cycle:on";           // "1" once set up here: Today shows its card without asking every visitor's server

export function unlockToken(): string | null {
  try { const raw = JSON.parse(sessionStorage.getItem(TOKEN) || "null") as { token: string; until: number } | null; return raw && raw.until > Date.now() ? raw.token : null; } catch { return null; }
}
export function keepToken(token: string | null) {
  try { if (token) sessionStorage.setItem(TOKEN, JSON.stringify({ token, until: Date.now() + 14 * 60_000 })); else sessionStorage.removeItem(TOKEN); } catch { /* storage off */ }
}
export function remember(o: Overview) {
  try {
    if (o.hidden) localStorage.setItem(HIDDEN, "1"); else localStorage.removeItem(HIDDEN);
    if (o.locked || o.set_up) localStorage.setItem(ON, "1"); else localStorage.removeItem(ON);
  } catch { /* storage off */ }
}
export const hiddenHere = () => { try { return localStorage.getItem(HIDDEN) === "1"; } catch { return false; } };

export class CycleError extends Error { constructor(message: string, readonly status: number) { super(message); } }
export async function cycleApi<T>(path: string, method = "GET", body?: unknown): Promise<T> {
  const token = unlockToken();
  const headers: Record<string, string> = { ...(body === undefined ? {} : { "Content-Type": "application/json" }), ...(token ? { "X-Cycle-Unlock": token } : {}) };
  const response = await fetch("/api/cycle" + (path ? "/" + path : ""), { method, headers, cache: "no-store", ...(body === undefined ? {} : { body: JSON.stringify(body) }), signal: AbortSignal.timeout(30000) });
  const data = await response.json().catch(() => ({}));
  if (!response.ok) throw new CycleError(data.error || data.detail || msg("Cycle tracking is unavailable right now. Nothing was changed; retry in a moment."), response.status);
  return data as T;
}

export const FLOW_TEXT: Record<Flow, string> = { none: msg("No bleeding"), spotting: msg("Spotting"), light: msg("Light"), medium: msg("Medium"), heavy: msg("Heavy") };
export const SYMPTOM_TEXT: Record<string, string> = {
  cramps: msg("Cramps"), headache: msg("Headache"), bloating: msg("Bloating"), tender_breasts: msg("Tender breasts"), acne: msg("Acne"), back_pain: msg("Back pain"),
  tiredness: msg("Tiredness"), cravings: msg("Cravings"), nausea: msg("Nausea"), diarrhoea: msg("Diarrhoea"), constipation: msg("Constipation"), trouble_sleeping: msg("Trouble sleeping"),
  discharge: msg("Discharge"), dizziness: msg("Dizziness"), hot_flush: msg("Hot flushes"), night_sweats: msg("Night sweats"),
};
export const MOOD_TEXT: Record<string, string> = { calm: msg("Calm"), happy: msg("Happy"), energetic: msg("Energetic"), irritable: msg("Irritable"), anxious: msg("Anxious"),
  low: msg("Low"), sensitive: msg("Sensitive"), unfocused: msg("Unfocused") };
export const PHASE_TEXT: Record<Phase, string> = { menstrual: msg("Period"), follicular: msg("Follicular phase"), fertile: msg("Fertile window"), luteal: msg("Luteal phase") };
export const MODE_TEXT: Record<Mode, string> = { cycle: msg("Cycle"), pregnancy: msg("Pregnancy"), postpartum: msg("After birth"), perimenopause: msg("Perimenopause") };
export const CONTRACEPTION_TEXT: Record<string, string> = { none: msg("None"), hormonal: msg("Pill, patch, ring, injection, implant or hormonal IUD"), iud_copper: msg("Copper IUD"),
  barrier: msg("Condoms or another barrier"), other: msg("Something else") };
export const GOAL_TEXT: Record<string, string> = { track: msg("Just track"), conceive: msg("Trying to get pregnant"), avoid: msg("Avoiding pregnancy") };
export const SHOW_TEXT: Record<string, string> = { period: msg("When my next period is due"), fertile: msg("My fertile window"), phase: msg("My cycle phase"), mood: msg("Today's mood") };

export const NOTICE_TEXT: Record<string, string> = {
  short_cycles: msg("Several of your recent cycles were shorter than 21 days. It's worth mentioning to a doctor."),
  long_cycles: msg("Several of your recent cycles were longer than 35 days. Irregular cycles have many causes, such as PCOS or the thyroid; a doctor can check."),
  no_period_90: msg("No period logged for 90 days or more. If you could be pregnant, take a test; otherwise see a doctor."),
  heavy_or_long: msg("Heavy bleeding for several days, or a period of 8 days or more, should be checked by a doctor, especially if you feel tired or dizzy."),
  bleeding_after_menopause: msg("Bleeding after a year without periods needs a doctor's check soon."),
  pregnancy_signs: msg("Call your doctor or hospital straight away for bleeding, severe belly pain, a bad headache with blurred vision, leaking fluid, or if your baby moves less."),
  bleeding_in_pregnancy: msg("You logged bleeding during pregnancy. Please contact your doctor or maternity unit today."),
  postpartum_signs: msg("Get help at once for heavy bleeding (a pad soaked in an hour), fever, chest pain, a painful swollen leg, or a very low mood."),
  positive_test: msg("You logged a positive pregnancy test. You can switch to pregnancy mode in Settings, and a doctor can confirm it."),
};
export const URGENT_NOTICES = new Set(["bleeding_in_pregnancy", "bleeding_after_menopause"]);

/** Ideas for training and food in each phase. The research is mixed and people differ: the page says so. */
export const PHASE_TIPS: Record<Phase, { train: string; eat: string }> = {
  menstrual: { train: msg("Gentle movement such as walking, yoga or easy cycling often eases cramps. Train as hard as feels right: there is no need to stop."),
    eat: msg("Iron-rich foods (dal, leafy greens, eggs, meat or fish) with some vitamin C help replace iron lost in bleeding. Warm drinks and enough water can ease cramps.") },
  follicular: { train: msg("Many people feel more energetic now: a good time for harder sessions or a new personal best, if you feel like it."),
    eat: msg("Plenty of protein and whole grains support harder training and recovery.") },
  fertile: { train: msg("Energy is often high around ovulation. Warm up well before jumping or quick turns."),
    eat: msg("Keep up fibre, fruit, vegetables and water.") },
  luteal: { train: msg("Some people feel heavier or more tired late in the cycle: steady cardio, moderate weights and longer warm-ups may feel better. Go by how you feel."),
    eat: msg("Appetite can rise a little before a period. Protein, whole grains and magnesium-rich foods (nuts, seeds, pulses) may help with cravings; less salt can ease bloating.") },
};
export const MODE_TIPS: Record<Exclude<Mode, "cycle">, string[]> = {
  pregnancy: [msg("Keep moving: about 150 minutes a week of moderate activity suits most pregnancies. Check with your doctor first."),
    msg("After the first trimester, avoid lying flat on your back for long, contact sports, and exercise in strong heat."),
    msg("Take folic acid and iron as your doctor advises. In the second and third trimesters you need only about 300 kcal more a day."),
    msg("Avoid alcohol, raw or undercooked meat, eggs and fish, and unpasteurised milk.")],
  postpartum: [msg("Start with walking and pelvic floor exercises. Wait for your doctor's check, usually around 6 weeks, before harder exercise."),
    msg("Breastfeeding uses about 500 kcal a day: eat to hunger and drink plenty of water."),
    msg("Feeling low for more than two weeks, or any thought of harming yourself or your baby, needs a doctor straight away.")],
  perimenopause: [msg("Strength training two or more days a week protects bone and muscle."),
    msg("Calcium, vitamin D and protein matter more now."),
    msg("Layers, a cool bedroom and less alcohol and caffeine can ease hot flushes and night sweats. A doctor can talk you through treatments.")],
};

const iso = (d: Date) => `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}-${String(d.getDate()).padStart(2, "0")}`;
export const parseDay = (day: string) => new Date(day + "T12:00:00");
export const addDays = (day: string, n: number) => { const d = parseDay(day); d.setDate(d.getDate() + n); return iso(d); };
export const daysBetween = (a: string, b: string) => Math.round((parseDay(b).getTime() - parseDay(a).getTime()) / 86_400_000);

export type Cell = { day: string; inMonth: boolean; flow: Flow | null; logged: boolean; predicted: boolean; fertile: boolean; ovulation: boolean; today: boolean; future: boolean };

/** Six weeks of days around a month (weeks start on Monday), each marked with what was logged and what is expected. */
export function monthCells(month: string, o: Ready): Cell[] {
  const first = parseDay(month + "-01"), offset = (first.getDay() + 6) % 7;
  const start = addDays(month + "-01", -offset);
  const periodDays = Math.max(1, Math.round(o.averages.period ?? o.settings.period_length));
  const predicted = new Set<string>(), fertile = new Set<string>(), ovulation = new Set<string>();
  for (const u of o.upcoming) {
    for (let k = 0; k < periodDays; k++) predicted.add(addDays(u.start, k));
    if (u.fertile) for (let d = u.fertile[0]; d <= u.fertile[1]; d = addDays(d, 1)) fertile.add(d);
    if (u.ovulation) ovulation.add(u.ovulation);
  }
  return Array.from({ length: 42 }, (_, i) => {
    const day = addDays(start, i), entry = o.days[day];
    return { day, inMonth: day.startsWith(month), flow: entry?.flow && entry.flow !== "none" ? entry.flow : null, logged: !!entry,
      predicted: predicted.has(day) && day > o.today, fertile: fertile.has(day), ovulation: ovulation.has(day), today: day === o.today, future: day > o.today };
  });
}

/** Days until the next period, or how late it is. */
export function countdown(o: Ready): { kind: "late" | "due" | "soon" | "none"; days: number } {
  if (o.forecast.late_by > 0) return { kind: "late", days: o.forecast.late_by };
  if (!o.forecast.next_start) return { kind: "none", days: 0 };
  const n = daysBetween(o.today, o.forecast.next_start);
  return n <= 0 ? { kind: "due", days: 0 } : { kind: "soon", days: n };
}

export const EMPTY: Entry = { flow: "none", symptoms: [], moods: [], lh: null, pregnancy_test: null, temperature: null, note: null };
