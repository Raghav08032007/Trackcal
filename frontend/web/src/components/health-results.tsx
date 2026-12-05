// What a blood report means (Phase 18): the values grouped as doctors read them, each in plain words with how it moved since the
// last report and the foods that help, questions to take to the doctor, the plan, and a one-page sheet to print for the doctor.
import { date, t } from "@/lib/i18n";
import { useState } from "react";
import { Bean, Bone, Candy, Check, Copy, Droplets, FlaskConical, HeartPulse, Minus, Plus, Printer, Stethoscope, Sun, TrendingDown, TrendingUp, Zap, type LucideIcon } from "lucide-react";
import Link from "@/lib/navigation";
import { LabRangeBar } from "@/components/ds/metrics";
import { TARGET_TEXT, change, grouped, scale, type Assessment, type Finding, type Summary } from "@/lib/health";

const ICONS: Record<string, LucideIcon> = { sugar: Candy, heart: HeartPulse, blood: Droplets, vitamins: Sun, liver: FlaskConical, kidney: Bean, thyroid: Zap, minerals: Bone, other: Stethoscope };
const longDate = (d: string) => date(d, { day: "numeric", month: "long", year: "numeric" });
const capital = (s: string) => s.charAt(0).toLocaleUpperCase() + s.slice(1);
const rangeText =(f: Finding) => f.low !== null && f.high !== null ? `${f.low} – ${f.high}` : f.high !== null ? t("under {n}", { n: f.high }) : f.low !== null ? t("over {n}", { n: f.low }) : "";

const EXERCISE_TEXT = (e: Record<string, number | boolean | string>) => [
  e.cardio_min && t("{n} minutes of brisk activity a week", { n: Number(e.cardio_min) }), e.strength_days && t("Strength training {n} days a week", { n: Number(e.strength_days) }),
  e.post_meal_walk && t("A 10-15 minute walk after lunch and dinner"), e.outdoor_minutes && t("{n} minutes outdoors in morning sun", { n: Number(e.outdoor_minutes) }),
  e.intervals_per_week && t("{n} short interval sessions a week", { n: Number(e.intervals_per_week) }), e.intensity && t("Keep intensity {level}", { level: t(String(e.intensity)) }),
  e.low_impact && t("Low-impact exercise only"), e.build_up && t("Build up gradually"), e.no_high_protein && t("No high-protein muscle-gain plans"),
].filter(Boolean) as string[];

type Data = { report: { report_date: string; lab_name?: string | null } } & Assessment;

function Moved({ f, history }: { f: Finding; history: Summary["history"] }) {
  const past = history[f.code] ?? [], prev = past.length > 1 ? past[past.length - 2] : undefined, how = change(f, prev?.value);
  if (!how || !prev) return null;
  const [Icon, text] = how === "better" ? [TrendingDown, t("Closer to normal than on {date}", { date: longDate(prev.date) })]
    : how === "worse" ? [TrendingUp, t("Further from normal than on {date}", { date: longDate(prev.date) })]
    : [Minus, f.status === "normal" ? t("Still in range, as on {date}", { date: longDate(prev.date) }) : t("About the same as on {date}", { date: longDate(prev.date) })];
  return <p className={`health-moved is-${how}`}><Icon size={15} aria-hidden="true" />{text}</p>;
}

function Card({ f, history, index }: { f: Finding; history: Summary["history"]; index: number }) {
  const s = scale(f), past = history[f.code] ?? [], prev = past.length > 1 ? past[past.length - 2].value : undefined;
  return <div className={`ds-card health-card is-${f.status}`} style={{ animationDelay: `${Math.min(index, 8) * 50}ms` }}>
    <LabRangeBar lab={{ name: f.name, value: f.value, unit: f.unit, low: f.low ?? s.min, high: f.high ?? s.max, min: s.min, max: s.max, previous: prev, note: f.explanation }} />
    <Moved f={f} history={history} />
    {f.about && <p className="health-about"><strong>{t("What it is:")}</strong> {f.about}</p>}
    {!!f.foods?.length && <div className="health-foods"><span>{t("Foods that help")}</span>
      {f.foods.map(x => <Link key={x.query} className="health-food" href={`/food-library?q=${encodeURIComponent(x.query)}`}>{capital(x.name)}</Link>)}</div>}
    <p className="health-from">{t("Normal range from {range_from}.", { range_from: f.range_from })}{f.source && <>{" "}{t("Guideline: {source}.", { source: f.source })}</>}</p>
  </div>;
}

