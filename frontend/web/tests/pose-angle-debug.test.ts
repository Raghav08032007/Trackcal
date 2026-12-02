// Diagnostics for the any-angle work: why a set miscounts (rejections, shape mismatches, the angle range the counter saw).
import { it } from "vitest";
import { exerciseSet } from "./sim/move-sim";
import { SessionTracker } from "../src/lib/pose/session-tracker";
import { EXERCISE_CONFIG } from "../src/lib/pose/exercise-config";
import type { ExerciseKind } from "../src/lib/pose/types";

it.skipIf(!process.env.ANGLE_DEBUG)("why sets miscount", () => {
  for (const kind of process.env.ANGLE_DEBUG!.split(",") as ExerciseKind[]) {
    const c = EXERCISE_CONFIG[kind];
    console.log(`\n${kind}: up ${c.up}, down ${c.down}, plane ${c.plane}`);
    for (const yaw of [0, 45, 90]) for (const world of [false, true]) {
      const s = exerciseSet(kind, 2, { yaw, world }), t = new SessionTracker(kind);
      let lo = 999, hi = 0;
      for (const f of s.frames) { t.frame(f); const o = t.lastObservation; if (o?.valid) { lo = Math.min(lo, o.angle); hi = Math.max(hi, o.angle); } }
      const rej = Object.entries(t.counter.rejections).filter(([, v]) => v).map(([k, v]) => `${k} ${v}`).join(", ");
      console.log(`  ${String(yaw).padStart(2)}° ${world ? "3D" : "2D"}: ${t.counter.reps}/${s.reps}  angles ${Math.round(lo)}-${Math.round(hi)}  ${rej} ${t.counter.mismatches.join(";")}`);
    }
  }
}, 300000);
