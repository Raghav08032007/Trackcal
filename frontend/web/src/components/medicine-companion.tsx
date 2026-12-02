// The weight-loss medicine page (Phase 5): set up what the doctor prescribed, mark each dose in one tap (with the next
// injection site suggested), log side effects with clear advice, keep muscle (protein, strength, pace) and print a report
// for the doctor. TrackCal never chooses or changes a dose.
import { t, msg, number, date } from "@/lib/i18n";
import { useCallback, useEffect, useState } from "react";
import Link from "@/lib/navigation";
import { useAccount } from "./account-session";
import { ADVICE, MOOD_HELP, NUDGE, SITE, SYMPTOM, TIP, doseText, drugLabel, medicine, scoreWord, type Advice, type Overview, type Report } from "@/lib/medicine";

/** The muscle score out of 100 as a ring (the dashboard's dial is on the 300-900 Health Score scale). */
function ScoreRing({ score }: { score: number }) {
  const r = 34, colour = score >= 80 ? "#0d9488" : score >= 50 ? "#ca8a04" : "#c2410c";
  return <svg className="medicine-ring" viewBox="0 0 84 84" width="84" height="84" role="img" aria-label={t("{score} out of 100", { score })}>
    <circle cx="42" cy="42" r={r} fill="none" stroke="currentColor" strokeOpacity=".12" strokeWidth="8" />
    <circle cx="42" cy="42" r={r} fill="none" stroke={colour} strokeWidth="8" className="ring-fill" pathLength={100} strokeLinecap="round" strokeDasharray={`${score} 100`} transform="rotate(-90 42 42)" />
    <text x="42" y="48" textAnchor="middle" fontSize="20" fontWeight="800" fill="currentColor">{score}</text></svg>;
}
const day = (iso: string) => date(iso + "T12:00:00", { weekday: "short", day: "numeric", month: "short" });
const SEVERITY: [1 | 2 | 3, string][] = [[1, msg("Mild")], [2, msg("Moderate")], [3, msg("Severe")]];

export function MedicinePage() {
  const { ready, user } = useAccount();
  if (!ready) return <main className="account-loading">{t("Loading…")}</main>;
  if (!user) return <main className="account-page"><section className="account-card"><h1>{t("Weight-loss medicine")}</h1>
    <p>{t("Sign in to track your doses, side effects and muscle while on a medicine like Ozempic, Wegovy or Mounjaro.")}</p>
    <div className="gate-actions"><Link className="gate-primary" href="/login">{t("Sign in")}</Link></div></section></main>;
  return <Companion key={user.id} />;
}

function Companion() {
  const [data, setData] = useState<Overview | null>(null), [error, setError] = useState(""), [report, setReport] = useState<Report | null>(null);
  const load = useCallback(() => medicine<Overview>().then(v => { setData(v); setError(""); }).catch(e => setError(e.message)), []);
  useEffect(() => { void load(); }, [load]);
  if (!data) return <main className="account-page medicine-page">{error ? <p role="alert" className="camera-alert">{error}</p> : <p className="account-loading">{t("Loading…")}</p>}</main>;
  const drug = data.course ? data.drugs.find(d => d.id === data.course!.drug) : null;
  return <main className="account-page medicine-page">
    <section className="camera-intro"><span className="eyebrow">{t("WEIGHT-LOSS MEDICINE")}</span><h1>{t("Your medicine, made simple.")}</h1>
      <p>{t("Track the doses your doctor prescribed, how you feel, and keep your muscle while you lose weight. TrackCal never changes your dose.")}</p></section>
    {error && <p role="alert" className="camera-alert">{error}</p>}
    {!data.course || !drug ? <Setup data={data} onDone={load} /> : <>
      <Today data={data} onChange={load} />
      <Muscle data={data} />
      <SideEffects data={data} onChange={load} />
      <section className="account-card"><h2>{t("For your doctor")}</h2>
        <p>{t("A week-by-week summary of doses, side effects, weight, protein and strength training to show at your next visit.")}</p>
        <div className="account-actions"><button type="button" className="account-primary" onClick={() => medicine<Report>("report").then(setReport).catch(e => setError(e.message))}>{t("Make my report")}</button></div>
        {report && <DoctorReport report={report} />}</section>
      <section className="account-card"><h2>{t("Your medicine")}</h2>
        <p><strong>{drugLabel(drug)}</strong> · {doseText(data.course.dose)} · {drug.every_days === 7 ? t("once a week") : t("once a day")} · {t("reminder at {time}", { time: data.course.time })}</p>
        <details><summary>{t("Change dose or medicine")}</summary><Setup data={data} onDone={load} /></details>
        <button type="button" className="account-secondary" onClick={() => { if (confirm(t("Stop tracking this medicine? Your history stays."))) void medicine("course/end", {}).then(load); }}>{t("I've stopped this medicine")}</button>
      </section></>}
    <p className="rep-replay-note">{t("For information only, not medical advice. Your doctor decides your dose and when to change it. Missed a dose? Check the leaflet or ask your pharmacist.")}</p>
  </main>;
}

