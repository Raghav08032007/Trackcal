// Trace one saved video through the counter: phase, reading, and why a frame was not used.
//   TRACE_FILE=... [TRACE_FROM=9 TRACE_TO=18 (seconds, every frame in between)] npx vitest run tests/pose-replay-trace.test.ts
import { it } from "vitest";
import { readFileSync } from "node:fs";
import { SessionTracker } from "../src/lib/pose/session-tracker";
import type { ExerciseKind, PoseFrame } from "../src/lib/pose/types";

it.skipIf(!process.env.TRACE_FILE)("trace a saved video", () => {
  const file = process.env.TRACE_FILE!, kind = file.split(/[\/]/).pop()!.split("_")[0] as ExerciseKind;
  const from = Number(process.env.TRACE_FROM ?? Infinity) * 1000, to = Number(process.env.TRACE_TO ?? -Infinity) * 1000;
  const frames = JSON.parse(readFileSync(file, "utf8")) as PoseFrame[], t = new SessionTracker(kind);
  let lastSec = -1;
  for (const f of frames) {
    const r = t.frame(f), o = t.lastObservation, sec = Math.floor(f.timestamp / 1000), every = f.timestamp >= from && f.timestamp <= to;
    if (sec !== lastSec || every) {
      lastSec = sec;
      console.log(`${(f.timestamp / 1000).toFixed(2).padStart(6)}s reps ${r?.reps ?? "-"} ${String(r?.phase ?? "").padEnd(10)} ${o?.valid ? Math.round(o.angle) : "—"} ${o?.valid ? "" : o?.reason ?? ""} ${o?.restart ? "RESTART" : ""} ${r?.rejection ?? ""}`);
    }
  }
}, 300000);
