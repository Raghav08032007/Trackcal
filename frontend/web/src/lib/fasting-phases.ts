// What the body is roughly doing at each stage of a fast (Phase 7), shown live on the fasting timer. Times are typical
// averages for a healthy adult after an ordinary meal; they shift with the last meal, activity and the person.
import { msg } from "@/lib/i18n";

export type Phase = { from: number; title: string; text: string };

export const PHASES: Phase[] = [
  { from: 0, title: msg("Digesting"), text: msg("Your body is digesting your last meal and using its energy. Blood sugar rises, then settles.") },
  { from: 4, title: msg("Settling"), text: msg("Blood sugar and insulin come down. Your body starts using its stored sugar (glycogen) for energy.") },
  { from: 12, title: msg("Switching to fat"), text: msg("With less stored sugar left, your body burns more fat for fuel.") },
  { from: 16, title: msg("Burning more fat"), text: msg("Fat burning rises further and small amounts of ketones appear. Keep drinking water, and stop if you feel dizzy or unwell.") },
];

export const PHASE_NOTE = msg("Times are rough averages and differ from person to person. Weight loss comes from eating less overall; fasting is one way to do that, not magic.");

/** The phase you're in after this many hours of fasting. */
export function phaseAt(hours: number): Phase {
  return [...PHASES].reverse().find(p => hours >= p.from) ?? PHASES[0];
}

/** When the eating window opens again: the fast's start plus its length, as a local clock time. */
export function eatingFrom(start: number, hours: number): Date {
  return new Date(start + hours * 3600000);
}
