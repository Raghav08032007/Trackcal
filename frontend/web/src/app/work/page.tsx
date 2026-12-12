// TrackCal at work (Phase 24): join your company with a code after reading exactly what it can see, or start a free pilot;
// once in, your team, the team challenges with standings by average per person, and your own part (only you see it).
import { useCallback, useEffect, useState } from "react";
import { date, t, msg } from "@/lib/i18n";
import Link from "@/lib/navigation";
import { useAccount } from "@/components/account-session";
import { Building2, Check, EyeOff, LogOut, Trophy, Users } from "lucide-react";
import { NEVER, PartnersError, PLANS, SEES, workApi, type Work } from "@/lib/partners";
import { ChallengeCard, CodeShare, Privacy } from "@/components/work-parts";

export const metadata = { title: msg("TrackCal — At work") };

export default function Page() {
  const { ready, user } = useAccount();
  if (!ready) return <main className="account-loading">{t("Loading…")}</main>;
  if (!user) return <main className="account-page"><section className="account-card"><h1>{t("TrackCal at work")}</h1><p>{t("Sign in to join your company's team challenges, or to start a free pilot.")}</p><Link href="/login?next=/work" className="account-primary">{t("Sign in")}</Link></section></main>;
  return <WorkPage />;
}

function WorkPage() {
  const [data, setData] = useState<Work | null>(null), [error, setError] = useState(""), [off, setOff] = useState(false);
  const load = useCallback(() => workApi<Work>().then(setData).catch(e => { if (e instanceof PartnersError && e.status === 404) setOff(true); else setError(e instanceof Error ? e.message : String(e)); }), []);
  useEffect(() => { void load(); }, [load]);
  if (off) return <main className="ds-page pw-page"><section className="ds-card"><h1>{t("TrackCal at work")}</h1><p>{t("TrackCal at work is not available yet.")}</p></section></main>;
  if (error && !data) return <main className="ds-page pw-page"><p role="alert" className="camera-alert">{error}</p></main>;
  if (!data) return <main className="ds-page pw-page"><div className="ds-skeleton pw-skeleton" aria-hidden="true" /></main>;
  return data.org ? <Member data={data} onChange={setData} /> : <Outside data={data} onChange={setData} />;
}

function Outside({ data, onChange }: { data: Work; onChange: (w: Work) => void }) {
  return <main className="ds-page pw-page">
    <section className="ds-hero pw-hero pw-hero-work"><span className="ds-hero-orbit" aria-hidden="true" />
      <div className="pw-hero-copy"><span className="eyebrow">{t("TRACKCAL AT WORK")}</span><h1>{t("Healthier teams, private people.")}</h1>
        <p>{t("Friendly team challenges for your workplace. Your company sees group averages, never your own numbers.")}</p></div>
      <div className="pw-hero-art" aria-hidden="true"><Users size={84} /></div>
    </section>
    <div className="pw-two">
      <JoinCard data={data} onChange={onChange} />
      <StartCard onChange={onChange} />
    </div>
    <section className="pw-plans" aria-labelledby="h-plans">
      <h2 id="h-plans">{t("Plans for companies")}</h2>
      <ul>{PLANS.map(p => <li key={p.id} className="ds-card"><h3>{t(p.name)}</h3><strong className="pw-price">{t(p.price)}</strong><p className="ds-sub">{t(p.text)}</p></li>)}</ul>
    </section>
    <Privacy min={data.min_group} />
  </main>;
}

function JoinCard({ data, onChange }: { data: Work; onChange: (w: Work) => void }) {
  const [code, setCode] = useState(""), [preview, setPreview] = useState<{ org: { name: string }; teams: { id: string; name: string }[] } | null>(null);
  const [team, setTeam] = useState(""), [agree, setAgree] = useState(false), [busy, setBusy] = useState(false), [note, setNote] = useState("");
  const look = async () => { setBusy(true); setNote(""); try { setPreview(await workApi("preview", "POST", { code })); } catch (e) { setNote(e instanceof Error ? e.message : String(e)); } finally { setBusy(false); } };
  const join = async () => { setBusy(true); setNote(""); try { onChange(await workApi<Work>("join", "POST", { code, team_id: team || null, consent: true })); } catch (e) { setNote(e instanceof Error ? e.message : String(e)); } finally { setBusy(false); } };
  return <section className="ds-card pw-join-work" aria-labelledby="h-join-work">
    <h2 id="h-join-work"><Users size={20} aria-hidden="true" /> {t("Join your company")}</h2>
    {!preview ? <form onSubmit={e => { e.preventDefault(); void look(); }}>
      <label className="pw-field">{t("Code from your company")}<input value={code} onChange={e => setCode(e.target.value.toUpperCase())} placeholder="ABCDE-FGHJK" autoComplete="off" maxLength={20} required minLength={6} /></label>
      <button className="ds-btn ds-btn-primary" disabled={busy || code.trim().length < 6}>{t("Continue")}</button>
    </form> : <div className="pw-consent">
      <p>{t("You're joining {company}.", { company: preview.org.name })}</p>
      {preview.teams.length > 0 && <label className="pw-field">{t("Your team")}<select value={team} onChange={e => setTeam(e.target.value)}>
        <option value="">{t("No team for now")}</option>{preview.teams.map(x => <option key={x.id} value={x.id}>{x.name}</option>)}</select></label>}
      <div className="pw-columns pw-columns-tight">
        <div><h3>{t("It can see")}</h3><ul className="pw-yes">{SEES.map(s => <li key={s}><Check size={16} aria-hidden="true" />{t(s)}</li>)}</ul></div>
        <div><h3>{t("It never sees")}</h3><ul className="pw-no">{NEVER.map(s => <li key={s}><EyeOff size={16} aria-hidden="true" />{t(s)}</li>)}</ul></div>
      </div>
      <label className="pw-check"><input type="checkbox" checked={agree} onChange={e => setAgree(e.target.checked)} />{t("I understand what my company can see, and I can leave at any time.")}</label>
      <div className="pw-actions"><button className="ds-btn ds-btn-primary" onClick={join} disabled={!agree || busy}>{t("Join")}</button>
        <button className="ds-btn ds-btn-quiet" onClick={() => { setPreview(null); setAgree(false); }}>{t("Back")}</button></div>
      <p className="ds-sub">{t("Any group smaller than {n} people shows nothing at all, so no one can be picked out.", { n: data.min_group })}</p>
    </div>}
    {note && <p role="alert" className="pw-note">{note}</p>}
  </section>;
}

