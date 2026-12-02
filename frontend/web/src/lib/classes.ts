// Follow-along classes (Phase 9): curated workouts the 3D coach leads move by move in the camera page, which counts every
// rep, coaches form live and runs the rest between moves. Yoga classes open the Yoga studio, which scores poses instead.
import { msg } from "@/lib/i18n";
import { EXERCISES, type ExerciseKind } from "@/lib/pose/types";
import type { Circuit } from "@/lib/workout-coach";

export type ClassCategory = "strength" | "hiit" | "mobility" | "yoga";
export type ClassLevel = "beginner" | "intermediate" | "advanced";
export type FitnessClass = {
  id: string; name: string; category: ClassCategory; level: ClassLevel; intro: string; gear: "none" | "dumbbells";
  rounds: number; rest: number; steps: [ExerciseKind, number][]; href?: string; minutes?: number;
};

export const CATEGORY: Record<ClassCategory, string> = { strength: msg("Strength"), hiit: msg("HIIT"), mobility: msg("Mobility"), yoga: msg("Yoga") };
export const LEVEL: Record<ClassLevel, string> = { beginner: msg("Beginner"), intermediate: msg("Intermediate"), advanced: msg("Advanced") };

export const CLASSES: FitnessClass[] = [
  { id: "full-body-start", name: msg("Full-body starter"), category: "strength", level: "beginner", gear: "none", rounds: 2, rest: 45,
    intro: msg("Every major muscle, at an easy pace. Slow and controlled beats fast."), steps: [["squat", 12], ["kneepush", 10], ["lunge", 10], ["bridge", 12], ["superman", 10]] },
  { id: "lower-body-burn", name: msg("Lower-body burn"), category: "strength", level: "intermediate", gear: "none", rounds: 2, rest: 40,
    intro: msg("Legs and glutes. Push through your heels and keep your knees in line with your toes."), steps: [["squat", 15], ["revlunge", 12], ["sumo", 15], ["bridge", 15], ["calf", 20]] },
  { id: "dumbbell-upper", name: msg("Upper body with dumbbells"), category: "strength", level: "intermediate", gear: "dumbbells", rounds: 2, rest: 60,
    intro: msg("Chest, back, shoulders and arms. Pick a weight that makes the last two reps hard."), steps: [["press", 10], ["row", 10], ["overhead", 10], ["curl", 12], ["kickback", 12]] },
  { id: "core-10", name: msg("Core in 10"), category: "strength", level: "beginner", gear: "none", rounds: 2, rest: 30,
    intro: msg("A strong middle for a strong back. Keep your lower back pressed down."), steps: [["crunch", 15], ["legraise", 10], ["bicycle", 20], ["flutter", 20], ["birddog", 10]] },
  { id: "hiit-start", name: msg("HIIT starter"), category: "hiit", level: "beginner", gear: "none", rounds: 3, rest: 20,
    intro: msg("Short bursts, short rests. Go at a pace where you could still say a few words."), steps: [["jack", 30], ["highknee", 30], ["squat", 15], ["climber", 20]] },
  { id: "hiit-burner", name: msg("HIIT burner"), category: "hiit", level: "advanced", gear: "none", rounds: 3, rest: 20,
    intro: msg("All out. Land softly on every jump, and slow down if your form slips."), steps: [["burpee", 8], ["squatjump", 12], ["climber", 30], ["jumplunge", 12], ["punch", 40]] },
  { id: "low-impact-cardio", name: msg("Low-impact cardio"), category: "hiit", level: "beginner", gear: "none", rounds: 3, rest: 25,
    intro: msg("Heart rate up, no jumping. Kind to knees and to neighbours downstairs."), steps: [["knee", 20], ["sidelunge", 10], ["wallpush", 12], ["calf", 20], ["sidebend", 16]] },
  { id: "morning-mobility", name: msg("Morning mobility"), category: "mobility", level: "beginner", gear: "none", rounds: 2, rest: 15,
    intro: msg("Wake up the spine and hips. Move slowly and breathe out on each stretch."), steps: [["sidebend", 12], ["toetouch", 10], ["birddog", 10], ["bridge", 10], ["superman", 10]] },
  { id: "desk-break", name: msg("Desk break"), category: "mobility", level: "beginner", gear: "none", rounds: 2, rest: 15,
    intro: msg("Eight minutes away from the screen: open the chest, loosen the back, wake up the legs."), steps: [["wallpush", 10], ["sidebend", 12], ["bwgoodmorning", 10], ["calf", 15]] },
  { id: "posture-back", name: msg("Posture and back"), category: "mobility", level: "intermediate", gear: "none", rounds: 2, rest: 30,
    intro: msg("For long days sitting: strengthen the back of the body and stand taller."), steps: [["superman", 12], ["birddog", 12], ["bridge", 12], ["bwgoodmorning", 12]] },
  { id: "sun-salutation", name: msg("Sun salutation flow"), category: "yoga", level: "beginner", gear: "none", rounds: 1, rest: 0, minutes: 10, href: "/yoga?tab=surya",
    intro: msg("Twelve poses linked with the breath. The Yoga studio scores each pose with your camera."), steps: [] },
  { id: "evening-yoga", name: msg("Evening stretch and breathe"), category: "yoga", level: "beginner", gear: "none", rounds: 1, rest: 0, minutes: 15, href: "/yoga?tab=breathing",
    intro: msg("Gentle holds and slow breathing to wind down before bed."), steps: [] },
];

