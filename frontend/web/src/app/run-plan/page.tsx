// Running plans (Phase 12): pick a goal from 5 km to marathon, get weeks of runs with pace targets, run each one with a voice that
// guides every step, and watch the plan adapt to how your runs actually go (backend services/run_plans.py).
import { locale, t, msg } from "@/lib/i18n";
import { useEffect, useState } from "react";
import Link from "@/lib/navigation";
import { useAccount } from "@/components/account-session";
import { GOALS, RUN_HINTS, RUN_TYPES, clock, distanceText, goalTitle, outdoors, paceText, type Goal, type Plan, type PlanChange, type PlanRun } from "@/lib/outdoors";
import { PlanSteps as Steps } from "@/components/plan-steps";

export const metadata = { title: msg("TrackCal — Running plan") };
const WEEKDAYS = [msg("Mon"), msg("Tue"), msg("Wed"), msg("Thu"), msg("Fri"), msg("Sat"), msg("Sun")];

export default function Page() {
  const { ready, user } = useAccount();
  if (!ready) return <main className="account-loading">{t("Loading…")}</main>;
  if (!user) return <main className="account-page"><section className="account-card"><h1>{t("Running plans")}</h1><p>{t("Sign in to get a plan from 5 km to marathon that adapts to your runs.")}</p><Link className="account-primary" href="/login?next=/run-plan">{t("Sign in")}</Link></section></main>;
  return <RunPlan />;
}

function RunPlan() {
  const [plan, setPlan] = useState<Plan | null | undefined>(undefined), [recent, setRecent] = useState<number | null>(null), [error, setError] = useState(""), [making, setMaking] = useState(false);
  useEffect(() => { outdoors<{ plan: Plan | null; recent_5k_s?: number | null }>("plan").then(r => { setPlan(r.plan); setRecent(r.recent_5k_s ?? null); }).catch(f => { setError(f instanceof Error ? f.message : t("Could not load your plan.")); setPlan(null); }); }, []);
  async function end() {
    if (!plan || !window.confirm(t("End this plan? Your runs stay in your activities."))) return;
    try { await outdoors(`plan/${plan.id}`, "DELETE"); setPlan(null); } catch (f) { setError(f instanceof Error ? f.message : t("Could not save.")); }
  }
  if (plan === undefined) return <main className="account-loading">{t("Loading your plan…")}</main>;
  return <main className="wellness-page run-plan-page">
    <section className="camera-intro outdoors-hero"><span className="eyebrow">{t("RUNNING PLAN")}</span>
      <h1>{plan && !making ? t("Your {goal} plan", { goal: goalTitle(plan.goal) }) : t("From your first 5 km to a marathon")}</h1>
      <p>{plan && !making ? t("Week {week} of {weeks} · {done} of {total} runs done", { week: plan.week, weeks: plan.weeks, done: plan.done, total: plan.total }) : t("Weeks of runs with pace targets set from your own running. A voice guides every step, and the plan adapts to how your runs go.")}</p>
      {plan && !making && <div className="plan-progress" role="progressbar" aria-valuemin={0} aria-valuemax={plan.total} aria-valuenow={plan.done} aria-label={t("Plan progress")}><span style={{ width: `${Math.round(plan.done / Math.max(1, plan.total) * 100)}%` }} /></div>}
    </section>
    {error && <p role="alert" className="camera-alert">{error}</p>}
    {!plan || making ? <Setup recent={recent} onMade={p => { setPlan(p); setMaking(false); }} onCancel={plan ? () => setMaking(false) : undefined} />
      : <PlanView plan={plan} onNew={() => setMaking(true)} onEnd={() => void end()} />}
  </main>;
}

