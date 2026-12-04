// The operator's desk for experts: check applications (qualifications and registration number) and approve, reject
// with a reason, or pause; decide reported sessions (refund or dismiss); and record payouts sent by bank or UPI.
import { t, msg } from "@/lib/i18n";
import { useEffect, useState } from "react";
import { ArrowLeft } from "lucide-react";
import Link from "@/lib/navigation";
import { useAccount } from "@/components/account-session";
import { ExpertAvatar, KindChip } from "@/components/expert-bits";
import { dateText, rupees } from "@/lib/billing";
import { expertsRequest, LANGUAGE_NAMES, SPECIALTIES, whenText, type Kind } from "@/lib/experts";

export const metadata = { title: msg("TrackCal — Experts desk") };
type Application = { id: string; name: string; email: string | null; kind: Kind; headline: string; bio: string; credentials: string; registration: string | null; years: number;
  specialties: string[]; languages: string[]; price: number; status: string; review_note: string | null; applied_at: string };
type Dispute = { id: string; starts_at: string; expert: string; member: string; price: number; reason: string; at: string };
type Due = { coach_id: string; name: string; amount: number; sessions: number; upi: string | null };

export default function Page() {
  const { ready, user } = useAccount();
  const [status, setStatus] = useState("pending"), [apps, setApps] = useState<Application[] | null>(null), [disputes, setDisputes] = useState<Dispute[]>([]), [due, setDue] = useState<Due[]>([]);
  const [notes, setNotes] = useState<Record<string, string>>({}), [refs, setRefs] = useState<Record<string, string>>({});
  const [busy, setBusy] = useState(false), [notice, setNotice] = useState(""), [error, setError] = useState("");
  function load() {
    setError("");
    expertsRequest<{ applications: Application[] }>("admin/applications?status=" + status).then(v => setApps(v.applications)).catch(e => setError(e instanceof Error ? e.message : t("Unavailable.")));
    expertsRequest<{ disputes: Dispute[] }>("admin/disputes").then(v => setDisputes(v.disputes)).catch(() => {});
    expertsRequest<{ due: Due[] }>("admin/payouts").then(v => setDue(v.due)).catch(() => {});
  }
  useEffect(() => { if (user) load(); }, [user, status]);   // eslint-disable-line react-hooks/exhaustive-deps
  async function run(path: string, body: unknown, done: string) {
    if (busy) return; setBusy(true); setError(""); setNotice("");
    try { await expertsRequest(path, body); setNotice(done); load(); } catch (e) { setError(e instanceof Error ? e.message : t("That didn't work. Please try again.")); } finally { setBusy(false); }
  }
  if (ready && !user) return <main className="account-page experts-page"><section className="account-card"><p>{t("Sign in first.")}</p><Link className="account-primary" href="/login">{t("Sign in")}</Link></section></main>;

  return <main className="account-page experts-page admin-experts">
    <Link className="experts-back" href="/experts"><ArrowLeft size={16} aria-hidden="true" />{t("Coaches and dietitians")}</Link>
    <div className="account-title"><span className="eyebrow">{t("OPERATOR")}</span><h1>{t("Experts desk")}</h1>
      <p>{t("Check each qualification and registration number with the issuing body before approving.")}</p></div>
    <div className="wellness-feedback"><p role="status">{notice}</p>{error && <p role="alert" className="account-error">{error}</p>}</div>
    <section className="account-card"><h2>{t("Applications")}</h2>
      <div className="experts-chips" role="group" aria-label={t("Show")}>{[["pending", msg("Waiting")], ["approved", msg("Approved")], ["paused", msg("Paused")], ["rejected", msg("Not approved")]].map(([key, label]) =>
        <button key={key} aria-pressed={status === key} onClick={() => setStatus(key)}>{t(label)}</button>)}</div>
      {apps === null ? <p className="push-note">{t("Loading…")}</p> : apps.length === 0 ? <p className="push-note">{t("Nothing here.")}</p> : apps.map(a => <article key={a.id} className="admin-app">
        <div className="session-head"><ExpertAvatar name={a.name} kind={a.kind} size="sm" /><div><h3>{a.name}</h3><p>{a.email} · {t("applied {date}", { date: dateText(a.applied_at) })}</p></div><KindChip kind={a.kind} /></div>
        <p><strong>{a.headline}</strong></p><p className="expert-bio">{a.bio}</p>
        <dl className="admin-facts"><dt>{t("Qualifications")}</dt><dd>{a.credentials}</dd><dt>{t("Registration")}</dt><dd>{a.registration || t("None given")}</dd>
          <dt>{t("Experience")}</dt><dd>{t("{count} years", { count: a.years })}</dd><dt>{t("Price")}</dt><dd>{a.price ? rupees(a.price) : t("Free")}</dd>
          <dt>{t("Helps with")}</dt><dd>{a.specialties.map(s => t(SPECIALTIES[s] ?? s)).join(", ") || "—"}</dd><dt>{t("Speaks")}</dt><dd>{a.languages.map(c => LANGUAGE_NAMES[c] ?? c).join(", ")}</dd></dl>
        {a.review_note && <p className="studio-note">{a.review_note}</p>}
        <label>{t("Note to the applicant (required to reject)")}<input maxLength={300} value={notes[a.id] ?? ""} onChange={e => setNotes({ ...notes, [a.id]: e.target.value })} /></label>
        <div className="account-actions">
          {a.status !== "approved" && <button className="account-primary" disabled={busy} onClick={() => void run(`admin/applications/${a.id}`, { decision: "approve", note: notes[a.id] || null }, t("Approved: {name} is live.", { name: a.name }))}>{t("Approve")}</button>}
          {a.status === "approved" && <button className="account-secondary" disabled={busy} onClick={() => void run(`admin/applications/${a.id}`, { decision: "pause", note: notes[a.id] || null }, t("Paused."))}>{t("Pause")}</button>}
          {a.status !== "rejected" && <button className="account-secondary" disabled={busy || !(notes[a.id] ?? "").trim()} onClick={() => void run(`admin/applications/${a.id}`, { decision: "reject", note: notes[a.id] }, t("Sent back to {name}.", { name: a.name }))}>{t("Reject")}</button>}
        </div>
      </article>)}
    </section>
    <section className="account-card"><h2>{t("Reported sessions")}</h2>
      {disputes.length === 0 ? <p className="push-note">{t("Nothing reported.")}</p> : disputes.map(d => <article key={d.id} className="admin-app">
        <p><strong>{whenText(d.starts_at)}</strong> · {d.expert} → {d.member} · {rupees(d.price)}</p><p>“{d.reason}”</p><small>{t("Reported {date}", { date: dateText(d.at) })}</small>
        <div className="account-actions">
          <button className="account-primary" disabled={busy} onClick={() => void run(`admin/disputes/${d.id}`, { decision: "refund" }, t("Refunded {price}.", { price: rupees(d.price) }))}>{t("Refund the member")}</button>
          <button className="account-secondary" disabled={busy} onClick={() => void run(`admin/disputes/${d.id}`, { decision: "dismiss" }, t("Dismissed: the expert keeps the earning."))}>{t("Dismiss")}</button></div>
      </article>)}
    </section>
    <section className="account-card"><h2>{t("Payouts due")}</h2>
      {due.length === 0 ? <p className="push-note">{t("Nothing due.")}</p> : due.map(d => <article key={d.coach_id} className="admin-app">
        <p><strong>{d.name}</strong> · {rupees(d.amount)} · {t("{count} sessions", { count: d.sessions })}</p><p>{d.upi ? t("UPI: {upi}", { upi: d.upi }) : t("No UPI ID on file: ask the expert.")}</p>
        <form className="studio-row" onSubmit={ev => { ev.preventDefault(); void run("admin/payouts", { coach_id: d.coach_id, reference: refs[d.coach_id] }, t("Payout recorded.")); }}>
          <label>{t("Transfer reference")}<input required minLength={4} maxLength={80} value={refs[d.coach_id] ?? ""} onChange={e => setRefs({ ...refs, [d.coach_id]: e.target.value })} /></label>
          <button className="account-primary" disabled={busy}>{t("I've paid {price}", { price: rupees(d.amount) })}</button></form>
      </article>)}
    </section>
  </main>;
}
