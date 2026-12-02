// Replays real pose-model output saved by the video bench (node tools/video-bench/run.mjs <folder> --dump) through the counter, with
// the model's 3D world landmarks and without, so a counter change can be judged on real MediaPipe output in seconds.
//   REPLAY_DIR="F:/track cal/videos/angles" npx vitest run tests/pose-replay.test.ts --reporter=verbose
import { it } from "vitest";
import { readdirSync, readFileSync } from "node:fs";
import path from "node:path";
import { SessionTracker } from "../src/lib/pose/session-tracker";
import type { ExerciseKind, PoseFrame } from "../src/lib/pose/types";

export function replay(dir: string) {
  const rows: { file: string; kind: ExerciseKind; truth: number; flat: number; world: number }[] = [];
  for (const file of readdirSync(dir).filter(f => f.endsWith(".landmarks.json")).sort()) {
    const m = /^([a-z]+)_(\d+)reps/.exec(file); if (!m) continue;
    const kind = m[1] as ExerciseKind, truth = Number(m[2]), frames = JSON.parse(readFileSync(path.join(dir, file), "utf8")) as PoseFrame[];
    const run = (keepWorld: boolean) => { const t = new SessionTracker(kind); for (const f of frames) t.frame(keepWorld ? f : { ...f, worldLandmarks: undefined }); return t.counter.reps; };
    rows.push({ file: file.replace(".landmarks.json", "").replace(/_avatar-/, " "), kind, truth, flat: run(false), world: run(true) });
  }
  return rows;
}

it.skipIf(!process.env.REPLAY_DIR)("replay saved pose output", () => {
  const rows = replay(process.env.REPLAY_DIR!), ok = (n: number, t: number) => Math.abs(n - t) <= 1;
  for (const r of rows) console.log(`${r.file.padEnd(44)} truth ${r.truth}  2D ${r.flat}${ok(r.flat, r.truth) ? " " : "✗"}  3D ${r.world}${ok(r.world, r.truth) ? " " : "✗"}`);
  const share = (k: "flat" | "world") => Math.round(100 * rows.filter(r => ok(r[k], r.truth)).length / rows.length);
  console.log(`within one rep: 2D ${share("flat")}%  with 3D ${share("world")}%  (${rows.length} videos)`);
}, 600000);