function Setup({ data, onDone }: { data: Overview; onDone: () => void }) {
  const [drug, setDrug] = useState(data.course?.drug ?? data.drugs[0].id), current = data.drugs.find(d => d.id === drug)!;
  const [dose, setDose] = useState(String(data.course?.dose ?? current.doses[0] ?? "")), [time, setTime] = useState(data.course?.time ?? "09:00");
  const [start, setStart] = useState(data.today), [check, setCheck] = useState(false), [error, setError] = useState(""), [busy, setBusy] = useState(false);
  const save = async (confirmUnusual = false) => {
    setBusy(true); setError("");
    try { await medicine("course", { drug, dose: Number(dose), time, start_date: start, confirm_unusual: confirmUnusual }); onDone(); }
    catch (e) { if (e instanceof Error && e.message === "unusual_dose") setCheck(true); else setError(e instanceof Error ? e.message : t("Check the values and try again.")); }
    finally { setBusy(false); }
  };
  return <section className="account-card medicine-setup"><h2>{data.course ? t("Change your medicine") : t("Add your medicine")}</h2>
    <p>{t("Enter exactly what your doctor prescribed.")}</p>
    <form onSubmit={e => { e.preventDefault(); void save(); }} className="medicine-form">
      <label>{t("Medicine")}<select value={drug} onChange={e => { setDrug(e.target.value); const d = data.drugs.find(x => x.id === e.target.value)!; setDose(String(d.doses[0] ?? "")); setCheck(false); }}>
        {data.drugs.map(d => <option key={d.id} value={d.id}>{drugLabel(d)}</option>)}</select></label>
      <label>{t("Prescribed dose (mg)")}{current.doses.length
        ? <select value={dose} onChange={e => { setDose(e.target.value); setCheck(false); }}>{current.doses.map(n => <option key={n} value={n}>{doseText(n)}</option>)}<option value="custom">{t("Another dose")}</option></select>
        : null}
        {(!current.doses.length || dose === "custom" || !current.doses.includes(Number(dose))) && <input type="number" inputMode="decimal" step="0.01" min="0.01" max="100" required value={dose === "custom" ? "" : dose} onChange={e => { setDose(e.target.value); setCheck(false); }} aria-label={t("Prescribed dose (mg)")} />}</label>
      <label>{current.every_days === 7 ? t("First dose (your weekly dose day)") : t("First dose")}<input type="date" value={start} max={data.today} onChange={e => setStart(e.target.value)} required /></label>
      <label>{t("Remind me at")}<input type="time" value={time} onChange={e => setTime(e.target.value)} required /></label>
      {check && <p role="alert" className="camera-alert">{t("{dose} isn't one of the usual steps for this medicine. Please check your prescription.", { dose: doseText(Number(dose)) })}
        <button type="button" className="account-secondary" disabled={busy} onClick={() => void save(true)}>{t("Yes, this is what my doctor prescribed")}</button></p>}
      {error && <p role="alert" className="camera-alert">{error}</p>}
      <button type="submit" className="account-primary" disabled={busy || !dose || dose === "custom"}>{t("Save")}</button>
    </form></section>;
}

