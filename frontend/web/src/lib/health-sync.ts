// Health Connect (Phase 11): linking the TrackCal Android app, which reads steps, sleep, resting heart rate, weight,
// workouts and blood glucose from Health Connect and writes meals and workouts back (backend routers/health_sync.py).
import { msg } from "@/lib/i18n";

export type SyncDevice = { id: string; label: string; linked_at: string; last_sync_at: string | null;
  last_counts: Partial<Record<"days" | "weights" | "workouts" | "glucose", number>> };
export type SyncStatus = { devices: SyncDevice[]; glucose_readings: number };

const FLAG = "trackcal:android-app";
/** Chrome opens the TrackCal Android app's pages with an android-app:// referrer; remembered on this device, because only
 *  the app can open Health Connect. Never sent anywhere. */
export function noteAndroidApp() {
  try { if (document.referrer.startsWith("android-app://app.trackcal") || new URLSearchParams(location.search).get("source") === "android") localStorage.setItem(FLAG, "1"); } catch { /* storage blocked */ }
}
export function inAndroidApp() { try { return localStorage.getItem(FLAG) === "1"; } catch { return false; } }

async function syncRequest<T>(path: string, method = "GET"): Promise<T> {
  const r = await fetch("/api/health-sync/" + path, { method, headers: method === "POST" ? { "Content-Type": "application/json" } : {},
    ...(method === "POST" ? { body: "{}" } : {}), signal: AbortSignal.timeout(15000) });
  const data = await r.json().catch(() => ({})); if (!r.ok) throw new Error(data.error || msg("Health Connect sync is unavailable right now. Nothing was changed; retry in a moment.")); return data as T;
}
export const syncStatus = () => syncRequest<SyncStatus>("status");
export const unlinkDevice = (id: string) => syncRequest<{ unlinked: boolean }>(`devices/${id}`, "DELETE");
/** A one-time code, opened in the Android app's Health Connect screen (an intent: link Chrome hands to the app). */
export async function openPhoneLink() { const r = await syncRequest<{ app_link: string }>("link", "POST"); location.href = r.app_link; }
