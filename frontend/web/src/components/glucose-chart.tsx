// Glucose charts (Phase 19): one day's readings with the target band and the meals eaten, and a meal's own curve.
// One line, one axis; the band is the person's target range; meal markers carry their result in words in the tooltip and the
// table below, never colour alone. Drawn at the container's real width so text stays readable on a phone.
import { msg, t } from "@/lib/i18n";
import { useEffect, useRef, useState } from "react";
import { inUnit, riseIn, type Level, type MealResponse, type Unit } from "@/lib/glucose";

export const LEVEL_TEXT: Record<Level, string> = { steady: msg("Steady"), moderate: msg("Moderate rise"), spike: msg("Spike"), unknown: msg("Not measured") };

function useWidth<T extends HTMLElement>() {
  const ref = useRef<T>(null), [width, setWidth] = useState(0);
  useEffect(() => {
    const el = ref.current; if (!el) return;
    setWidth(el.clientWidth || 320);
    if (typeof ResizeObserver === "undefined") return; // older browsers: drawn once at the first width
    const ro = new ResizeObserver(([e]) => setWidth(Math.round(e.contentRect.width) || 320)); ro.observe(el);
    return () => ro.disconnect();
  }, []);
  return [ref, width] as const;
}

const hhmm = (minute: number) => { const m = Math.round(minute) % 1440; return `${String(Math.floor(m / 60)).padStart(2, "0")}:${String(m % 60).padStart(2, "0")}`; };

type Point = { minute: number; value: number };
type Marker = MealResponse & { minute: number };

export function DayChart({ points, meals, low, high, unit, label }: { points: Point[]; meals: Marker[]; low: number; high: number; unit: Unit; label: string }) {
  const [ref, width] = useWidth<HTMLDivElement>();
  const [hover, setHover] = useState<number | null>(null);
  const H = 240, pad = { l: 40, r: 12, t: 14, b: 28 };
  const values = points.map(p => p.value);
  const top = Math.max(high + 40, ...values.map(v => v + 15)), bottom = Math.min(50, ...values.map(v => v - 10));
  const w = Math.max(width - pad.l - pad.r, 10), h = H - pad.t - pad.b;
  const x = (m: number) => pad.l + (m / 1440) * w, y = (v: number) => pad.t + (1 - (v - bottom) / (top - bottom)) * h;
  // Breaks in the line where the sensor had no reading for over 45 minutes.
  const path = points.map((p, i) => `${i && p.minute - points[i - 1].minute <= 45 ? "L" : "M"}${x(p.minute).toFixed(1)},${y(p.value).toFixed(1)}`).join("");
  const ticks = [low, high, ...(top > 200 ? [200] : []), ...(top > 260 ? [250] : [])].filter((v, i, a) => a.indexOf(v) === i);
  const valueAt = (m: number) => { let best: Point | null = null; for (const p of points) if (!best || Math.abs(p.minute - m) < Math.abs(best.minute - m)) best = p; return best; };
  const near = hover === null ? null : valueAt(hover);
  const meal = hover === null ? null : meals.find(m => Math.abs(m.minute - hover) <= 20) ?? null;
  const move = (clientX: number, el: Element) => { const r = el.getBoundingClientRect(); const m = ((clientX - r.left - pad.l) / w) * 1440; setHover(Math.max(0, Math.min(1439, m))); };
  return <div ref={ref} className="glu-chart" style={{ height: H }}>
    {width > 0 && <svg width={width} height={H} role="img" aria-label={label}
      onPointerMove={e => move(e.clientX, e.currentTarget)} onPointerDown={e => move(e.clientX, e.currentTarget)} onPointerLeave={() => setHover(null)}>
      <rect className="glu-band" x={pad.l} width={w} y={y(high)} height={Math.max(0, y(low) - y(high))} rx={6} />
      {ticks.map(v => <g key={v}><line className="glu-grid" x1={pad.l} x2={pad.l + w} y1={y(v)} y2={y(v)} />
        <text className="glu-axis" x={pad.l - 6} y={y(v) + 4} textAnchor="end">{inUnit(v, unit)}</text></g>)}
      {[0, 360, 720, 1080, 1440].map(m => <text key={m} className="glu-axis" x={x(m)} y={H - 8} textAnchor={m === 0 ? "start" : m === 1440 ? "end" : "middle"}>{m === 1440 ? "24:00" : hhmm(m)}</text>)}
      <path className="glu-line" d={path} />
      {meals.map(m => <g key={m.meal_id} className={`glu-meal is-${m.level}`}>
        <line x1={x(m.minute)} x2={x(m.minute)} y1={pad.t} y2={pad.t + h} />
        <circle cx={x(m.minute)} cy={pad.t + h} r={6} /></g>)}
      {near && <g className="glu-cross"><line x1={x(near.minute)} x2={x(near.minute)} y1={pad.t} y2={pad.t + h} /><circle cx={x(near.minute)} cy={y(near.value)} r={5} /></g>}
    </svg>}
    {near && <div className="glu-tip" style={{ insetInlineStart: Math.min(Math.max(x(near.minute) - 80, 0), Math.max(width - 170, 0)) }} role="status">
      <strong>{hhmm(near.minute)} · {inUnit(near.value, unit)} {unit}</strong>
      {meal && <span>{meal.name} · {t(LEVEL_TEXT[meal.level])}{meal.rise !== null ? ` (+${riseIn(meal.rise, unit)})` : ""}</span>}</div>}
  </div>;
}

/** A meal's own curve: from 30 minutes before to 3 hours after, with the starting value as a dashed line and the peak marked. */
export function MealCurve({ meal, unit }: { meal: MealResponse; unit: Unit }) {
  const [ref, width] = useWidth<HTMLDivElement>();
  const H = 64, c = meal.curve;
  if (c.length < 2) return null;
  const vals = c.map(p => p[1]), lo = Math.min(...vals) - 5, hi = Math.max(...vals) + 5;
  const x = (m: number) => ((m + 30) / 210) * width, y = (v: number) => 4 + (1 - (v - lo) / (hi - lo)) * (H - 8);
  const peak = c.reduce((a, b) => (b[1] > a[1] ? b : a));
  return <div ref={ref} className={`glu-curve is-${meal.level}`} style={{ height: H }} aria-hidden="true">
    {width > 0 && <svg width={width} height={H}>
      {meal.baseline !== null && <line className="glu-base" x1={0} x2={width} y1={y(meal.baseline)} y2={y(meal.baseline)} />}
      <line className="glu-eat" x1={x(0)} x2={x(0)} y1={0} y2={H} />
      <path d={c.map((p, i) => `${i ? "L" : "M"}${x(p[0]).toFixed(1)},${y(p[1]).toFixed(1)}`).join("")} />
      <circle cx={x(peak[0])} cy={y(peak[1])} r={4} />
    </svg>}
    <span className="sr-only">{inUnit(peak[1], unit)}</span>
  </div>;
}