/** Seconds for one rep: slower for strength, quicker for cardio moves. */
const SECONDS_PER_REP = (kind: ExerciseKind) => ["jack", "highknee", "climber", "punch", "bicycle", "flutter", "calf"].includes(kind) ? 1.2 : 3;
/** About how long a class takes: every rep, plus the rests between moves. */
export function classMinutes(c: FitnessClass) {
  if (c.minutes) return c.minutes;
  const moves = c.steps.length * c.rounds, work = c.rounds * c.steps.reduce((s, [k, n]) => s + n * SECONDS_PER_REP(k), 0);
  return Math.max(5, Math.round((work + c.rest * (moves - 1)) / 60));
}

/** The class as the camera page plays it: every round in order. The id has no colon, so it never counts as a program day. */
export function classCircuit(c: FitnessClass): Circuit {
  const steps = Array.from({ length: c.rounds }, () => c.steps.map(([kind, target]) => ({ kind, target }))).flat();
  return { id: `class-${c.id}`, name: c.name, rest: c.rest, steps };
}
export const classById = (id: string | null) => CLASSES.find(c => c.id === id) ?? null;
export const classIdOf = (circuitId: string | undefined) => circuitId?.startsWith("class-") ? circuitId.slice(6) : null;
export const moveNames = (c: FitnessClass) => c.steps.map(([k]) => EXERCISES[k].title);

export type Board = { class_id: string; people: number; public: boolean; step_avg: number[];
  top: { rank: number; name: string; you: boolean; reps: number; minutes: number }[];
  you: { reps: number; minutes: number; place: number | null; beat_percent: number | null } | null };
async function classRequest<T>(path: string, body?: unknown): Promise<T> {
  const r = await fetch("/api/classes/" + path, { method: body === undefined ? "GET" : "POST", headers: body === undefined ? {} : { "Content-Type": "application/json" },
    ...(body === undefined ? {} : { body: JSON.stringify(body) }), signal: AbortSignal.timeout(15000) });
  const data = await r.json().catch(() => ({})); if (!r.ok) throw new Error(data.error || msg("The class leaderboard is unavailable right now.")); return data as T;
}
export const classBoard = (id: string) => classRequest<Board>(`${id}/board`);
/** A finished class: reps per move (as reviewed) and the time it took. */
export const saveClassResult = (id: string, steps: number[], seconds: number) => classRequest<Board>(`${id}/results`, { reps: steps.reduce((a, b) => a + b, 0), seconds, steps });
