// Launch room (Phase 20), for TrackCal's team (site admins): is everything a launch needs in place (backups, a restore
// drill, errors, the closed beta, HTTPS, mail, 50 testers); what people rate the app; beta applications to invite; and
// crashes from browsers and the server, grouped, with no personal data.
import { date, number, t, msg } from "@/lib/i18n";
import { useCallback, useEffect, useState } from "react";
import Link from "@/lib/navigation";
import { AlertTriangle, Check, CheckCircle2, Copy, OctagonX, Star } from "lucide-react";
import { INTERESTS, launch } from "@/lib/launch";

export const metadata = { title: msg("TrackCal — Launch room") };

type Status = "pass" | "warn" | "block";
type Check = { key: string; status: Status; value: number | boolean | null };
type Room = { checks: Check[]; ready: boolean };
type Ratings = { days: number; count: number; later: number; average: number | null; spread: Record<string, number>; notes: { stars: number; comment: string; platform: string; at: string }[] };
type Application = { id: string; name: string; email: string; country: string; phone: string; interests: string[]; language: string; note: string | null;
  status: "waiting" | "invited" | "declined"; joined: boolean; at: string };
type Beta = { target: number; waiting: number; invited: number; joined: number; applications: Application[]; by_phone: Record<string, number> };
type ErrorRow = { id: string; source: "web" | "server"; kind: string; message: string; where: string; stack: string | null; release: string | null; count: number;
  first_seen: string; last_seen: string; resolved: boolean };
type Errors = { days: number; open: number; errors: ErrorRow[] };

const CHECK_NAME: Record<string, string> = { backup: msg("Database backup in the last day"), restore_drill: msg("Restore drill in the last month"),
  errors_last_day: msg("No new crashes in the last day"), closed_beta: msg("Closed beta on (invite codes)"), https_origin: msg("Public address uses HTTPS"),
  mail: msg("Email set up"), beta_testers: msg("Beta testers joined") };
const STATUS_ICON = { pass: CheckCircle2, warn: AlertTriangle, block: OctagonX };
const STATUS_TEXT: Record<Status, string> = { pass: msg("Ready"), warn: msg("Check"), block: msg("Blocks launch") };
const INTEREST = Object.fromEntries(INTERESTS);

function detail(c: Check, target: number) {
  const v = c.value;
  switch (c.key) {
    case "backup": return v === null ? t("None found") : t("{n} hours ago", { n: number(v as number) });
    case "restore_drill": return v === null ? t("Never run") : t("{n} days ago", { n: number(v as number) });
    case "errors_last_day": return t("{n} open", { n: number(v as number) });
    case "beta_testers": return t("{n} of {target}", { n: number(v as number), target: number(target) });
    default: return v ? t("Yes") : t("No");
  }
}

