// Sleep and readiness (Phase 8): the server's sleep score, morning report and readiness (routers/readiness.py), and the
// smart alarm, which runs in this page. Without a wearable, light sleep is estimated two ways: the end of a 90-minute sleep
// cycle (counted from bedtime plus about 15 minutes to fall asleep), and, if the person allows it, the phone noticing them
// move on the mattress inside the wake-up window. Movement means lighter sleep, so the alarm rings then.
import { msg } from "@/lib/i18n";
import { personalRequest } from "@/lib/personalization";

export type Parts = Record<"duration" | "restfulness" | "consistency", { points: number; max: number; percent: number } | undefined>;
export type SleepScore = { score: number; hours: number; bedtime_shift_min: number | null; target: [number, number]; parts: Parts };
export type Readiness = {
  today: string; sleep: SleepScore | null; load_ratio: number | null; muscles: number | null; notes: string[]; good_night: number;
  report: { score: number; label: string; hours: number; week_avg_hours: number | null; vs_week_min: number | null; tip_key: string; tip: string; short_by_min: number } | null;
  heart: { today: number; normal: number; diff: number; score: number } | null;
  readiness: { score: number; label: string; advice: string; parts: Partial<Record<"sleep" | "heart" | "load" | "body", number>>; missing: string[] } | null;
  night: { bed_time: string | null; wake_time: string | null; awakenings: number | null; sleep_quality: "poor" | "ok" | "good" | null; sleep_hours: number | null; resting_hr: number | null; sore: string | null; energy: string | null };
  nights: { day: string; hours: number; score: number }[];
};
export const readinessData = (muscles: number | null) => personalRequest<Readiness>("readiness" + (muscles === null ? "" : `?muscles=${muscles}`));

export type Night = { bed_time: string; wake_time: string; awakenings: number; sleep_quality: "poor" | "ok" | "good" | null; resting_hr: number | null };
const minutes = (clock: string) => { const [h, m] = clock.split(":").map(Number); return h * 60 + m; };
/** Hours asleep from bed and wake time, across midnight (the server's services/sleep.duration). */
export const hoursBetween = (bed: string, wake: string) => Math.round(((minutes(wake) - minutes(bed) + 1440) % 1440) / 60 * 100) / 100;
/** Last night, saved on today's day; the server scores it and gives 10 XP for a good night. */
export const saveNight = (day: string, night: Night) => personalRequest<{ awarded_xp?: number }>(`days/${day}`, { set: {
  bed_time: night.bed_time, wake_time: night.wake_time, sleep_hours: hoursBetween(night.bed_time, night.wake_time), awakenings: night.awakenings,
  sleep_quality: night.sleep_quality, resting_hr: night.resting_hr } });

export const PART_NAME: Record<string, string> = { duration: msg("Duration"), restfulness: msg("Restfulness"), consistency: msg("Regular bedtime"),
  sleep: msg("Sleep"), heart: msg("Resting heart rate"), load: msg("Training load"), body: msg("Muscles and how you feel") };
export const scoreColour = (score: number) => score >= 80 ? "#0d9488" : score >= 60 ? "#ca8a04" : score >= 40 ? "#ea580c" : "#c2410c";

export const CYCLE_MIN = 90, FALL_ASLEEP_MIN = 15;
/** When the smart alarm aims to ring: the last end of a sleep cycle inside [wake-by minus window, wake-by], else wake-by. */
export function alarmPlan(bedAt: number, wakeBy: number, windowMin: number) {
  const opens = wakeBy - windowMin * 60000, asleep = bedAt + FALL_ASLEEP_MIN * 60000;
  let cycleEnd: number | null = null;
  for (let t = asleep + CYCLE_MIN * 60000; t <= wakeBy; t += CYCLE_MIN * 60000) if (t >= opens) cycleEnd = t;
  return { opens, wakeBy, target: cycleEnd ?? wakeBy, cycleEnd };
}

/** Movement on the mattress: enough phone motion (m/s², gravity removed) in the last minute to count as lighter sleep. */
export function restless(samples: { at: number; strength: number }[], now: number) {
  const recent = samples.filter(s => now - s.at <= 60000 && s.strength >= 0.6);
  return recent.length >= 3;
}

/** Ring now? Inside the window: when the phone notices movement, or at the planned cycle end; never after wake-by. */
export function shouldRing(plan: ReturnType<typeof alarmPlan>, now: number, moving: boolean) {
  if (now >= plan.wakeBy) return true;
  if (now < plan.opens) return false;
  return moving || now >= plan.target;
}

export const ALARM_NOTE = msg("Keep this page open with your phone charging near your pillow. Without a sleep tracker, TrackCal estimates light sleep from 90-minute sleep cycles and, if you allow it, from your movement.");