function Setup({ recent, onMade, onCancel }: { recent: number | null; onMade: (p: Plan) => void; onCancel?: () => void }) {
  const [goal, setGoal] = useState<Goal>("5k"), [level, setLevel] = useState<"new" | "regular">("regular"), [days, setDays] = useState<3 | 4 | 5>(3);
  const [min, setMin] = useState(""), [sec, setSec] = useState(""), [start, setStart] = useState<"this_week" | "next_week">("next_week"), [busy, setBusy] = useState(false), [note, setNote] = useState("");
  const typed = min ? Number(min) * 60 + Number(sec || 0) : null;
  async function make() {
    setBusy(true); setNote("");
    try { onMade((await outdoors<{ plan: Plan }>("plan", "POST", { goal, level, days, start, ...(typed && level === "regular" ? { recent_5k_s: typed } : {}) })).plan); }
    catch (f) { setNote(f instanceof Error ? f.message : t("Could not save.")); setBusy(false); }
  }
  return <section className="account-card plan-setup">
    <h2>{t("Your goal")}</h2>
    <div className="plan-goals" role="radiogroup" aria-label={t("Your goal")}>{GOALS.map(g => <button key={g.id} type="button" role="radio" aria-checked={goal === g.id} disabled={g.id === "marathon" && level === "new"} onClick={() => setGoal(g.id)}><strong>{t(g.title)}</strong><small>{t("{n} weeks", { n: g.weeks })}</small></button>)}</div>
    <h2>{t("Where you are now")}</h2>
    <div className="camera-equipment" role="group" aria-label={t("Where you are now")}>
      <button type="button" aria-pressed={level === "new"} onClick={() => { setLevel("new"); if (goal === "marathon") setGoal("half"); }}>{t("New to running")}</button>
      <button type="button" aria-pressed={level === "regular"} onClick={() => setLevel("regular")}>{t("I run already")}</button></div>
    {level === "new" ? <p className="rep-replay-note">{t("The 5 km plan starts with one minute of running at a time, with walks between. Check with a doctor first if you have a heart condition or haven't exercised in a long time.")}</p>
      : <><label className="plan-time">{t("Your 5 km time, if you know it")}<span><input inputMode="numeric" aria-label={t("Minutes")} placeholder="28" value={min} maxLength={2} onChange={e => setMin(e.target.value.replace(/\D/g, ""))} /> : <input inputMode="numeric" aria-label={t("Seconds")} placeholder="00" value={sec} maxLength={2} onChange={e => setSec(e.target.value.replace(/\D/g, ""))} /></span></label>
        <p className="rep-replay-note">{recent ? t("Leave it blank to use your best recent GPS 5 km: {time}.", { time: clock(recent) }) : t("Leave it blank to start from a 30-minute 5 km; the plan speeds up after your first runs.")}</p></>}
    <h2>{t("Runs a week")}</h2>
    <div className="camera-equipment" role="group" aria-label={t("Runs a week")}>{([3, 4, 5] as const).map(d => <button key={d} type="button" aria-pressed={days === d} onClick={() => setDays(d)}>{d}</button>)}</div>
    <div className="camera-equipment" role="group" aria-label={t("Start")}><button type="button" aria-pressed={start === "this_week"} onClick={() => setStart("this_week")}>{t("This week")}</button><button type="button" aria-pressed={start === "next_week"} onClick={() => setStart("next_week")}>{t("Next Monday")}</button></div>
    <div className="account-actions"><button className="account-primary" disabled={busy || (typed !== null && (typed < 750 || typed > 3600))} onClick={() => void make()}>{busy ? t("Making your plan…") : t("Make my plan")}</button>{onCancel && <button onClick={onCancel}>{t("Cancel")}</button>}</div>
    {typed !== null && (typed < 750 || typed > 3600) && <p className="rep-replay-note">{t("A 5 km time between 12:30 and 60:00, please.")}</p>}
    {note && <p role="status" className="camera-alert">{note}</p>}
  </section>;
}

function changeText(c: PlanChange) {
  if (c.why === "faster") return t("Your paces got faster ({from} → {to} per km at 5 km pace) after a strong run.", { from: paceText(c.from!), to: paceText(c.to!) });
  if (c.why === "hard") return t("Two runs in a row felt too hard, so your paces are a little easier and next week is lighter.");
  return t("You missed {n} runs this week, so next week is lighter. Pick up where you are; don't try to catch up.", { n: c.count ?? 2 });
}

