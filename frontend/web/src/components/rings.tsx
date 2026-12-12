// The three daily rings (Phase 23): the drawing (outside in: Eat, Move, Mind), the small rings for a week, and the Today card
// with the ring streak, its freezes and "rest today". Every number comes from the server (backend/services/rings.py).
import { useCallback, useEffect, useId, useState } from "react";
import { date, number, t } from "@/lib/i18n";
import Link from "@/lib/navigation";
import { Check, ChevronRight, Flame, Moon, Snowflake, Sparkles } from "lucide-react";
import { useAccount, useWorkspaceScope } from "./account-session";
import { RINGS, ringsApi, type DayRings, type Overview, type RingId } from "@/lib/rings";

const RADII = [52, 37, 22];
const EVENTS = ["trackcal-wellness", "trackcal-diary", "trackcal-workouts", "trackcal-personalization", "trackcal-storage", "trackcal-mind"];

/** Three rings, one inside the other. They fill from empty when first shown (not with reduced motion: see rings.css). */
export function RingStack({ rings, size = 140, label, thin = false }: { rings: Pick<DayRings, RingId>; size?: number; label?: string; thin?: boolean }) {
  const id = useId().replace(/:/g, ""), [shown, setShown] = useState(false);
  useEffect(() => { const frame = requestAnimationFrame(() => setShown(true)); return () => cancelAnimationFrame(frame); }, []);
  const width = thin ? 11 : 13;
  const summary = label ?? RINGS.map(r => t("{ring}: {value} of {goal}", { ring: t(r.name), value: number(rings[r.id].value), goal: number(rings[r.id].goal) })).join(", ");
  return <svg className="ring-stack" width={size} height={size} viewBox="0 0 120 120" role="img" aria-label={summary}>
    <defs>{RINGS.map(r => <linearGradient key={r.id} id={`${id}-${r.id}`} x1="0" y1="0" x2="1" y2="1"><stop offset="0" stopColor={r.colour} /><stop offset="1" stopColor={r.end} /></linearGradient>)}</defs>
    {RINGS.map((r, i) => {
      const pct = Math.min(100, Math.max(0, rings[r.id].pct)), closed = rings[r.id].closed;
      return <g key={r.id} className="ring-arc" data-closed={closed || undefined}>
        <circle cx="60" cy="60" r={RADII[i]} className="ring-track" stroke={r.colour} strokeWidth={width} />
        <circle cx="60" cy="60" r={RADII[i]} className="ring-value" stroke={`url(#${id}-${r.id})`} strokeWidth={width} pathLength={100} strokeDasharray="100 100"
          strokeDashoffset={shown ? 100 - pct : 100} transform="rotate(-90 60 60)" style={{ transitionDelay: `${i * 120}ms` }} opacity={pct ? 1 : 0} />
      </g>;
    })}
  </svg>;
}

export function MiniRings({ day, rings }: { day: string; rings: DayRings }) {
  const name = date(day + "T12:00:00Z", { weekday: "narrow" });
  return <li className="mini-ring" data-perfect={rings.closed === 3 || undefined}>
    <RingStack rings={rings} size={38} thin label={t("{day}: {n} of 3 rings closed", { day: date(day + "T12:00:00Z", { weekday: "long" }), n: rings.closed })} />
    <span aria-hidden="true">{name}</span>
  </li>;
}

export function RingLegend({ rings, compact = false }: { rings: DayRings; compact?: boolean }) {
  return <ul className={`ring-legend${compact ? " compact" : ""}`}>{RINGS.map(r => {
    const ring = rings[r.id];
    return <li key={r.id} style={{ ["--ring" as string]: r.colour }} data-closed={ring.closed || undefined}>
      <span className="ring-dot" aria-hidden="true">{ring.closed && <Check size={12} strokeWidth={3} />}</span>
      <span className="ring-name">{t(r.name)}</span>
      <span className="ring-num"><strong>{number(ring.value)}</strong>/{number(ring.goal)} {t(r.unit)}</span>
      {ring.closed && <span className="sr-only">{t("Closed")}</span>}
    </li>;
  })}</ul>;
}

export function Freezes({ count, max = 2 }: { count: number; max?: number }) {
  return <span className="ring-freezes" role="img" aria-label={t("Freezes: {n} of {max}", { n: count, max })}>
    {Array.from({ length: max }, (_, i) => <Snowflake key={i} size={16} aria-hidden="true" data-on={i < count || undefined} />)}
  </span>;
}

