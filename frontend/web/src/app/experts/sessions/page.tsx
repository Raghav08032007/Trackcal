// A member's sessions with experts, and an expert's sessions with members: join the call, message, add to a calendar,
// move, cancel (saying plainly whether money comes back), rate afterwards, or report that it didn't happen.
import { t, msg } from "@/lib/i18n";
import { useEffect, useState } from "react";
import { ArrowLeft, CalendarPlus, MessageCircle, Video } from "lucide-react";
import Link from "@/lib/navigation";
import { useAccount } from "@/components/account-session";
import { ExpertAvatar, StarPicker } from "@/components/expert-bits";
import { downloadCalendar } from "@/lib/calendar";
import { rupees } from "@/lib/billing";
import { chatHref, expertsRequest, timeText, whenText, type Booking, type ExpertPage, type Thread } from "@/lib/experts";

export const metadata = { title: msg("TrackCal — My sessions") };
type Panel = "" | "cancel" | "move" | "review" | "report";

function statusText(b: Booking) {
  if (b.status === "pending_payment") return t("Waiting for payment");
  if (b.status === "cancelled_late") return t("Cancelled late (paid)");
  if (b.status === "cancelled") return b.refunded ? t("Cancelled, {price} refunded", { price: rupees(b.refunded) }) : t("Cancelled");
  if (b.disputed) return t("Problem reported");
  return new Date(b.ends_at).getTime() < Date.now() ? t("Done") : t("Booked");
}