function Questions({ items }: { items: string[] }) {
  const [copied, setCopied] = useState(false);
  const copy = async () => { try { await navigator.clipboard.writeText(items.map((q, i) => `${i + 1}. ${q}`).join("\n")); setCopied(true); setTimeout(() => setCopied(false), 2500); } catch { /* the list stays on screen */ } };
  return <section className="ds-section" aria-labelledby="h-ask"><div className="ds-card health-ask">
    <div className="health-ask-head"><span className="health-ask-icon" aria-hidden="true"><Stethoscope size={20} /></span><h2 id="h-ask">{t("Questions for your doctor")}</h2>
      <button type="button" className="ds-btn ds-btn-quiet health-copy" onClick={() => void copy()}>{copied ? <Check size={16} aria-hidden="true" /> : <Copy size={16} aria-hidden="true" />}{copied ? t("Copied") : t("Copy")}</button></div>
    <ol className="health-ask-list">{items.map(q => <li key={q}>{q}</li>)}</ol>
    <p className="ds-sub">{t("Take these to your next visit. Only your doctor can tell what your results mean for you.")}</p>
    <span className="sr-only" role="status">{copied ? t("Copied") : ""}</span>
  </div></section>;
}

/** Shown only when printing: one page with every value, its range and the questions, for the doctor. */
function DoctorSheet({ data }: { data: Data }) {
  return <section className="health-print" aria-hidden="true">
    <h1>{t("Blood report summary")}</h1>
    <p>{t("Sample taken {date}", { date: longDate(data.report.report_date) })}{data.report.lab_name ? ` · ${data.report.lab_name}` : ""}</p>
    <table><thead><tr><th>{t("Test")}</th><th>{t("Result")}</th><th>{t("Normal range")}</th><th>{t("Status")}</th></tr></thead>
      <tbody>{grouped(data.findings).flatMap(g => [<tr key={g.key} className="health-print-group"><th colSpan={4}>{t(g.title)}</th></tr>,
        ...g.findings.map(f => <tr key={f.code}><td>{f.name}</td><td>{f.value} {f.unit}</td><td>{rangeText(f)}</td><td>{f.status === "normal" ? t("Normal") : f.status === "high" ? t("High") : t("Low")}</td></tr>)])}</tbody></table>
    {!!data.questions?.length && <><h2>{t("Questions for your doctor")}</h2><ol>{data.questions.map(q => <li key={q}>{q}</li>)}</ol></>}
    <p className="health-print-fine">{t("Values as the person confirmed them from their lab report, in TrackCal. Not a diagnosis.")}</p>
  </section>;
}