export function useRings() {
  const { user } = useAccount(), scope = useWorkspaceScope(), signedIn = !!user && scope !== "guest";
  const [data, setData] = useState<Overview | null>(null), [error, setError] = useState("");
  const load = useCallback(() => { if (signedIn) ringsApi<Overview>().then(d => { setData(d); setError(""); }).catch(e => setError(e instanceof Error ? e.message : String(e))); }, [signedIn]);
  useEffect(() => {
    load();
    let timer = 0;
    const soon = () => { window.clearTimeout(timer); timer = window.setTimeout(load, 900); };   // after logging a meal, a workout or a check-in
    EVENTS.forEach(e => window.addEventListener(e, soon)); window.addEventListener("focus", soon);
    return () => { EVENTS.forEach(e => window.removeEventListener(e, soon)); window.removeEventListener("focus", soon); window.clearTimeout(timer); };
  }, [load]);
  return { signedIn, data, setData, error, reload: load };
}

export function RestButton({ data, onChange }: { data: Overview; onChange: (o: Overview) => void }) {
  const [busy, setBusy] = useState(false), [note, setNote] = useState("");
  if (data.rest.planned_weekday) return <span className="ring-rest-chip"><Moon size={15} aria-hidden="true" />{t("Planned rest day")}</span>;
  const go = async (rest: boolean) => { setBusy(true); setNote(""); try { onChange(await ringsApi<Overview>("rest", "POST", { rest })); } catch (e) { setNote(e instanceof Error ? e.message : String(e)); } finally { setBusy(false); } };
  return <span className="ring-rest">
    {data.rest.today
      ? <><span className="ring-rest-chip"><Moon size={15} aria-hidden="true" />{t("Rest day")}</span><button type="button" className="ds-btn ds-btn-quiet ring-small-btn" disabled={busy} onClick={() => void go(false)}>{t("Undo")}</button></>
      : !data.streak.today_counts && <button type="button" className="ds-btn ds-btn-quiet ring-small-btn" disabled={busy || !data.rest.left} onClick={() => void go(true)}
          title={t("Rest days left this week: {n}", { n: data.rest.left })}><Moon size={15} aria-hidden="true" />{t("Rest today")}</button>}
    {note && <small role="alert">{note}</small>}
  </span>;
}

/** The Today card. Hidden for guests, and if the server can't be reached (the rest of Today still works). */
export function RingsCard() {
  const { signedIn, data, setData } = useRings();
  if (!signedIn || !data) return null;
  const r = data.rings, s = data.streak, all = r.closed === 3;
  const line = all ? t("All three rings closed. Wonderful.") : s.today_counts ? t("Today counts for your streak.") : t("Close {n} more to keep your streak.", { n: 2 - r.closed });
  return <section className="ds-card rings-card" aria-labelledby="h-rings" data-perfect={all || undefined}>
    <div className="rings-card-head"><h2 id="h-rings">{t("Your rings")}</h2><Link href="/rings" className="rings-card-link">{t("Details")}<ChevronRight size={16} aria-hidden="true" /></Link></div>
    <div className="rings-card-body">
      <div className="rings-card-art">{all && <Sparkles className="rings-sparkle" size={22} aria-hidden="true" />}<RingStack rings={r} size={132} /></div>
      <div className="rings-card-side">
        <RingLegend rings={r} />
        <p className="rings-card-line">{line}</p>
      </div>
    </div>
    <div className="rings-streak-row">
      <span className="rings-streak" title={data.rule}><Flame size={18} aria-hidden="true" /><strong>{number(s.current)}</strong> {s.current === 1 ? t("day") : t("days")}<span className="sr-only">{t("Ring streak")}</span></span>
      <Freezes count={s.freezes} />
      {s.next_freeze_in !== null && <small className="ds-sub">{t("Days to the next freeze: {n}", { n: s.next_freeze_in })}</small>}
      <RestButton data={data} onChange={setData} />
    </div>
    <ol className="mini-rings" aria-label={t("The last 7 days")}>{data.week.map(d => <MiniRings key={d.day} day={d.day} rings={d} />)}</ol>
  </section>;
}