export default function LaunchRoom() {
  const [room, setRoom] = useState<Room | null>(null), [ratings, setRatings] = useState<Ratings | null>(null);
  const [beta, setBeta] = useState<Beta | null>(null), [errors, setErrors] = useState<Errors | null>(null);
  const [error, setError] = useState(""), [codes, setCodes] = useState<Record<string, string>>({}), [busy, setBusy] = useState("");
  const load = useCallback(() => {
    Promise.all([launch<Room>("room"), launch<Ratings>("ratings"), launch<Beta>("beta"), launch<Errors>("errors")])
      .then(([r, ra, b, e]) => { setRoom(r); setRatings(ra); setBeta(b); setErrors(e); setError(""); })
      .catch(e => setError(e instanceof Error ? t(e.message) : t("Unavailable.")));
  }, []);
  useEffect(load, [load]);

  async function decide(id: string, approve: boolean) {
    setBusy(id);
    try { const r = await launch<{ status: string; code?: string; emailed?: boolean }>(`beta/${id}`, "POST", { approve }); if (r.code && !r.emailed) setCodes(c => ({ ...c, [id]: r.code! })); load(); }
    catch (e) { setError(e instanceof Error ? t(e.message) : t("Unavailable.")); }
    finally { setBusy(""); }
  }
  async function resolve(id: string) {
    setBusy(id);
    try { await launch(`errors/${id}/resolve`, "POST", {}); load(); } catch (e) { setError(e instanceof Error ? t(e.message) : t("Unavailable.")); } finally { setBusy(""); }
  }

  if (error && !room) return <main className="ds-page launch-room"><h1>{t("Launch room")}</h1><p className="form-error" role="alert">{error}</p></main>;
  if (!room || !ratings || !beta || !errors) return <main className="ds-page launch-room" aria-busy="true"><h1>{t("Launch room")}</h1><p className="ds-sub">{t("Loading…")}</p></main>;
  const target = beta.target;
  const max = Math.max(1, ...Object.values(ratings.spread));

  return <main className="ds-page launch-room">
    <header className="launch-head"><div><span className="eyebrow">{t("TRACKCAL TEAM")}</span><h1>{t("Launch room")}</h1></div>
      <span className={`launch-ready ${room.ready ? "is-ready" : "is-blocked"}`}>{room.ready ? t("Ready to launch") : t("Not ready to launch")}</span></header>
    {error && <p className="form-error" role="alert">{error}</p>}

    <section className="ds-section" aria-labelledby="h-checks"><h2 id="h-checks">{t("Launch checks")}</h2>
      <ul className="launch-checks">{room.checks.map(c => { const Icon = STATUS_ICON[c.status]; return <li key={c.key} className={`ds-card is-${c.status}`}>
        <Icon size={20} aria-hidden="true" /><span><strong>{t(CHECK_NAME[c.key] ?? c.key)}</strong><small>{detail(c, target)}</small></span><em>{t(STATUS_TEXT[c.status])}</em></li>; })}</ul>
      <p className="ds-sub">{t("Backups run with scripts/backup_db.py every day; the restore drill loads one into a separate database each month.")} <Link href="/accuracy">{t("Accuracy from real use")}</Link> · <Link href="/how-accurate">{t("Public accuracy page")}</Link></p></section>

    <section className="ds-section" aria-labelledby="h-beta"><h2 id="h-beta">{t("Beta testers")}</h2>
      <div className="launch-progress ds-card"><p className="t-num"><strong>{number(beta.joined)}</strong> / {number(target)} {t("joined")} · {t("{n} invited", { n: number(beta.invited) })} · {t("{n} waiting", { n: number(beta.waiting) })}</p>
        <div className="launch-bar" role="progressbar" aria-valuemin={0} aria-valuemax={target} aria-valuenow={beta.joined} aria-label={t("Beta testers joined")}><span style={{ width: `${Math.min(100, beta.joined / target * 100)}%` }} /></div></div>
      {beta.applications.length === 0 ? <p className="ds-sub">{t("No applications yet. Share the page /beta.")}</p>
      : <ul className="launch-apps">{beta.applications.map(a => <li key={a.id} className={`ds-card is-${a.status}`}>
        <div className="launch-app-who"><strong>{a.name}</strong><small>{a.email} · {a.country} · {a.phone} · {a.language} · {date(a.at)}</small>
          {a.interests.length > 0 && <span className="launch-tags">{a.interests.map(i => <span key={i} className="ds-chip">{t(INTEREST[i] ?? i)}</span>)}</span>}
          {a.note && <p className="launch-note">{a.note}</p>}</div>
        <div className="launch-app-act">
          {a.status === "waiting" && <><button className="ds-btn ds-btn-primary" disabled={busy === a.id} onClick={() => decide(a.id, true)}>{t("Invite")}</button>
            <button className="ds-btn" disabled={busy === a.id} onClick={() => decide(a.id, false)}>{t("Decline")}</button></>}
          {a.status === "invited" && <span className={`launch-state ${a.joined ? "is-joined" : ""}`}>{a.joined ? <><Check size={14} aria-hidden="true" />{t("Joined")}</> : t("Invited")}</span>}
          {a.status === "declined" && <span className="launch-state">{t("Declined")}</span>}
          {codes[a.id] && <CopyCode code={codes[a.id]} />}
        </div></li>)}</ul>}</section>

    <section className="ds-section" aria-labelledby="h-ratings"><h2 id="h-ratings">{t("Ratings, last {n} days", { n: ratings.days })}</h2>
      <div className="launch-ratings ds-card"><p className="launch-avg t-num"><Star size={22} aria-hidden="true" /><strong>{ratings.average === null ? "—" : number(ratings.average, { maximumFractionDigits: 1 })}</strong>
        <span>{t("Ratings: {n} · Not now: {later}", { n: number(ratings.count), later: number(ratings.later) })}</span></p>
        <ol className="launch-spread">{[5, 4, 3, 2, 1].map(s => <li key={s}><span className="t-num">{s}★</span><span className="launch-spread-bar"><span style={{ width: `${(ratings.spread[s] ?? 0) / max * 100}%` }} /></span><span className="t-num">{number(ratings.spread[s] ?? 0)}</span></li>)}</ol></div>
      {ratings.notes.length > 0 && <ul className="launch-notes">{ratings.notes.map((n, i) => <li key={i} className="ds-card"><span className="t-num">{n.stars}★ · {n.platform} · {date(n.at)}</span><p>{n.comment}</p></li>)}</ul>}</section>

    <section className="ds-section" aria-labelledby="h-errors"><h2 id="h-errors">{t("Crashes, last {n} days", { n: errors.days })}</h2>
      <p className="ds-sub">{t("Grouped by kind and place. Emails, numbers and codes are removed before they are saved; server crashes keep only the code location.")}</p>
      {errors.errors.length === 0 ? <p className="ds-card launch-none"><CheckCircle2 size={18} aria-hidden="true" /> {t("No crashes reported.")}</p>
      : <ul className="launch-errors">{errors.errors.map(e => <li key={e.id} className={`ds-card ${e.resolved ? "is-resolved" : ""}`}>
        <div><strong>{e.kind}</strong> <span className="ds-chip">{e.source === "web" ? t("Browser") : t("Server")}</span> <span className="t-num">×{number(e.count)}</span>
          <p className="launch-msg">{e.message}</p><small>{e.where} · {t("last {when}", { when: date(e.last_seen) })}{e.release ? ` · ${e.release}` : ""}</small>
          {e.stack && <details><summary>{t("Stack")}</summary><pre>{e.stack}</pre></details>}</div>
        {e.resolved ? <span className="launch-state is-joined"><Check size={14} aria-hidden="true" />{t("Fixed")}</span>
          : <button className="ds-btn" disabled={busy === e.id} onClick={() => resolve(e.id)}>{t("Mark fixed")}</button>}</li>)}</ul>}</section>
  </main>;
}

function CopyCode({ code }: { code: string }) {
  const [copied, setCopied] = useState(false);
  return <p className="launch-code" role="status"><span>{t("Email is not set up. Send this code yourself:")}</span> <code>{code}</code>
    <button className="ds-btn" type="button" onClick={() => navigator.clipboard?.writeText(code).then(() => setCopied(true), () => {})}><Copy size={14} aria-hidden="true" />{copied ? t("Copied") : t("Copy")}</button></p>;
}
