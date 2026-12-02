// Personal records and "repeat my last workout" (Phase 9), worked out from saved sessions: camera sets use the reviewed count
// (the person's correction wins over the camera's estimate), hand-logged sets use reps and weight, with the estimated
// one-rep max from lib/gym-math (Epley, only for 1-12 reps).
import { EXERCISES, type ExerciseKind } from "@/lib/pose/types";
import { oneRepMax } from "@/lib/gym-math";
import type { Session } from "@/lib/wellness";

const KIND_OF = new Map<string, ExerciseKind>((Object.keys(EXERCISES) as ExerciseKind[]).map(k => [EXERCISES[k].template, k]));
export type PersonalRecord = { exercise: string; kind: ExerciseKind | null; bestReps: number; bestLoad: number; best1rm: number | null; sessionReps: number; at: string };

const done = (s: Session) => s.status === "completed" && !!s.completed_at;

/** Each set in a session as (exercise id, reps, load): camera sets from the reviewed tracking, the rest as logged. */
function setsOf(s: Session): { id: string; reps: number; load: number }[] {
  const out: { id: string; reps: number; load: number }[] = [], tracking = s.details?.tracking;
  for (const ex of s.details?.exercises ?? []) {
    const kind = KIND_OF.get(ex.exercise_id);
    if (kind && tracking?.exercise_type === kind && tracking.sets?.length)
      for (const t of tracking.sets) out.push({ id: ex.exercise_id, reps: t.corrected_reps ?? t.estimated_reps, load: 0 });
    else for (const set of ex.sets ?? []) out.push({ id: ex.exercise_id, reps: set.reps || 0, load: set.load || 0 });
  }
  return out.filter(x => x.reps > 0);
}

/** Best set (most reps), heaviest weight, best estimated one-rep max and most reps in one session, per exercise. */
export function personalRecords(sessions: Session[]): PersonalRecord[] {
  const best = new Map<string, PersonalRecord>();
  for (const s of sessions.filter(done)) {
    const perSession = new Map<string, number>();
    for (const set of setsOf(s)) {
      const r: PersonalRecord = best.get(set.id) ?? { exercise: set.id, kind: KIND_OF.get(set.id) ?? null, bestReps: 0, bestLoad: 0, best1rm: null, sessionReps: 0, at: s.completed_at! };
      const orm = oneRepMax(set.load, set.reps);
      if (set.reps > r.bestReps || set.load > r.bestLoad || (orm ?? 0) > (r.best1rm ?? 0)) r.at = s.completed_at!;
      r.bestReps = Math.max(r.bestReps, set.reps); r.bestLoad = Math.max(r.bestLoad, set.load);
      if (orm !== null) r.best1rm = Math.max(r.best1rm ?? 0, orm);
      best.set(set.id, r); perSession.set(set.id, (perSession.get(set.id) ?? 0) + set.reps);
    }
    for (const [id, reps] of perSession) { const r = best.get(id)!; if (reps > r.sessionReps) { r.sessionReps = reps; r.at = s.completed_at!; } }
  }
  return [...best.values()].sort((a, b) => b.at.localeCompare(a.at));
}

export type NewRecord = { exercise: string; kind: ExerciseKind | null; what: "reps" | "load" | "1rm"; value: number; before: number };
/** Records the newest finished session beat, against everything before it (nothing on someone's very first try). */
export function newRecords(sessions: Session[]): NewRecord[] {
  const finished = sessions.filter(done).sort((a, b) => a.completed_at!.localeCompare(b.completed_at!));
  if (finished.length < 2) return [];
  const latest = finished[finished.length - 1], before = new Map(personalRecords(finished.slice(0, -1)).map(r => [r.exercise, r]));
  const out: NewRecord[] = [];
  for (const r of personalRecords([latest])) {
    const old = before.get(r.exercise); if (!old) continue;
    if (r.best1rm !== null && old.best1rm !== null && r.best1rm > old.best1rm) out.push({ exercise: r.exercise, kind: r.kind, what: "1rm", value: r.best1rm, before: old.best1rm });
    else if (r.bestLoad > old.bestLoad && old.bestLoad > 0) out.push({ exercise: r.exercise, kind: r.kind, what: "load", value: r.bestLoad, before: old.bestLoad });
    else if (r.bestReps > old.bestReps) out.push({ exercise: r.exercise, kind: r.kind, what: "reps", value: r.bestReps, before: old.bestReps });
  }
  return out;
}

export type Repeat = { name: string; camera: string | null; exercises: string[] };
/** The last finished workout, ready to start again: camera moves as ?steps= (most reps done per move), anything else by id. */
export function lastWorkout(sessions: Session[]): Repeat | null {
  const last = sessions.filter(done).sort((a, b) => b.completed_at!.localeCompare(a.completed_at!))[0];
  if (!last) return null;
  const ids = (last.details?.exercises ?? []).map(e => e.exercise_id), sets = setsOf(last);
  const camera = ids.length && ids.every(id => KIND_OF.has(id))
    ? ids.slice(0, 12).map(id => `${KIND_OF.get(id)}:${Math.min(100, Math.max(1, ...sets.filter(s => s.id === id).map(s => s.reps), 1))}`).join(",") : null;
  return { name: last.name, camera, exercises: ids };
}

export const exerciseTitle = (r: { exercise: string; kind: ExerciseKind | null }) =>
  r.kind ? EXERCISES[r.kind].title : r.exercise.replace(/^camera_|^yoga_/, "").replace(/[-_]+/g, " ").replace(/^./, c => c.toUpperCase());
