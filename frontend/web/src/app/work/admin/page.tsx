// Run the company (Phase 24): seats and the join code, the group report (company and team averages for the last 4 weeks;
// any group under 5 people shows nothing), team challenges, teams and people. Nobody's own numbers appear anywhere here.
import { useCallback, useEffect, useState } from "react";
import { date, number, t, msg } from "@/lib/i18n";
import Link from "@/lib/navigation";
import { useAccount } from "@/components/account-session";
import { BarChart3, EyeOff, KeyRound, Plus, Trash2, Trophy, UserCog, Users } from "lucide-react";
import { ChallengeCard, CodeShare } from "@/components/work-parts";
import { METRIC, workApi, type Figures, type Metric, type WorkAdmin } from "@/lib/partners";

export const metadata = { title: msg("TrackCal — Run the company") };

export default function Page() {
  const { ready, user } = useAccount();
  if (!ready) return <main className="account-loading">{t("Loading…")}</main>;
  if (!user) return <main className="account-page"><section className="account-card"><h1>{t("Run the company")}</h1><Link href="/login?next=/work/admin" className="account-primary">{t("Sign in")}</Link></section></main>;
  return <Admin />;
}

function Admin() {
  const [data, setData] = useState<WorkAdmin | null>(null), [error, setError] = useState(""), [code, setCode] = useState(""), [busy, setBusy] = useState(false);
  const load = useCallback(() => workApi<WorkAdmin>("admin").then(setData).catch(e => setError(e instanceof Error ? e.message : String(e))), []);
  useEffect(() => { void load(); }, [load]);
  const act = async (path: string, method: string, body?: unknown) => {
    setBusy(true); setError("");
    try { const out = await workApi<WorkAdmin & { code?: string }>(path, method, body); if (out.code) setCode(out.code); if (out.people) setData(out); return true; }
    catch (e) { setError(e instanceof Error ? e.message : String(e)); return false; } finally { setBusy(false); }
  };
  if (error && !data) return <main className="ds-page pw-page"><section className="ds-card"><h1>{t("Run the company")}</h1><p role="alert">{error}</p><Link href="/work" className="ds-btn ds-btn-quiet">{t("Back to TrackCal at work")}</Link></section></main>;
  if (!data) return <main className="ds-page pw-page"><div className="ds-skeleton pw-skeleton" aria-hidden="true" /></main>;
  const org = data.org;
  return <main className="ds-page pw-page">
    <section className="ds-hero pw-hero pw-hero-work"><span className="ds-hero-orbit" aria-hidden="true" />
      <div className="pw-hero-copy"><span className="eyebrow">{t("RUN THE COMPANY")}</span><h1>{org.name}</h1>
        <dl className="pw-hero-stats">
          <div><dt>{t("Seats used")}</dt><dd>{number(org.used)} / {number(org.seats)}</dd></div>
          <div><dt>{t("Plan")}</dt><dd>{org.plan === "pilot" ? t("Pilot") : t("Team")}</dd></div>
          {org.pilot_ends_on && <div><dt>{t("Pilot ends")}</dt><dd>{date(org.pilot_ends_on + "T12:00:00", { day: "numeric", month: "short" })}</dd></div>}
        </dl></div>
      <div className="pw-hero-art"><button className="ds-btn ds-btn-primary" onClick={() => act("admin/code", "POST")} disabled={busy}><KeyRound size={16} aria-hidden="true" /> {t("New join code")}</button></div>
    </section>
    {code && <CodeShare code={code} />}
    {error && <p role="alert" className="camera-alert">{error}</p>}
    <Report data={data} />
    <Challenges data={data} act={act} busy={busy} />
    <Teams data={data} act={act} busy={busy} />
    <People data={data} act={act} busy={busy} />
    <Close name={org.name} act={act} busy={busy} />
  </main>;
}

type Act = (path: string, method: string, body?: unknown) => Promise<boolean>;

const shown = (v: number | null | undefined, unit = "") => v === null || v === undefined ? "—" : number(v) + (unit ? " " + unit : "");