function PlanView({ plan, onNew, onEnd }: { plan: Plan; onNew: () => void; onEnd: () => void }) {
  const [week, setWeek] = useState(plan.week);
  const next = plan.next, runs = plan.runs.filter(r => r.week === week);
  return <>
    {next && <section className="account-card plan-next">
      <span className="eyebrow">{next.status === "today" ? t("TODAY") : t("NEXT RUN")} · {new Date(next.date + "T12:00").toLocaleDateString(locale(), { weekday: "long", day: "numeric", month: "short" })}</span>
      <h2>{t(RUN_TYPES[next.type])}</h2><p>{t(RUN_HINTS[next.type])}</p>
      <Steps steps={next.steps} />
      <p className="route-total">{t("About {distance} · {time}", { distance: distanceText(next.metres), time: clock(next.seconds) })}</p>
      <div className="account-actions"><Link className="account-primary" href={`/workouts/gps?plan=${plan.id}&run=${next.key}`}>{t("Start guided run")}</Link></div>
    </section>}
    {!next && <section className="account-card"><h2>{t("Plan complete")}</h2><p>{t("Every run of this plan is behind you. Start a new goal when you're ready.")}</p></section>}
    <section className="account-card plan-paces"><h2>{t("Your paces")}</h2>
      <dl className="big-numbers">{(["easy", "long", "tempo", "interval", "race"] as const).map(z => <div key={z}><dt>{z === "race" ? t("Goal race pace") : z === "interval" ? t("Intervals") : t(RUN_TYPES[z === "easy" ? "easy" : z === "long" ? "long" : "tempo"])}</dt><dd>{paceText(plan.paces[z])}<small> /km</small></dd></div>)}</dl>
      <p className="rep-replay-note">{t("Predicted {goal} time: {time}.", { goal: goalTitle(plan.goal), time: clock(plan.predicted_s) })} {plan.p5_source === "gps" ? t("From your recent GPS runs.") : plan.p5_source === "typed" ? t("From the 5 km time you gave.") : t("A starting guess; it adapts after your first runs.")}</p></section>
    {plan.changes.length > 0 && <section className="account-card plan-changes"><h2>{t("How your plan adapted")}</h2><ul>{[...plan.changes].reverse().map((c, i) => <li key={i} data-why={c.why}><time>{c.on}</time> {changeText(c)}</li>)}</ul></section>}
    <section className="account-card plan-weeks"><div className="plan-week-head"><button type="button" aria-label={t("Previous week")} disabled={week <= 1} onClick={() => setWeek(w => w - 1)}>‹</button><h2>{t("Week {n}", { n: week })}</h2><button type="button" aria-label={t("Next week")} disabled={week >= plan.weeks} onClick={() => setWeek(w => w + 1)}>›</button></div>
      <ul className="plan-runs">{runs.map(r => <RunRow key={r.key} run={r} planId={plan.id} />)}</ul></section>
    <div className="account-actions plan-end"><button onClick={onNew}>{t("Choose a new goal")}</button><button className="danger-button" onClick={onEnd}>{t("End plan")}</button></div>
  </>;
}

function RunRow({ run: r, planId }: { run: PlanRun; planId: string }) {
  const verdict = r.result?.verdict === "on" ? t("on pace") : r.result?.verdict === "fast" ? t("faster than planned") : r.result?.verdict === "slow" ? t("slower than planned") : "";
  return <li className="plan-run" data-status={r.status} data-type={r.type}>
    <span className="plan-day">{t(WEEKDAYS[r.day])}</span>
    <span className="plan-what"><strong>{t(RUN_TYPES[r.type])}</strong><small>{distanceText(r.metres)} · {clock(r.seconds)}</small></span>
    <span className="plan-state">{r.status === "done" ? <Link href={`/activities/${r.result!.activity_id}`}>{t("Done")}{verdict && ` · ${verdict}`}</Link> : r.status === "missed" ? t("Missed") : r.status === "today" ? <Link href={`/workouts/gps?plan=${planId}&run=${r.key}`}>{t("Start")}</Link> : new Date(r.date + "T12:00").toLocaleDateString(locale(), { day: "numeric", month: "short" })}</span>
  </li>;
}
