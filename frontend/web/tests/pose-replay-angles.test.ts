// Diagnostics on real pose-model output (video bench dumps): for each video, the measured joint's on-screen angle and its 3D angle
// through the set (5th and 95th percentiles), and how squarely the limb faced the camera.
import { it } from "vitest";
import { readdirSync, readFileSync } from "node:fs";
import path from "node:path";
import { EXERCISE_CONFIG } from "../src/lib/pose/exercise-config";
import { angle, angle3, facesCamera, normalize } from "../src/lib/pose/landmarks";
import type { ExerciseKind, PoseFrame } from "../src/lib/pose/types";

const pct = (xs: number[], q: number) => { const s = xs.filter(Number.isFinite).sort((a, b) => a - b); return s.length ? Math.round(s[Math.floor(q * (s.length - 1))]) : NaN; };
it.skipIf(!process.env.REPLAY_DIR)("angles on real pose output", () => {
  const dir = process.env.REPLAY_DIR!, only = process.env.ONLY;
  for (const file of readdirSync(dir).filter(f => f.endsWith(".landmarks.json") && (!only || f.startsWith(only))).sort()) {
    const kind = file.split("_")[0] as ExerciseKind, c = EXERCISE_CONFIG[kind], frames = JSON.parse(readFileSync(path.join(dir, file), "utf8")) as PoseFrame[];
    for (const side of [0, 1] as const) {
      const [i, j, k] = c.joints[side], flat: number[] = [], deep: number[] = [], faces: number[] = [];
      for (const f of frames) {
        const p = normalize(f), w = f.worldLandmarks?.[0]; if (!p || !w) continue;
        flat.push(angle(p[i], p[j], p[k])); deep.push(angle3(w[i], w[j], w[k])); faces.push(facesCamera(w[i], w[j], w[k]));
      }
      console.log(`${file.replace(".landmarks.json", "").padEnd(42)} side ${side}  2D ${pct(flat, .05)}-${pct(flat, .95)}  3D ${pct(deep, .05)}-${pct(deep, .95)}  faces ${(pct(faces.map(x => x * 100), .5) / 100).toFixed(2)}  target ${c.down}/${c.up}`);
    }
  }
}, 600000);
