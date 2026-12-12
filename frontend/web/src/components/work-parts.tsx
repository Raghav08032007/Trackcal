// TrackCal at work (Phase 24): pieces shared by the work page and the company admin page: what a company can see, the
// join code shown once, and a team challenge with its standings.
import { useState } from "react";
import { date, number, t } from "@/lib/i18n";
import { Check, Copy, EyeOff, Medal, ShieldCheck } from "lucide-react";
import { METRIC, NEVER, SEES, type TeamChallenge } from "@/lib/partners";

export function Privacy({ min }: { min: number }) {
  return <section className="ds-card pw-privacy" aria-labelledby="h-privacy">
    <h2 id="h-privacy"><ShieldCheck size={20} aria-hidden="true" /> {t("What your company can see")}</h2>
    <div className="pw-columns">
      <div><h3>{t("It can see")}</h3><ul className="pw-yes">{SEES.map(s => <li key={s}><Check size={16} aria-hidden="true" />{t(s)}</li>)}</ul></div>
      <div><h3>{t("It never sees")}</h3><ul className="pw-no">{NEVER.map(s => <li key={s}><EyeOff size={16} aria-hidden="true" />{t(s)}</li>)}</ul></div>
    </div>
    <p className="ds-sub">{t("Any group smaller than {n} people shows nothing at all, so no one can be picked out.", { n: min })}</p>
  </section>;
}

export function CodeShare({ code }: { code: string }) {
  const [copied, setCopied] = useState(false);
  return <section className="ds-card pw-share" role="status">
    <h2>{t("Share this code with your staff")}</h2>
    <p className="ds-sub">{t("It is shown only now. You can make a new one at any time, and the old one stops working.")}</p>
    <div className="pw-code pw-code-big"><code>{code}</code>
      <button className="ds-btn ds-btn-quiet" onClick={() => { void navigator.clipboard?.writeText(code).then(() => setCopied(true)).catch(() => undefined); }}>
        {copied ? <Check size={16} aria-hidden="true" /> : <Copy size={16} aria-hidden="true" />}{copied ? t("Copied") : t("Copy")}</button></div>
  </section>;
}

export function ChallengeCard({ c, min }: { c: TeamChallenge; min: number }) {
  const top = Math.max(1, ...c.standings.map(s => s.average)), m = METRIC[c.metric];
  const phase = { upcoming: t("Starts {day}", { day: date(c.starts_on + "T12:00:00") }), running: t("Until {day}", { day: date(c.ends_on + "T12:00:00") }), ended: t("Finished"), cancelled: t("Cancelled") }[c.phase];
  return <article className="ds-card pw-challenge">
    <header><h3>{c.title}</h3><span className="pw-chip">{phase}</span></header>
    <p className="ds-sub">{t("{metric}, average per person in each team.", { metric: t(m.name) })}</p>
    {c.standings.length === 0 ? <p className="ds-sub">{t("No team has {n} or more people yet, so there are no standings.", { n: min })}</p>
      : <ol className="pw-standings">{c.standings.map(s => <li key={s.team_id} className={s.mine ? "pw-mine" : undefined}>
          <span className="pw-rank">{s.rank <= 3 ? <Medal size={18} aria-label={t("Place {n}", { n: s.rank })} className={`pw-medal-${s.rank}`} /> : number(s.rank)}</span>
          <span className="pw-team">{s.team}{s.mine && <em>{t("your team")}</em>}</span>
          <span className="pw-bar" aria-hidden="true"><span style={{ width: `${(100 * s.average) / top}%` }} /></span>
          <strong>{number(s.average)} <small>{t(m.unit)}</small></strong></li>)}</ol>}
    {c.hidden_teams > 0 && <p className="pw-small">{t("Teams not shown (fewer than {n} people): {count}", { n: min, count: c.hidden_teams })}</p>}
    {c.mine !== null && <p className="pw-yours">{t("Your part: {n} {unit}. Only you see this.", { n: number(c.mine), unit: t(m.unit) })}</p>}
  </article>;
}
