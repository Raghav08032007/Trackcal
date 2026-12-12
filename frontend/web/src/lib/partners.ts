// Partners and work (Phase 24): the API and types for rewards points, partner offers and TrackCal at work. The server
// counts points from verified movement and keeps every company figure to groups of 5 or more (backend/services/partners.py).
import { msg } from "./i18n";

export type Limits = { step_block: number; steps_max: number; workout: number; workouts_max: number; km_max: number; day_max: number; top_up_days: number };
export type Offer = {
  id: string; partner: string; title: string; body: string; category: "gear" | "food" | "wellness" | "cause"; kind: "reward" | "link";
  cost: number | null; url: string | null; regions: string; sample: boolean; ends_on: string | null; left: number | null; active?: boolean; used?: number;
};
export type PointsLine = { kind: "day" | "challenge" | "redeem" | "refund"; key: string; points: number; detail: Record<string, string | number> | null; at: string };
export type MyCode = { code: string; points: number; at: string; partner: string; title: string; sample: boolean };
export type Rewards = {
  joined: boolean; joined_at: string | null; balance: number; limits: Limits; history: PointsLine[]; rewards: Offer[]; links: Offer[]; codes: MyCode[];
  today: { points: number; parts: { steps: number; workouts: number; km: number }; steps: number; workouts: number; km: number; max: number } | null;
};
export type Sponsor = { name: string; url: string | null; prize: string | null; bonus_points: number; label: string };

export type Figures = { people: number; active_people: number | null; active_minutes: number; workouts: number; steps: number | null; days: number } | null;
export type Standing = { team_id: string; team: string; people: number; average: number; rank: number; mine: boolean };
export type TeamChallenge = {
  id: string; title: string; metric: Metric; starts_on: string; ends_on: string; phase: "upcoming" | "running" | "ended" | "cancelled";
  standings: Standing[]; hidden_teams: number; mine: number | null;
};
export type Metric = "active_minutes" | "steps" | "workouts";
export type Org = { id: string; name: string; plan: "pilot" | "team"; seats: number; used: number; pilot_ends_on: string | null; timezone: string };
export type Team = { id: string; name: string; people: number };
export type Work = {
  min_group: number; pilot: { days: number; seats: number }; org: Org | null; code?: string;
  me?: { role: "admin" | "member"; team_id: string | null; joined_at: string }; teams?: Team[]; challenges?: TeamChallenge[];
};
export type Person = { id: string; name: string; team: string | null; team_id: string | null; role: "admin" | "member"; joined_on: string; me: boolean };
export type WorkAdmin = {
  org: Org; teams: Team[]; people: Person[]; challenges: TeamChallenge[];
  report: { min_group: number; weeks: { start: string; end: string; company: Figures; teams: { team_id: string; team: string; figures: Figures }[] }[] };
};

export class PartnersError extends Error { constructor(message: string, readonly status: number) { super(message); } }

async function call<T>(url: string, method: string, body: unknown, fallback: string): Promise<T> {
  const response = await fetch(url, { method, cache: "no-store", credentials: "same-origin",
    headers: body === undefined ? {} : { "Content-Type": "application/json" }, ...(body === undefined ? {} : { body: JSON.stringify(body) }), signal: AbortSignal.timeout(30000) });
  const data = await response.json().catch(() => ({}));
  if (!response.ok) throw new PartnersError(data.error || data.detail || fallback, response.status);
  return data as T;
}

export const rewardsApi = <T>(path = "", method = "GET", body?: unknown) =>
  call<T>("/api/rewards" + (path ? "/" + path : ""), method, body, msg("Rewards are unavailable right now. Nothing was changed; retry in a moment."));
export const workApi = <T>(path = "", method = "GET", body?: unknown) =>
  call<T>("/api/work" + (path ? "/" + path : ""), method, body, msg("TrackCal at work is unavailable right now. Nothing was changed; retry in a moment."));

export const CATEGORY: Record<Offer["category"], string> = { gear: msg("Gear"), food: msg("Healthy food"), wellness: msg("Wellbeing"), cause: msg("Good cause") };
export const METRIC: Record<Metric, { name: string; unit: string }> = {
  active_minutes: { name: msg("Active minutes"), unit: msg("min") },
  steps: { name: msg("Steps counted by phones"), unit: msg("steps") },
  workouts: { name: msg("Workouts of 10+ minutes"), unit: msg("workouts") },
};

/** What a company can and can't see: shown before anyone joins, on the work page and in the privacy notice. */
export const SEES = [
  msg("Your name, your team and the day you joined, so the company can manage its seats."),
  msg("Team and company averages of active minutes, steps and workouts, only for groups of 5 or more people, rounded."),
  msg("Team standings in challenges, as averages per person."),
];
export const NEVER = [
  msg("Your own numbers, on any day."),
  msg("Your meals, weight, body measurements or photos."),
  msg("Your sleep, mood, cycle, glucose, medicines or lab results."),
  msg("Your messages, posts or anything in your diary."),
];
export const PLANS = [
  { id: "pilot", name: msg("Pilot"), price: msg("Free for 30 days"), text: msg("Up to 60 people, team challenges and the group report.") },
  { id: "team", name: msg("Team"), price: msg("₹99 a person a month (sample price)"), text: msg("Everything in the pilot, for as many people as you need, with an invoice.") },
];
