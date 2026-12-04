import { locale, msg, t } from "@/lib/i18n";
import { openCheckout, type Checkout } from "@/lib/billing";
// Human coaches, dietitians and yoga teachers (Phase 16). The server decides who is checked, what is paid and refunded;
// this only shows it and runs Razorpay Checkout for a session.

export type Kind = "coach" | "dietitian" | "yoga";
export type Share = { diary: boolean; workouts: boolean; weight: boolean };
export type ExpertCard = { id: string; name: string; kind: Kind; headline: string; specialties: string[]; languages: string[]; years: number; price: number;
  currency: string; session_minutes: number; rating: number | null; reviews: number; sessions: number; next_slot: string | null; verified: boolean };
export type Slot = { id: string; starts_at: string; ends_at: string; premium_until?: string | null };
export type Review = { id: string; rating: number; text: string | null; at: string; by: string | null };
export type ExpertPage = { expert: ExpertCard & { bio: string; credentials: string; registration_checked: boolean; since: string | null }; slots: Slot[];
  reviews: Review[]; can_chat: boolean; cancel_hours: number; hold_minutes: number };
export type Booking = { id: string; slot_id: string; starts_at: string; ends_at: string; status: "pending_payment" | "confirmed" | "cancelled" | "cancelled_late" | "expired";
  hosting: boolean; expert: { id: string; name: string; kind: Kind }; member: { id: string; name: string } | null; price: number; currency: string; paid: boolean;
  hold_until: string | null; meeting_link: string | null; share: Partial<Share>; refunded: number; disputed: boolean; dispute_outcome: string | null;
  cancelled_by: string | null; reviewed: boolean; earning?: number; can_cancel: boolean; refund_if_cancelled: boolean; can_move: boolean; can_review: boolean; can_report: boolean };
export type Thread = { coach_id: string; client_id: string; name: string; role: "expert" | "member"; last: { body: string; at: string; mine: boolean } | null; unread: number };
export type Message = { id: string; body: string; at: string; mine: boolean; read: boolean };
export type MyProfile = { name: string; kind: Kind; headline: string; bio: string; specialties: string[]; languages: string[]; years: number; credentials: string;
  registration: string | null; price: number; session_minutes: 30 | 45 | 60; meeting_link: string | null; payout_upi: string | null;
  status: "pending" | "approved" | "rejected" | "paused"; review_note: string | null; applied_at: string };
export type Mine = { profile: MyProfile | null; can_apply: boolean; can_publish: boolean; commission_percent: number };
type BookStart = Partial<Checkout> & { booking: Booking; hold_minutes?: number };

export const KINDS: Kind[] = ["coach", "dietitian", "yoga"];
export const KIND_LABELS: Record<Kind, string> = { coach: msg("Fitness coach"), dietitian: msg("Dietitian"), yoga: msg("Yoga teacher") };
export const KIND_PLURAL: Record<Kind, string> = { coach: msg("Coaches"), dietitian: msg("Dietitians"), yoga: msg("Yoga teachers") };
export const SPECIALTIES: Record<string, string> = {
  weight_loss: msg("Weight loss"), muscle: msg("Strength and muscle"), diabetes: msg("Diabetes"), pcos: msg("PCOS"), heart: msg("Heart health"),
  pregnancy: msg("Pregnancy and after"), seniors: msg("Older adults"), sports: msg("Sports"), running: msg("Running"), vegetarian: msg("Vegetarian and vegan"),
  gut: msg("Gut health"), stress: msg("Stress and sleep") };
// Each language in its own name, as people look for it.
export const LANGUAGE_NAMES: Record<string, string> = { en: "English", hi: "हिन्दी", bn: "বাংলা", mr: "मराठी", te: "తెలుగు", ta: "தமிழ்", kn: "ಕನ್ನಡ", ml: "മലയാളം",
  gu: "ગુજરાતી", pa: "ਪੰਜਾਬੀ", ur: "اردو", es: "Español", pt: "Português", id: "Bahasa Indonesia", ar: "العربية", fr: "Français", de: "Deutsch" };

export async function expertsRequest<T>(path: string, body?: unknown, method?: "POST" | "PUT"): Promise<T> {
  const send = body !== undefined;
  const response = await fetch("/api/experts" + (path && !path.startsWith("?") ? "/" + path : path), { method: send ? method ?? "POST" : "GET", headers: send ? { "Content-Type": "application/json" } : {},
    ...(send ? { body: JSON.stringify(body) } : {}), signal: AbortSignal.timeout(20000) });
  const data = await response.json().catch(() => ({}));
  if (!response.ok) throw new Error(data.error || data.detail || t("Experts are unavailable right now. Please try again."));
  return data as T;
}

/** Book a time. Free sessions are confirmed at once; paid ones open Razorpay Checkout and are confirmed when the server
 *  has checked the payment's signature. Resolves with the booking, or null if the person closed the payment window. */
export async function bookSession(slotId: string, share: Share): Promise<Booking | null> {
  const started = await expertsRequest<BookStart>("bookings", { slot_id: slotId, share });
  if (!started.order_id) return started.booking;
  const paid = await openCheckout(started as Checkout, response => expertsRequest<{ booking: Booking }>("bookings/verify", response));
  if (paid) return paid.booking;
  await expertsRequest("bookings/" + started.booking.id + "/cancel", {}).catch(() => {});   // closed without paying: give the time back now
  return null;
}

export const initials = (name: string) => name.split(/\s+/).filter(Boolean).slice(0, 2).map(part => [...part][0]).join("").toUpperCase() || "?";
export const dayKey = (iso: string) => new Date(iso).toLocaleDateString("en-CA");
export const dayText = (iso: string) => new Date(iso).toLocaleDateString(locale(), { weekday: "short", day: "numeric", month: "short" });
export const timeText = (iso: string) => new Date(iso).toLocaleTimeString(locale(), { hour: "numeric", minute: "2-digit" });
export const whenText = (iso: string) => `${dayText(iso)}, ${timeText(iso)}`;
export const chatHref = (coachId: string, clientId: string) => `/experts/chat?coach=${encodeURIComponent(coachId)}&client=${encodeURIComponent(clientId)}`;