export function Results({ data, history, onAdd }: { data: Data; history: Summary["history"]; onAdd: () => void }) {
  const groups = grouped(data.findings), out = data.findings.filter(f => f.status !== "normal");
  let n = 0;
  return <>
    {data.safety !== "ok" && <section className={`health-safety is-${data.safety}`} role="alert"><strong>{data.safety === "today" ? t("See a doctor today") : t("See a doctor this week")}</strong><p>{data.safety_message}</p></section>}
    <section className="ds-section" aria-labelledby="h-res">
      <div className="health-res-head"><div><h2 id="h-res">{t("Your report of {n}", { n: longDate(data.report.report_date) })}</h2>
        <p className="ds-lead">{out.length ? t("{length} of {length2} results need attention.", { length: out.length, length2: data.findings.length }) : t("Every result is in the normal range.")}</p></div>
        <div className="health-res-actions"><button type="button" className="ds-btn ds-btn-quiet" onClick={() => window.print()}><Printer size={16} aria-hidden="true" />{t("Print for my doctor")}</button>
          <button type="button" className="ds-btn ds-btn-quiet" onClick={onAdd}><Plus size={16} aria-hidden="true" />{t("Add a newer report")}</button></div></div>
      <nav className="health-groups" aria-label={t("Sections of your report")}>{groups.map(g => { const Icon = ICONS[g.key] ?? Stethoscope, bad = g.findings.filter(f => f.status !== "normal").length;
        return <a key={g.key} href={`#g-${g.key}`} className={`health-group-chip${bad ? " is-out" : ""}`}><Icon size={16} aria-hidden="true" />{t(g.title)}
          <span className="health-group-count">{bad ? t("{count} to look at", { count: bad }) : t("All normal")}</span></a>; })}</nav>
      {groups.map(g => { const Icon = ICONS[g.key] ?? Stethoscope;
        return <div key={g.key} id={`g-${g.key}`} className="health-group"><h3><span className={`health-group-icon is-${g.key}`} aria-hidden="true"><Icon size={18} /></span>{t(g.title)}</h3>
          <div className="ds-grid">{g.findings.map(f => <Card key={f.code} f={f} history={history} index={n++} />)}</div></div>; })}
    </section>
    {!!data.questions?.length && <Questions items={data.questions} />}
    {data.plan && <section className="ds-section" aria-labelledby="h-plan"><h2 id="h-plan">{t("Your plan from this report")}</h2>
      <div className="ds-grid">
        {Object.keys(data.plan.targets).length > 0 && <div className="ds-card"><h3>{t("Daily food targets")}</h3><ul className="health-list">{Object.entries(data.plan.targets).map(([k, v]) => <li key={k}>{TARGET_TEXT[k]?.(v) ?? `${k}: ${v}`}</li>)}</ul></div>}
        {EXERCISE_TEXT(data.plan.exercise).length > 0 && <div className="ds-card"><h3>{t("Movement")}</h3><ul className="health-list">{EXERCISE_TEXT(data.plan.exercise).map(x => <li key={x}>{x}</li>)}</ul></div>}
        {data.plan.retest_on && <div className="ds-card"><h3>{t("Retest")}</h3><p className="t-num health-retest">{date(data.plan.retest_on, { day: "numeric", month: "short", year: "numeric" })}</p><p className="ds-sub">{t("Retest then to see how far these changes moved your numbers.")}</p></div>}
      </div>
      {data.plan.diet.length > 0 && <div className="ds-card health-plan-card"><h3>{t("What to eat")}</h3><ul className="health-list">{data.plan.diet.map(x => <li key={x}>{x}</li>)}</ul></div>}
      {data.plan.move.length > 0 && <div className="ds-card health-plan-card"><h3>{t("How to move")}</h3><ul className="health-list">{data.plan.move.map(x => <li key={x}>{x}</li>)}</ul></div>}
      {(data.plan.why?.length ?? 0) > 0 && <div className="ds-card health-why health-plan-card"><h3>{t("Why these changes")}</h3>
        <ul className="health-list">{data.plan.why!.map(w => <li key={w.rule}><strong>{w.about}</strong>{" "}{t("— follows {source}. Retest in about {n} months.", { source: w.source, n: Math.round(w.retest_days / 30) })}</li>)}</ul>
        {data.plan.activity_source && <p className="ds-sub">{t("Activity amounts: {activity_source}.", { activity_source: data.plan.activity_source })}</p>}
        <p className="ds-sub">{t("These are lifestyle changes for this report, checked against the guidelines named. They are not a diagnosis and never replace your doctor.")}</p></div>}
    </section>}
    {data.plan_note && <p className="onb-note">{data.plan_note}</p>}
    <p className="health-disclaimer">{data.disclaimer}</p>
    <DoctorSheet data={data} />
  </>;
}