function Report({ data }: { data: WorkAdmin }) {
  const weeks = data.report.weeks, [pick, setPick] = useState(weeks.length - 1), week = weeks[pick], min = data.report.min_group;
  const top = Math.max(1, ...weeks.map(w => w.company?.active_minutes ?? 0));
  const c = week.company;
  const span = (w: { start: string; end: string }) => `${date(w.start + "T12:00:00")} – ${date(w.end + "T12:00:00")}`;
  return <section className="ds-card pw-report" aria-labelledby="h-report">
    <h2 id="h-report"><BarChart3 size={20} aria-hidden="true" /> {t("Group report")}</h2>
    <p className="ds-sub">{t("Averages per person, from steps phones counted, recorded workouts and GPS activities. Any group under {n} people shows a dash.", { n: min })}</p>
    <div className="pw-weeks" role="group" aria-label={t("Active minutes per person, by week")}>
      {weeks.map((w, i) => <button key={w.start} className={i === pick ? "pw-week pw-week-on" : "pw-week"} aria-pressed={i === pick} onClick={() => setPick(i)}
        title={`${span(w)}: ${shown(w.company?.active_minutes, t("min"))}`}>
        <span className="pw-week-bar" style={{ height: `${w.company ? Math.max(6, (100 * w.company.active_minutes) / top) : 4}%` }} />
        <strong>{shown(w.company?.active_minutes)}</strong><small>{date(w.start + "T12:00:00")}</small></button>)}
    </div>
    <h3>{t("Week of {span}", { span: span(week) })}</h3>
    {!c ? <p className="pw-hidden"><EyeOff size={16} aria-hidden="true" /> {t("Fewer than {n} people, so nothing is shown.", { n: min })}</p>
      : <ul className="pw-tiles">
          <li><span>{t("People")}</span><strong>{number(c.people)}</strong></li>
          <li><span>{t("Active this week")}</span><strong>{shown(c.active_people)}</strong></li>
          <li><span>{t("Active minutes per person")}</span><strong>{shown(c.active_minutes)}</strong></li>
          <li><span>{t("Workouts per person")}</span><strong>{shown(c.workouts)}</strong></li>
          <li><span>{t("Steps a day (phones)")}</span><strong>{shown(c.steps)}</strong></li>
        </ul>}
    <div className="pw-table-wrap"><table className="pw-table">
      <caption className="sr-only">{t("Teams in the week of {span}", { span: span(week) })}</caption>
      <thead><tr><th scope="col">{t("Team")}</th><th scope="col">{t("People")}</th><th scope="col">{t("Active minutes per person")}</th><th scope="col">{t("Workouts per person")}</th><th scope="col">{t("Steps a day (phones)")}</th></tr></thead>
      <tbody>{week.teams.map(row => <TeamRow key={row.team_id} name={row.team} f={row.figures} min={min} />)}</tbody>
    </table></div>
  </section>;
}

function TeamRow({ name, f, min }: { name: string; f: Figures; min: number }) {
  if (!f) return <tr><th scope="row">{name}</th><td colSpan={4} className="pw-hidden pw-full">{t("Fewer than {n} people, so nothing is shown.", { n: min })}</td></tr>;
  return <tr><th scope="row">{name}</th><td data-label={t("People")}>{number(f.people)}</td><td data-label={t("Active minutes per person")}>{shown(f.active_minutes)}</td>
    <td data-label={t("Workouts per person")}>{shown(f.workouts)}</td><td data-label={t("Steps a day (phones)")}>{shown(f.steps)}</td></tr>;
}

function Challenges({ data, act, busy }: { data: WorkAdmin; act: Act; busy: boolean }) {
  const today = new Date().toISOString().slice(0, 10), later = new Date(Date.now() + 13 * 864e5).toISOString().slice(0, 10);
  const [title, setTitle] = useState(""), [metric, setMetric] = useState<Metric>("active_minutes"), [start, setStart] = useState(today), [end, setEnd] = useState(later);
  return <section className="pw-challenges" aria-labelledby="h-team-ch">
    <h2 id="h-team-ch"><Trophy size={20} aria-hidden="true" /> {t("Team challenges")}</h2>
    <form className="ds-card pw-form" onSubmit={async e => { e.preventDefault(); if (await act("admin/challenges", "POST", { title, metric, starts_on: start, ends_on: end })) setTitle(""); }}>
      <label className="pw-field">{t("Name")}<input value={title} onChange={e => setTitle(e.target.value)} minLength={3} maxLength={120} required placeholder={t("Two weeks of moving more")} /></label>
      <label className="pw-field">{t("What counts")}<select value={metric} onChange={e => setMetric(e.target.value as Metric)}>{(Object.keys(METRIC) as Metric[]).map(k => <option key={k} value={k}>{t(METRIC[k].name)}</option>)}</select></label>
      <label className="pw-field">{t("Starts")}<input type="date" value={start} onChange={e => setStart(e.target.value)} required /></label>
      <label className="pw-field">{t("Ends")}<input type="date" value={end} onChange={e => setEnd(e.target.value)} required /></label>
      <button className="ds-btn ds-btn-primary" disabled={busy || title.trim().length < 3}><Plus size={16} aria-hidden="true" /> {t("Start the challenge")}</button>
    </form>
    {data.challenges.map(c => <div key={c.id} className="pw-challenge-admin"><ChallengeCard c={c} min={data.report.min_group} />
      <button className="ds-btn ds-btn-quiet" onClick={() => act(`admin/challenges/${c.id}`, "DELETE")} disabled={busy}>{t("Cancel this challenge")}</button></div>)}
  </section>;
}

