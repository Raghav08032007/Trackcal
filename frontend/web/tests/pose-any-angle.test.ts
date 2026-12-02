// Counting from any camera angle (30 Nov 2026): the arm and hinge exercises people reported (bench press, bent-over rows and
// hinges, shoulder press) and their relatives, filmed head-on, at 30, 45 and 60 degrees and side-on, with the pose model's 3D world
// landmarks (as the app now uses them) and without (as before). A set is right when the count is within one rep.
import { describe, expect, it } from "vitest";
import { exerciseSet } from "./sim/move-sim";
import { SessionTracker } from "../src/lib/pose/session-tracker";
import type { ExerciseKind, PoseFrame } from "../src/lib/pose/types";

export const KINDS: ExerciseKind[] = ["bench", "inclinebench", "bbpress", "press", "overhead", "row", "bbrow", "seatrow", "rdl", "deadlift", "goodmorning", "curl", "kickback", "front", "uprow"];
const YAWS = [0, 30, 45, 60, 90];
const SEEDS = Number(process.env.ANGLE_SEEDS || 4);

function count(kind: ExerciseKind, frames: PoseFrame[]) { const t = new SessionTracker(kind); for (const f of frames) t.frame(f); return t.counter.reps; }

export function score(kinds: ExerciseKind[], withWorld: boolean) {
  const byKind: Record<string, [number, number]> = {}, byYaw: Record<number, [number, number]> = {};
  for (const kind of kinds) for (const yaw of YAWS) for (let seed = 1; seed <= SEEDS; seed++) {
    const s = exerciseSet(kind, seed, { yaw, world: withWorld }), got = count(kind, s.frames), ok = Math.abs(got - s.reps) <= 1 ? 1 : 0;
    (byKind[kind] ??= [0, 0])[0] += ok; byKind[kind][1]++; (byYaw[yaw] ??= [0, 0])[0] += ok; byYaw[yaw][1]++;
  }
  const total = Object.values(byKind).reduce((a, [o, n]) => [a[0] + o, a[1] + n], [0, 0]);
  return { byKind, byYaw, share: total[0] / total[1] };
}

describe("counting from any angle", () => {
  it.skipIf(!process.env.ANGLE_REPORT)("report: with and without world landmarks", () => {
    const before = score(KINDS, false), after = score(KINDS, true);
    const pct = (o: number, n: number) => `${Math.round(100 * o / n)}%`;
    console.log("kind            before  after");
    for (const k of KINDS) console.log(`${k.padEnd(15)} ${pct(...before.byKind[k]).padStart(6)} ${pct(...after.byKind[k]).padStart(6)}`);
    console.log("by camera angle:"); for (const y of YAWS) console.log(`  ${String(y).padStart(3)}°  ${pct(...before.byYaw[y]).padStart(6)} ${pct(...after.byYaw[y]).padStart(6)}`);
    console.log(`all: ${Math.round(100 * before.share)}% -> ${Math.round(100 * after.share)}%`);
  }, 900000);
});