function Today({ data, onChange }: { data: Overview; onChange: () => void }) {
  const s = data.schedule!, drug = data.drugs.find(d => d.id === data.course!.drug)!, [site, setSite] = useState(data.next_site ?? ""), [busy, setBusy] = useState(false), [error, setError] = useState("");
  const due = s.current_due && !s.current_done ? s.current_due : null;
  const mark = async (status: "taken" | "skipped") => {
    setBusy(true); setError("");
    try { await medicine("doses", { day: data.today, status, site: drug.injection && status === "taken" ? site || null : null }); try { navigator.vibrate?.(30); } catch { /* not supported */ } onChange(); }
    catch (e) { setError(e instanceof Error ? e.message : t("Could not save. Try again.")); } finally { setBusy(false); }
  };
  return <section className={`account-card medicine-today${due ? " is-due" : ""}`} aria-live="polite"><h2>{t("Today")}</h2>
    {due ? <>
      <p className="medicine-due">{s.overdue_days ? t("Your dose was due {when} ({n} days ago).", { when: day(due), n: s.overdue_days }) : t("Your {dose} dose is due today.", { dose: doseText(data.course!.dose) })}</p>
      {s.overdue_days > 0 && <p>{t("Not sure what to do about a late dose? Check the leaflet or ask your pharmacist.")}</p>}
      {drug.injection && <fieldset className="medicine-sites"><legend>{t("Where did you inject? The suggested spot is next in the rotation.")}</legend>
        {data.sites.map(id => <label key={id} className={site === id ? "is-on" : ""}><input type="radio" name="site" value={id} checked={site === id} onChange={() => setSite(id)} />{t(SITE[id])}{id === data.next_site && <small> · {t("suggested")}</small>}</label>)}</fieldset>}
      <div className="account-actions"><button type="button" className="account-primary" disabled={busy} onClick={() => void mark("taken")}>{t("I took my dose")}</button>
        <button type="button" className="account-secondary" disabled={busy} onClick={() => void mark("skipped")}>{t("Skipped on purpose")}</button></div>
    </> : <p className="medicine-done">{s.current_done && s.current_due ? t("Done for now. Next dose: {when}.", { when: s.next_due ? day(s.next_due) : "–" }) : t("Next dose: {when}.", { when: s.next_due ? day(s.next_due) : "–" })}</p>}
    {error && <p role="alert" className="camera-alert">{error}</p>}
    <dl className="medicine-facts">
      {s.adherence !== null && <div><dt>{t("Doses on time (12 weeks)")}</dt><dd>{number(s.adherence)}%</dd></div>}
      <div><dt>{t("Missed")}</dt><dd>{number(s.missed.length)}</dd></div>
      <div><dt>{t("Doses logged")}</dt><dd>{number(s.taken_count)}</dd></div></dl>
    {data.doses.length > 0 && <details><summary>{t("Recent doses")}</summary><ul className="medicine-list">{data.doses.slice(0, 8).map(d =>
      <li key={d.id}>{day(d.day)} · {d.status === "taken" ? doseText(d.dose) : t("Skipped")}{d.site ? ` · ${t(SITE[d.site])}` : ""}
        <button type="button" className="link-button" onClick={() => void medicine(`doses/${d.id}`, undefined, "DELETE").then(onChange)} aria-label={t("Remove the dose on {day}", { day: day(d.day) })}>{t("Remove")}</button></li>)}</ul></details>}
  </section>;
}

function Muscle({ data }: { data: Overview }) {
  const g = data.guard, tg = data.targets;
  return <section className="account-card medicine-muscle"><h2>{t("Keep your muscle")}</h2>
    <div className="medicine-score"><ScoreRing score={g.score} /><div><strong>{t(scoreWord(g.score))}</strong>
      <p>{t("Out of 100 this week: protein against your target, strength sessions and how fast you are losing weight.")}</p></div></div>
    <dl className="medicine-facts">
      <div><dt>{t("Protein a day")}</dt><dd>{g.protein_avg !== null ? `${number(g.protein_avg)} g` : "–"}{tg.protein_g ? ` / ${number(tg.protein_g)} g` : ""}</dd></div>
      <div><dt>{t("Strength sessions (7 days)")}</dt><dd>{number(g.strength_7d)} / 2</dd></div>
      <div><dt>{t("Water a day")}</dt><dd>{number(tg.water_ml / 1000, { maximumFractionDigits: 1 })} L</dd></div>
      {data.loss && <div><dt>{t("Weight change")}</dt><dd>{number(-data.loss.kg_per_week, { maximumFractionDigits: 1, signDisplay: "always" })} {t("kg a week")}</dd></div>}</dl>
    {g.nudges.length > 0 && <ul className="medicine-nudges">{g.nudges.map(n => <li key={n}>{t(NUDGE[n])}{n === "strength" && <> <Link href="/workouts">{t("Find a workout")}</Link></>}{n === "weigh" && <> <Link href="/me">{t("Add weight")}</Link></>}</li>)}</ul>}
    {tg.kidney && <p>{t("You have kidney disease on record: your doctor or dietitian should set your protein.")}</p>}
  </section>;
}

