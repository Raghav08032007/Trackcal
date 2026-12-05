import { locale, msg, t } from "@/lib/i18n";
// Families (Phase 17): up to five people with a shared shopping list and a week of meals, child profiles made by a
// parent, and what each adult chooses to show the others. The server decides who may do what; this only shows it.

export type Share = { diary: boolean; workouts: boolean; weight: boolean; sleep: boolean };
export type Shared = { share: Share; days: string[]; diary?: { days_logged: number; average_kcal: number | null; target_kcal: number | null };
  workouts?: { count: number; minutes: number }; weight?: { latest_kg?: number | null; change_kg?: number | null } & Record<string, unknown>;
  sleep?: { nights: number; average_hours: number | null } };
export type ChildWeek = { days_with_meals: number; active_minutes: number; water_average_ml: number | null; sleep: { nights: number; average_hours: number | null } };
export type Member = { id: string; name: string; role: "owner" | "adult" | "child"; child: boolean; you: boolean; age: number | null; joined_at: string;
  manage?: boolean; week?: ChildWeek; i_share?: Share; shared?: Shared };
export type Overview = { family: null; me: { id: string; child: boolean }; size: number; can_create: boolean } | {
  family: { id: string; name: string; owner: boolean; size: number; max: number }; me: { id: string; role: Member["role"]; child: boolean };
  members: Member[]; open_invites: number; plan: { covered: boolean; paid_by: string | null; you_pay: boolean }; list_open: number;
  can_invite: boolean; can_add_child: boolean };
export type InFamily = Extract<Overview, { members: Member[] }>;
export type Item = { id: string; name: string; amount: string; checked: boolean; added_by: string | null; checked_by: string | null; at: string };
export type Slot = "breakfast" | "lunch" | "dinner" | "snack";
export type Ingredient = { name: string; amount: string };
export type Meal = { id: string; day: string; slot: Slot; title: string; ingredients: Ingredient[]; cook: { id: string; name: string } | null; added_by: string | null };
export type Week = { start: string; days: string[]; slots: Slot[]; meals: Meal[] };
export type Invite = { code: string; path: string; expires_at: string };
export type Preview = { family: string; from: string; size: number; full: boolean; in_a_family: boolean };

/** An invite link opened before signing in: kept so /family can pick it up afterwards. */
export const PENDING_INVITE = "trackcal:family-invite";
export const SLOT_LABELS: Record<Slot, string> = { breakfast: msg("Breakfast"), lunch: msg("Lunch"), dinner: msg("Dinner"), snack: msg("Snack") };
export const SHARE_LABELS: Record<keyof Share, string> = { diary: msg("Food diary"), workouts: msg("Workouts"), weight: msg("Weight"), sleep: msg("Sleep") };
export const SHARE_KEYS = Object.keys(SHARE_LABELS) as (keyof Share)[];
export const inFamily = (o: Overview | null): o is InFamily => !!o && o.family !== null;

export async function familyRequest<T>(path: string, body?: unknown, method?: "POST" | "PUT" | "DELETE"): Promise<T> {
  const send = body !== undefined || method === "DELETE";
  const response = await fetch("/api/family" + (path ? (path.startsWith("?") ? path : "/" + path) : ""), {
    method: send ? method ?? "POST" : "GET", headers: body !== undefined ? { "Content-Type": "application/json" } : {},
    ...(body !== undefined ? { body: JSON.stringify(body) } : {}), signal: AbortSignal.timeout(20000) });
  const data = await response.json().catch(() => ({}));
  if (!response.ok) throw Object.assign(new Error(data.error || data.detail || t("Family is unavailable right now. Please try again.")), { status: response.status });
  return data as T;
}

/** Does this browser hold a parent's session set aside while a child's profile is open? */
export const parentWaiting = () => familyRequest<{ parent: boolean }>("session").then(r => r.parent).catch(() => false);
/** Go back to the parent's own profile; the page reloads so nothing of the child's stays on screen. */
export async function backToParent() {
  await familyRequest("back", {});
  window.location.assign("/family");
}

export const inviteLink = (path: string) => (typeof window !== "undefined" ? window.location.origin : "") + path;
export const dayName = (day: string, style: "short" | "long" = "short") => new Date(day + "T12:00:00").toLocaleDateString(locale(), { weekday: style, day: "numeric", month: "short" });
export const isoDay = (date: Date) => date.toLocaleDateString("en-CA");
export function shiftWeek(start: string, weeks: number) {
  const d = new Date(start + "T12:00:00"); d.setDate(d.getDate() + weeks * 7); return isoDay(d);
}
/** "Milk 1 L, Rice 2 kg" as lines for WhatsApp or a message. */
export function familyListText(items: Item[], title: string) {
  const open = items.filter(i => !i.checked);
  return [title, ...open.map(i => "• " + i.name + (i.amount ? " — " + i.amount : ""))].join("\n");
}
/** "rice 2 kg, dal 500 g" or one per line → ingredients. A trailing number with a unit becomes the amount. */
export function parseIngredients(text: string): Ingredient[] {
  return text.split(/[\n,]/).map(part => part.trim()).filter(Boolean).slice(0, 25).map(part => {
    const m = part.match(/^(.*?)\s+(\d[\d.,/]*\s*[^\d\s]*)$/u);
    return m && m[1] ? { name: m[1].slice(0, 80), amount: m[2].slice(0, 30) } : { name: part.slice(0, 80), amount: "" };
  });
}
export const ingredientsText = (list: Ingredient[]) => list.map(i => i.name + (i.amount ? " " + i.amount : "")).join(", ");
export const initials = (name: string) => name.split(/\s+/).filter(Boolean).slice(0, 2).map(part => [...part][0]).join("").toUpperCase() || "?";