export default function Page() {
  const { ready, user } = useAccount();
  const [bookings, setBookings] = useState<Booking[] | null>(null), [threads, setThreads] = useState<Thread[]>([]), [cancelHours, setCancelHours] = useState(24);
  const [open, setOpen] = useState<{ id: string; panel: Panel }>({ id: "", panel: "" }), [busy, setBusy] = useState(false);
  const [notice, setNotice] = useState(""), [error, setError] = useState("");
  const [rating, setRating] = useState(0), [text, setText] = useState(""), [times, setTimes] = useState<ExpertPage["slots"]>([]);
  function load() {
    expertsRequest<{ bookings: Booking[]; cancel_hours: number }>("bookings").then(v => { setBookings(v.bookings); setCancelHours(v.cancel_hours); }).catch(e => setError(e instanceof Error ? e.message : t("Unavailable.")));
    expertsRequest<{ threads: Thread[] }>("threads").then(v => setThreads(v.threads)).catch(() => {});
  }
  useEffect(() => { if (user) load(); }, [user]);
  function show(id: string, panel: Panel) {
    setOpen(open.id === id && open.panel === panel ? { id: "", panel: "" } : { id, panel }); setRating(0); setText(""); setTimes([]); setError("");
    const b = bookings?.find(x => x.id === id);
    if (panel === "move" && b) expertsRequest<ExpertPage>(encodeURIComponent(b.expert.id)).then(p => setTimes(p.slots)).catch(e => setError(e instanceof Error ? e.message : t("Unavailable.")));
  }
  async function act(path: string, body: unknown, done: (r: { refunded?: number }) => string) {
    if (busy) return; setBusy(true); setError(""); setNotice("");
    try { const r = await expertsRequest<{ refunded?: number }>(path, body); setNotice(done(r)); setOpen({ id: "", panel: "" }); load(); }
    catch (e) { setError(e instanceof Error ? e.message : t("That didn't work. Please try again.")); } finally { setBusy(false); }
  }

  if (ready && !user) return <main className="account-page experts-page"><section className="account-card"><p>{t("Sign in to see your sessions.")}</p><Link className="account-primary" href="/login">{t("Sign in")}</Link></section></main>;
  const now = Date.now();
  const live = (bookings ?? []).filter(b => (b.status === "confirmed" || b.status === "pending_payment") && new Date(b.ends_at).getTime() > now)
    .sort((a, b) => a.starts_at.localeCompare(b.starts_at));   // soonest first; the server lists newest first, which suits "Earlier"
  const past = (bookings ?? []).filter(b => !live.includes(b));
  const card = (b: Booking) => {
    const who = b.hosting ? b.member!.name : b.expert.name;
    const panel = open.id === b.id ? open.panel : "";
    const minutes = Math.round((new Date(b.ends_at).getTime() - new Date(b.starts_at).getTime()) / 60000);
    return <article key={b.id} className={`account-card session-card session-${b.status}`}>
      <div className="session-head">
        <ExpertAvatar name={who} kind={b.hosting ? "coach" : b.expert.kind} size="sm" />
        <div><h3>{who}</h3><p>{whenText(b.starts_at)} – {timeText(b.ends_at)}</p></div>
        <span className={`session-status session-status-${b.disputed ? "disputed" : b.status}`}>{statusText(b)}</span>
      </div>
      {b.hosting && b.paid && b.earning !== undefined && <p className="push-note">{t("You earn {earning} of {price}.", { earning: rupees(b.earning), price: rupees(b.price) })}</p>}
      {!b.hosting && b.paid && <p className="push-note">{t("Paid {price}.", { price: rupees(b.price) })}</p>}
      <div className="account-actions">
        {b.meeting_link && b.status === "confirmed" && new Date(b.ends_at).getTime() > now && <a className="account-primary" href={b.meeting_link} target="_blank" rel="noopener noreferrer"><Video size={16} aria-hidden="true" />{t("Join the call")}</a>}
        {(b.status === "confirmed") && user && <Link className="account-secondary" href={chatHref(b.expert.id, b.hosting ? b.member!.id : user.id)}><MessageCircle size={16} aria-hidden="true" />{t("Message")}</Link>}
        {b.status === "confirmed" && new Date(b.starts_at).getTime() > now && <button className="account-secondary" onClick={() => downloadCalendar([{ id: b.id, title: t("Session with {name}", { name: who }), startsAt: b.starts_at, minutes, repeat: "once", enabled: true }])}>
          <CalendarPlus size={16} aria-hidden="true" />{t("Add to calendar")}</button>}
        {b.can_move && <button className="account-secondary" aria-expanded={panel === "move"} onClick={() => show(b.id, "move")}>{t("Move")}</button>}
        {(b.can_cancel || b.status === "pending_payment") && <button className="account-secondary" aria-expanded={panel === "cancel"} onClick={() => show(b.id, "cancel")}>{t("Cancel")}</button>}
        {b.can_review && <button className="account-secondary" aria-expanded={panel === "review"} onClick={() => show(b.id, "review")}>{t("Rate this session")}</button>}
        {b.can_report && <button className="account-secondary" aria-expanded={panel === "report"} onClick={() => show(b.id, "report")}>{t("Report a problem")}</button>}
      </div>
      {panel === "cancel" && <div className="session-panel">
        <p>{b.status === "pending_payment" ? t("Nothing has been paid; the time goes back to the expert.") : b.hosting ? t("{name} gets a full refund and is told.", { name: who })
          : b.refund_if_cancelled ? t("You get {price} back in full.", { price: rupees(b.price) }) : b.paid ? t("It's less than {n} hours before, so there's no refund.", { n: cancelHours }) : t("It's free, so nothing changes hands.")}</p>
        <button className="account-danger" disabled={busy} onClick={() => void act(`bookings/${b.id}/cancel`, {}, r => r.refunded ? t("Cancelled. {price} is on its way back; it takes 5 to 7 working days.", { price: rupees(r.refunded) }) : t("Cancelled."))}>{t("Yes, cancel")}</button>
      </div>}
      {panel === "move" && <div className="session-panel"><p>{t("Choose a new time with {name}. The price stays the same.", { name: who })}</p>
        {times.length === 0 ? <p className="push-note">{t("No other free times right now.")}</p> : <div className="expert-times">{times.slice(0, 24).map(s =>
          <button key={s.id} disabled={busy} onClick={() => void act(`bookings/${b.id}/move`, { slot_id: s.id }, () => t("Moved to {when}.", { when: whenText(s.starts_at) }))}>{whenText(s.starts_at)}</button>)}</div>}</div>}
      {panel === "review" && <form className="session-panel" onSubmit={ev => { ev.preventDefault(); if (rating) void act(`bookings/${b.id}/review`, { rating, text }, () => t("Thanks. Your rating helps others choose.")); }}>
        <StarPicker value={rating} onChange={setRating} />
        <label>{t("A few words (optional)")}<textarea maxLength={600} rows={3} value={text} onChange={ev => setText(ev.target.value)} /></label>
        <p className="push-note">{t("Your first name is shown with your review.")}</p>
        <button className="account-primary" disabled={busy || !rating}>{t("Send rating")}</button></form>}
      {panel === "report" && <form className="session-panel" onSubmit={ev => { ev.preventDefault(); void act(`bookings/${b.id}/report`, { reason: text }, () => t("Thanks. We'll look at it and email you; if the session didn't happen, you get your money back.")); }}>
        <label>{t("What happened?")}<textarea required minLength={5} maxLength={300} rows={3} value={text} onChange={ev => setText(ev.target.value)} /></label>
        <button className="account-primary" disabled={busy || text.trim().length < 5}>{t("Send report")}</button></form>}
    </article>;
  };

  return <main className="account-page experts-page">
    <Link className="experts-back" href="/experts"><ArrowLeft size={16} aria-hidden="true" />{t("Coaches and dietitians")}</Link>
    <div className="account-title"><span className="eyebrow">{t("EXPERTS")}</span><h1>{t("My sessions")}</h1></div>
    <div className="wellness-feedback"><p role="status">{notice}</p>{error && <p role="alert" className="account-error">{error}</p>}</div>
    {threads.length > 0 && <section className="account-card experts-inbox"><h2>{t("Messages")}</h2><ul>{threads.map(th => <li key={th.coach_id + th.client_id}>
      <Link href={chatHref(th.coach_id, th.client_id)}>
        <strong>{th.name}</strong><small>{th.role === "expert" ? t("Your expert") : t("Your client")}</small>
        <span className="experts-last">{th.last ? (th.last.mine ? t("You: {text}", { text: th.last.body }) : th.last.body) : t("No messages yet")}</span>
        {th.unread > 0 && <span className="experts-unread" aria-label={t("{n} unread", { n: th.unread })}>{th.unread}</span>}
      </Link></li>)}</ul></section>}
    <h2 className="experts-subhead">{t("Coming up")}</h2>
    {bookings === null ? <div className="account-card expert-skeleton" aria-busy="true" /> : live.length === 0
      ? <section className="account-card experts-empty"><p>{t("Nothing booked.")}</p><Link className="account-primary" href="/experts">{t("Find a coach or dietitian")}</Link></section>
      : live.map(card)}
    {past.length > 0 && <><h2 className="experts-subhead">{t("Earlier")}</h2>{past.map(card)}</>}
  </main>;
}