function SideEffects({ data, onChange }: { data: Overview; onChange: () => void }) {
  const [symptom, setSymptom] = useState(""), [severity, setSeverity] = useState<1 | 2 | 3>(1), [advice, setAdvice] = useState<{ code: Advice; symptom: string } | null>(null), [error, setError] = useState("");
  const log = async (code = symptom, sev = severity) => {
    setError("");
    try { const r = await medicine<{ advice: Advice }>("effects", { day: data.today, symptom: code, severity: sev }); setAdvice({ code: r.advice, symptom: code }); setSymptom(""); onChange(); }
    catch (e) { setError(e instanceof Error ? e.message : t("Could not save. Try again.")); }
  };
  return <section className="account-card medicine-effects"><h2>{t("How do you feel?")}</h2>
    <p>{t("Tap anything you notice today.")}</p>
    <div className="medicine-chips" role="group" aria-label={t("Common side effects")}>{data.symptoms.common.map(s =>
      <button type="button" key={s} aria-pressed={symptom === s} onClick={() => setSymptom(s)}>{t(SYMPTOM[s])}</button>)}</div>
    {symptom && <div className="medicine-severity" role="group" aria-label={t("How strong?")}>{SEVERITY.map(([n, label]) =>
      <button type="button" key={n} aria-pressed={severity === n} onClick={() => setSeverity(n)}>{t(label)}</button>)}
      <button type="button" className="account-primary" onClick={() => void log()}>{t("Save")}</button></div>}
    <details className="medicine-warning"><summary>{t("Warning signs: get help")}</summary>
      <p>{t("If you have any of these, tap it: the app tells you what to do and adds it to your doctor's report.")}</p>
      <div className="medicine-chips">{[...data.symptoms.urgent, ...data.symptoms.doctor].map(s =>
        <button type="button" key={s} className="is-warning" onClick={() => void log(s, 3)}>{t(SYMPTOM[s])}</button>)}</div></details>
    {advice && <div className={`medicine-advice is-${advice.code}`} role={advice.code === "urgent" || advice.code === "doctor" ? "alert" : "status"}>
      <strong>{t(SYMPTOM[advice.symptom])}</strong><p>{t(ADVICE[advice.code])}</p>{advice.symptom === "mood" && <p><strong>{t(MOOD_HELP)}</strong></p>}{TIP[advice.symptom] && advice.code !== "urgent" && <p>{t(TIP[advice.symptom])}</p>}</div>}
    {error && <p role="alert" className="camera-alert">{error}</p>}
    {data.effects.length > 0 && <details><summary>{t("Recent side effects")}</summary><ul className="medicine-list">{data.effects.slice(0, 10).map(e =>
      <li key={e.id}>{day(e.day)} · {t(SYMPTOM[e.symptom] ?? e.symptom)} · {t(SEVERITY[e.severity - 1][1])}
        <button type="button" className="link-button" onClick={() => void medicine(`effects/${e.id}`, undefined, "DELETE").then(onChange)} aria-label={t("Remove")}>{t("Remove")}</button></li>)}</ul></details>}
  </section>;
}

function DoctorReport({ report }: { report: Report }) {
  const w = report.weight_change;
  return <div className="medicine-report">
    <h3>{t("TrackCal report: {medicine}", { medicine: drugLabel({ name: report.drug_name, brands: report.brands }) })}</h3>
    <p>{t("{from} to {to}. Current dose {dose}, {often}.", { from: day(report.from), to: day(report.to), dose: doseText(report.dose_now), often: report.every_days === 7 ? t("once a week") : t("once a day") })}
      {w && <> {t("Weight {from} kg to {to} kg ({kg} kg, {pct}%).", { from: number(w.from_kg), to: number(w.to_kg), kg: number(w.kg, { signDisplay: "always" }), pct: number(w.pct, { signDisplay: "always" }) })}</>}</p>
    {report.warning_signs.length > 0 && <p className="medicine-report-warn"><strong>{t("Warning signs logged:")}</strong> {report.warning_signs.map(x => `${day(x.day)}: ${t(SYMPTOM[x.symptom] ?? x.symptom)}`).join("; ")}</p>}
    <div className="report-table-wrap"><table className="report-table"><caption>{t("Week by week")}</caption>
      <thead><tr><th>{t("Week")}</th><th>{t("Doses")}</th><th>{t("Side effects")}</th><th>{t("Weight")}</th><th>{t("Protein a day")}</th><th>{t("Strength")}</th></tr></thead>
      <tbody>{report.weeks.map(r => <tr key={r.from}><td>{day(r.from)}</td>
        <td>{r.taken.length ? r.taken.map(x => doseText(x.dose)).join(", ") : "–"}{r.missed ? ` (${t("{n} missed", { n: r.missed })})` : ""}{r.skipped ? ` (${t("{n} skipped", { n: r.skipped })})` : ""}</td>
        <td>{r.effects.length ? r.effects.map(([s, sev]) => `${t(SYMPTOM[s] ?? s)} (${t(SEVERITY[sev - 1][1])})`).join(", ") : "–"}</td>
        <td>{r.weight_kg !== null ? `${number(r.weight_kg)} kg` : "–"}</td><td>{r.protein_avg_g !== null ? `${number(r.protein_avg_g)} g` : "–"}</td><td>{number(r.strength_sessions)}</td></tr>)}</tbody></table></div>
    <button type="button" className="account-secondary" onClick={() => window.print()}>{t("Print or save as PDF")}</button>
  </div>;
}