function Teams({ data, act, busy }: { data: WorkAdmin; act: Act; busy: boolean }) {
  const [name, setName] = useState("");
  return <section className="ds-card pw-teams" aria-labelledby="h-teams">
    <h2 id="h-teams"><Users size={20} aria-hidden="true" /> {t("Teams")}</h2>
    <ul>{data.teams.map(x => <li key={x.id}><TeamName id={x.id} name={x.name} act={act} busy={busy} /><span className="ds-sub">{t("People: {n}", { n: number(x.people) })}</span>
      <button className="ds-btn ds-btn-quiet" aria-label={t("Remove the team {name}", { name: x.name })} onClick={() => act(`admin/teams/${x.id}`, "DELETE")} disabled={busy}><Trash2 size={16} aria-hidden="true" /></button></li>)}</ul>
    <form className="pw-inline" onSubmit={async e => { e.preventDefault(); if (await act("admin/teams", "POST", { name })) setName(""); }}>
      <label className="pw-field">{t("New team")}<input value={name} onChange={e => setName(e.target.value)} maxLength={40} required /></label>
      <button className="ds-btn ds-btn-quiet" disabled={busy || !name.trim()}><Plus size={16} aria-hidden="true" /> {t("Add")}</button>
    </form>
  </section>;
}

function TeamName({ id, name, act, busy }: { id: string; name: string; act: Act; busy: boolean }) {
  const [value, setValue] = useState(name);
  return <input className="pw-team-name" aria-label={t("Team name")} value={value} maxLength={40} disabled={busy} onChange={e => setValue(e.target.value)}
    onBlur={() => { if (value.trim() && value.trim() !== name) void act(`admin/teams/${id}`, "PUT", { name: value }); else setValue(name); }} />;
}

function People({ data, act, busy }: { data: WorkAdmin; act: Act; busy: boolean }) {
  const [removing, setRemoving] = useState("");
  return <section className="ds-card pw-people" aria-labelledby="h-people">
    <h2 id="h-people"><UserCog size={20} aria-hidden="true" /> {t("People")}</h2>
    <p className="ds-sub">{t("You see names, teams and when people joined. Never anyone's own numbers.")}</p>
    <div className="pw-table-wrap"><table className="pw-table">
      <thead><tr><th scope="col">{t("Name")}</th><th scope="col">{t("Team")}</th><th scope="col">{t("Joined")}</th><th scope="col">{t("Role")}</th><th scope="col"><span className="sr-only">{t("Actions")}</span></th></tr></thead>
      <tbody>{data.people.map(p => <tr key={p.id}>
        <th scope="row">{p.name}{p.me && <em className="pw-you">{t("you")}</em>}</th><td data-label={t("Team")}>{p.team ?? "—"}</td><td data-label={t("Joined")}>{date(p.joined_on + "T12:00:00")}</td>
        <td data-label={t("Role")}><select aria-label={t("Role of {name}", { name: p.name })} value={p.role} disabled={busy} onChange={e => act(`admin/people/${p.id}`, "PUT", { role: e.target.value })}>
          <option value="member">{t("Member")}</option><option value="admin">{t("Admin")}</option></select></td>
        <td className="pw-row-actions">{!p.me && (removing === p.id
          ? <span className="pw-actions"><button className="ds-btn ds-btn-primary" onClick={() => { setRemoving(""); void act(`admin/people/${p.id}`, "DELETE"); }} disabled={busy}>{t("Remove")}</button>
              <button className="ds-btn ds-btn-quiet" onClick={() => setRemoving("")}>{t("Cancel")}</button></span>
          : <button className="ds-btn ds-btn-quiet" onClick={() => setRemoving(p.id)} aria-label={t("Remove {name}", { name: p.name })}><Trash2 size={16} aria-hidden="true" /></button>)}</td>
      </tr>)}</tbody>
    </table></div>
  </section>;
}

function Close({ name, act, busy }: { name: string; act: Act; busy: boolean }) {
  const [asking, setAsking] = useState(false);
  const close = async () => { if (await act("admin", "DELETE")) location.assign("/work"); };
  return <section className="ds-card pw-close" aria-labelledby="h-close">
    <h2 id="h-close">{t("Close the company")}</h2>
    <p className="ds-sub">{t("Everyone is removed from {company} and its teams and challenges are deleted. Each person's own records stay theirs.", { company: name })}</p>
    {asking ? <div className="pw-actions"><button className="ds-btn ds-btn-primary" onClick={close} disabled={busy}>{t("Yes, close it")}</button><button className="ds-btn ds-btn-quiet" onClick={() => setAsking(false)}>{t("Cancel")}</button></div>
      : <button className="ds-btn ds-btn-quiet" onClick={() => setAsking(true)}>{t("Close the company")}</button>}
  </section>;
}
