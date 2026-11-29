// Weight-loss medicine companion (Phase 5), the browser side. The server (backend/routers/medicine.py, services/glp1.py)
// keeps the course, doses and side effects and works out the schedule, the advice and the doctor report; this file holds
// the words for every code it sends, so all of it is translated in one place.
import { msg, t } from "./i18n";

export type Drug = { id: string; name: string; brands: string; every_days: number; injection: boolean; doses: number[] };
export type Course = { id: string; drug: string; dose: number; every_days: number; time: string; start_date: string; ended_on: string | null };
export type Schedule = { due_today: boolean; current_due: string | null; current_done: boolean; overdue_days: number; next_due: string | null; missed: string[]; taken_count: number; adherence: number | null };
export type Dose = { id: string; day: string; dose: number; status: "taken" | "skipped"; site: string | null };
export type Effect = { id: string; day: string; symptom: string; severity: 1 | 2 | 3; note: string };
export type Advice = "urgent" | "doctor" | "watch" | "ok";
export type Guard = { score: number; nudges: string[]; strength_7d: number; protein_avg: number | null };
export type Overview = { today: string; drugs: Drug[]; sites: string[]; symptoms: { common: string[]; urgent: string[]; doctor: string[] };
  course: Course | null; schedule: Schedule | null; next_site: string | null; doses: Dose[]; effects: Effect[];
  targets: { protein_g: number | null; water_ml: number; kidney: boolean }; weights: [string, number][];
  loss: { kg_per_week: number; pct_per_week: number } | null; guard: Guard };
export type ReportWeek = { from: string; to: string; due: number; missed: number; taken: { day: string; dose: number }[]; skipped: number; effects: [string, number][];
  weight_kg: number | null; protein_avg_g: number | null; strength_sessions: number };
export type Report = { drug: string; drug_name: string; brands: string; dose_now: number; every_days: number; from: string; to: string; weeks: ReportWeek[];
  weight_change: { from_kg: number; to_kg: number; kg: number; pct: number } | null; warning_signs: { day: string; symptom: string }[] };

export async function medicine<T>(path = "", body?: unknown, method?: string): Promise<T> {
  const response = await fetch("/api/medicine" + (path ? "/" + path : ""), { method: method || (body === undefined ? "GET" : "POST"),
    headers: body === undefined ? {} : { "Content-Type": "application/json" }, ...(body === undefined ? {} : { body: JSON.stringify(body) }), signal: AbortSignal.timeout(20000) });
  const data = await response.json().catch(() => ({}));
  // 409 on the course: a dose that isn't one of the medicine's usual steps; the page asks the person to confirm it.
  if (!response.ok) throw new Error(response.status === 409 && path === "course" ? "unusual_dose" : data.error || t("Check the values and try again."));
  return data as T;
}

export const SITE: Record<string, string> = { abdomen_left: msg("Belly, left"), abdomen_right: msg("Belly, right"), thigh_left: msg("Thigh, left"),
  thigh_right: msg("Thigh, right"), arm_left: msg("Upper arm, left"), arm_right: msg("Upper arm, right") };

export const SYMPTOM: Record<string, string> = {
  nausea: msg("Feeling sick"), vomiting: msg("Vomiting"), diarrhoea: msg("Diarrhoea"), constipation: msg("Constipation"), heartburn: msg("Heartburn"),
  bloating: msg("Bloating or burping"), tiredness: msg("Tiredness"), dizziness: msg("Dizziness"), headache: msg("Headache"), low_appetite: msg("Very low appetite"),
  injection_site: msg("Redness or itch where I injected"), hair_loss: msg("Hair thinning"),
  allergic: msg("Swelling of the face, lips or throat, or trouble breathing"), severe_belly_pain: msg("Severe stomach pain that won't go away, maybe through to the back"),
  no_fluids: msg("Can't keep any fluids down"), low_sugar: msg("Shaky, sweaty or confused (low blood sugar)"),
  gallbladder: msg("Pain under the right ribs, yellow skin or eyes, or fever"), neck_lump: msg("A lump or swelling in the neck, or trouble swallowing"),
  vision: msg("Sudden changes in eyesight"), mood: msg("Low mood or thoughts of harming yourself") };

/** What to do after logging a side effect, by the server's advice code. */
export const ADVICE: Record<Advice, string> = {
  urgent: msg("This can be serious. Stop taking the medicine and get medical help now: call your doctor or go to an emergency department (112 in India)."),
  doctor: msg("Tell your doctor today. They may want to check you or change your plan; don't change the dose yourself."),
  watch: msg("Common, and often eases after the first weeks or a dose change. Small, slow meals, plenty of water and less fried food help. Tell your doctor if it doesn't settle."),
  ok: msg("Noted. Mild effects like this are common and usually fade."),
};

/** Self-care tips for the common side effects (from the medicines' patient leaflets). */
export const TIP: Record<string, string> = {
  nausea: msg("Eat smaller meals slowly, stop when you feel full, and go easy on fried and very fatty food."),
  vomiting: msg("Sip water or oral rehydration solution often. If you can't keep fluids down, that is a warning sign."),
  diarrhoea: msg("Drink extra water or oral rehydration solution, and choose plain food like rice, curd and banana."),
  constipation: msg("Drink more water, add fibre (fruit, vegetables, dal, whole grains) and walk every day."),
  heartburn: msg("Avoid lying down soon after eating, and eat smaller, less spicy meals."),
  low_appetite: msg("Even with little appetite, eat protein first at each meal so you keep your muscle."),
  injection_site: msg("Use a different site each time; the app suggests the next one."),
};

/** Thoughts of self-harm: the helpline, shown with the "get help now" advice. */
export const MOOD_HELP = msg("If you're thinking about harming yourself, please talk to someone now: Tele-MANAS 14416 in India (free, any time) or your local emergency number.");
/** The medicines' names as the server sends them, for translation. */
export const DRUG_NAMES = [msg("Semaglutide injection"), msg("Tirzepatide injection"), msg("Dulaglutide injection"), msg("Liraglutide injection"),
  msg("Semaglutide tablet"), msg("Other weekly medicine"), msg("Other daily medicine")];

export const NUDGE: Record<string, string> = {
  protein: msg("Protein is below your target. Have protein first at every meal: dal, paneer, curd, eggs, fish, chicken, tofu or soya."),
  strength: msg("Do strength training at least twice a week. It tells your body to keep muscle while you lose weight."),
  fast_loss: msg("You are losing more than 1% of your weight a week. Fast loss takes more muscle with it: keep protein and strength up, and tell your doctor."),
  weigh: msg("Weigh yourself once a week so the app can check your pace."),
  log_food: msg("Log your meals for a few days so the app can check your protein."),
};

export const drugLabel = (d: Pick<Drug, "name" | "brands">) => (d.brands ? `${t(d.name)} (${d.brands})` : t(d.name));
export const doseText = (n: number) => `${Number.isInteger(n) ? n : n.toString()} mg`;
export const scoreWord = (n: number) => (n >= 80 ? msg("Muscle well protected") : n >= 50 ? msg("Room to protect more muscle") : msg("Your muscle needs attention"));