function StartCard({ onChange }: { onChange: (w: Work) => void }) {
  const [name, setName] = useState(""), [teams, setTeams] = useState(t("Sales, Engineering, Support")), [busy, setBusy] = useState(false), [note, setNote] = useState("");
  const start = async () => {
    setBusy(true); setNote("");
    try {
      const zone = Intl.DateTimeFormat().resolvedOptions().timeZone || "UTC";
      onChange(await workApi<Work>("", "POST", { name, teams: teams.split(/[,\n،、]/).map(s => s.trim()).filter(Boolean).slice(0, 20), timezone: zone }));
    } catch (e) { setNote(e instanceof Error ? e.message : String(e)); } finally { setBusy(false); }
  };
  return <section className="ds-card pw-start" aria-labelledby="h-start">
    <h2 id="h-start"><Building2 size={20} aria-hidden="true" /> {t("Start a free pilot")}</h2>
    <p className="ds-sub">{t("30 days, up to 60 people. You get a code to share with your staff.")}</p>
    <form onSubmit={e => { e.preventDefault(); void start(); }}>
      <label className="pw-field">{t("Company name")}<input value={name} onChange={e => setName(e.target.value)} maxLength={80} minLength={2} required /></label>
      <label className="pw-field">{t("Teams, separated by commas")}<input value={teams} onChange={e => setTeams(e.target.value)} maxLength={800} required /></label>
      <button className="ds-btn ds-btn-primary" disabled={busy || name.trim().length < 2}>{t("Start the pilot")}</button>
    </form>
    {note && <p role="alert" className="pw-note">{note}</p>}
  </section>;
}

function Member({ data, onChange }: { data: Work; onChange: (w: Work) => void }) {
  const org = data.org!, me = data.me!, [busy, setBusy] = useState(false), [note, setNote] = useState(""), [leaving, setLeaving] = useState(false);
  const act = async (path: string, method: string, body?: unknown) => { setBusy(true); setNote(""); try { onChange({ ...(await workApi<Work>(path, method, body)), code: undefined }); } catch (e) { setNote(e instanceof Error ? e.message : String(e)); } finally { setBusy(false); } };
  return <main className="ds-page pw-page">
    <section className="ds-hero pw-hero pw-hero-work"><span className="ds-hero-orbit" aria-hidden="true" />
      <div className="pw-hero-copy"><span className="eyebrow">{t("TRACKCAL AT WORK")}</span><h1>{org.name}</h1>
        <p>{org.plan === "pilot" && org.pilot_ends_on ? t("Free pilot until {day}.", { day: date(org.pilot_ends_on + "T12:00:00", { day: "numeric", month: "long" }) }) : t("Team plan")}</p></div>
      <div className="pw-hero-art" aria-hidden="true"><Building2 size={84} /></div>
    </section>
    {data.code && <CodeShare code={data.code} />}
    {note && <p role="alert" className="camera-alert">{note}</p>}

    <section className="ds-card pw-myteam" aria-labelledby="h-team">
      <h2 id="h-team"><Users size={20} aria-hidden="true" /> {t("Your team")}</h2>
      <select aria-label={t("Your team")} value={me.team_id ?? ""} disabled={busy} onChange={e => act("team", "PUT", { team_id: e.target.value || null })}>
        <option value="">{t("No team for now")}</option>{(data.teams ?? []).map(x => <option key={x.id} value={x.id}>{x.name}</option>)}</select>
      {me.role === "admin" && <Link href="/work/admin" className="ds-btn ds-btn-primary">{t("Run the company")}</Link>}
    </section>

    <section className="pw-challenges" aria-labelledby="h-challenges">
      <h2 id="h-challenges"><Trophy size={20} aria-hidden="true" /> {t("Team challenges")}</h2>
      {(data.challenges ?? []).length === 0 ? <p className="ds-card ds-sub">{t("No team challenges yet. The people who run your company can start one.")}</p>
        : (data.challenges ?? []).map(c => <ChallengeCard key={c.id} c={c} min={data.min_group} />)}
    </section>

    <Privacy min={data.min_group} />
    <p className="pw-off">{leaving
      ? <><span>{t("Leave {company}? Your own records stay yours.", { company: org.name })}</span>
          <button className="ds-btn ds-btn-primary" onClick={() => act("membership", "DELETE")} disabled={busy}>{t("Leave the company")}</button>
          <button className="ds-btn ds-btn-quiet" onClick={() => setLeaving(false)}>{t("Cancel")}</button></>
      : <button className="ds-btn ds-btn-quiet" onClick={() => setLeaving(true)}><LogOut size={16} aria-hidden="true" /> {t("Leave the company")}</button>}</p>
  </main>;
}

