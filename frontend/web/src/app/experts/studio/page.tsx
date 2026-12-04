// The expert's side: apply (an operator checks the qualifications), keep the profile up to date, publish free times,
// see sessions and earnings (the commission stated plainly), and the progress members chose to share.
import { t, msg } from "@/lib/i18n";
import { useEffect, useState } from "react";
import { ArrowLeft, CircleCheck, Clock3, PauseCircle, Wallet, XCircle } from "lucide-react";
import Link from "@/lib/navigation";
import { useAccount } from "@/components/account-session";
import { ExpertAvatar } from "@/components/expert-bits";
import { dateText, rupees } from "@/lib/billing";
import { expertsRequest, KIND_LABELS, KINDS, LANGUAGE_NAMES, SPECIALTIES, whenText, type Kind, type Mine, type MyProfile, type Slot } from "@/lib/experts";

export const metadata = { title: msg("TrackCal — For experts") };
type Earnings = { sessions: { id: string; starts_at: string; member: string; price: number; commission: number; earning: number; state: string }[];
  totals: { upcoming: number; held: number; due: number; paid_out: number }; commission_percent: number; dispute_hours: number;
  payouts: { id: string; amount: number; reference: string; sessions: number; at: string }[] };
type Client = { id: string; client_id: string; name: string; last_active: string | null; diary?: { days_logged: number; average_kcal: number | null; target_kcal: number | null };
  workouts?: { count: number; minutes: number }; weight?: { latest_kg: number | null; change_kg: number | null } };
type Form = Omit<MyProfile, "status" | "review_note" | "applied_at" | "price" | "registration" | "meeting_link" | "payout_upi"> & { rupees: string; registration: string; meeting_link: string; payout_upi: string };
const EMPTY: Form = { name: "", kind: "dietitian", headline: "", bio: "", specialties: [], languages: ["en"], years: 0, credentials: "", registration: "", rupees: "499",
  session_minutes: 45, meeting_link: "", payout_upi: "" };
const STATES: Record<string, string> = { upcoming: msg("Upcoming"), held: msg("Waiting {n} hours"), due: msg("Due to you"), paid_out: msg("Paid out"), refunded: msg("Refunded"),
  disputed: msg("Being checked"), cancelled: msg("Cancelled") };

function toForm(p: MyProfile): Form {
  return { name: p.name, kind: p.kind, headline: p.headline, bio: p.bio, specialties: p.specialties, languages: p.languages, years: p.years, credentials: p.credentials,
    registration: p.registration ?? "", rupees: String(p.price / 100), session_minutes: p.session_minutes, meeting_link: p.meeting_link ?? "", payout_upi: p.payout_upi ?? "" };
}

export default function Page() {
  const { ready, user } = useAccount();
  const [mine, setMine] = useState<Mine | null>(null), [form, setForm] = useState<Form>(EMPTY), [editing, setEditing] = useState(false);
  const [slots, setSlots] = useState<Slot[]>([]), [earnings, setEarnings] = useState<Earnings | null>(null), [clients, setClients] = useState<Client[]>([]);
  const [starts, setStarts] = useState(""), [busy, setBusy] = useState(false), [notice, setNotice] = useState(""), [error, setError] = useState("");
  function load() {
    expertsRequest<Mine>("me").then(v => { setMine(v); if (v.profile) setForm(toForm(v.profile)); if (v.can_publish) loadWork(); }).catch(e => setError(e instanceof Error ? e.message : t("Unavailable.")));
  }
  function loadWork() {
    if (!user) return;
    fetch(`/api/coaching/slots?coach_id=${encodeURIComponent(user.id)}`).then(r => r.json()).then(v => setSlots(v.slots ?? [])).catch(() => {});
    expertsRequest<Earnings>("earnings").then(setEarnings).catch(() => {});
    expertsRequest<{ clients: Client[] }>("clients").then(v => setClients(v.clients)).catch(() => {});
  }
  useEffect(() => { if (user) load(); }, [user]);   // eslint-disable-line react-hooks/exhaustive-deps
  async function run(task: () => Promise<unknown>, done: string) {
    if (busy) return; setBusy(true); setError(""); setNotice("");
    try { await task(); setNotice(done); } catch (e) { setError(e instanceof Error ? e.message : t("That didn't work. Please try again.")); } finally { setBusy(false); }
  }
  const set = <K extends keyof Form>(key: K, value: Form[K]) => setForm(f => ({ ...f, [key]: value }));
  const toggle = (key: "specialties" | "languages", value: string, limit: number) => set(key, form[key].includes(value) ? form[key].filter(v => v !== value) : form[key].length < limit ? [...form[key], value] : form[key]);
  const priceOk = form.rupees === "0" || (/^\d+$/.test(form.rupees) && Number(form.rupees) >= 99 && Number(form.rupees) <= 9999);
  async function save(ev: React.FormEvent) {
    ev.preventDefault();
    if (!priceOk) { setError(t("Set a price from ₹99 to ₹9,999, or 0 for free sessions.")); return; }
    const { rupees: price, ...rest } = form;
    await run(async () => {
      const v = await expertsRequest<Mine>("me", { ...rest, price: Number(price) * 100, registration: rest.registration || null, meeting_link: rest.meeting_link || null, payout_upi: rest.payout_upi || null }, "PUT");
      setMine(v); setEditing(false);
    }, mine?.profile ? t("Saved.") : t("Thanks! We'll check your qualifications and email you, usually within two working days."));
  }
  async function publish(ev: React.FormEvent) {
    ev.preventDefault();
    await run(async () => {
      const r = await fetch("/api/coaching/publish", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ starts_at: new Date(starts).toISOString(), minutes: mine?.profile?.session_minutes ?? 45 }) });
      const data = await r.json(); if (!r.ok) throw new Error(data.error || t("Please try again."));
      setStarts(""); loadWork();
    }, t("Time published."));
  }

  if (ready && !user) return <main className="account-page experts-page"><section className="account-card"><p>{t("Sign in to join as an expert.")}</p><Link className="account-primary" href="/login">{t("Sign in")}</Link></section></main>;
  const p = mine?.profile;
  const percent = mine?.commission_percent ?? 15;
  const statusCard = p && <section className={`account-card expert-status-card expert-status-${p.status}`} role="status">
    {p.status === "approved" ? <CircleCheck size={28} aria-hidden="true" /> : p.status === "rejected" ? <XCircle size={28} aria-hidden="true" /> : p.status === "paused" ? <PauseCircle size={28} aria-hidden="true" /> : <Clock3 size={28} aria-hidden="true" />}
    <div><h2>{p.status === "approved" ? t("You're live") : p.status === "rejected" ? t("Not approved yet") : p.status === "paused" ? t("Paused") : t("We're checking your profile")}</h2>
      <p>{p.status === "approved" ? t("Members can find you and book your free times.") : p.status === "rejected" ? t("Change what's asked below and send it again.")
        : p.status === "paused" ? t("You're hidden and take no new bookings. Sessions already booked stay.") : t("Applied on {date}. Usually within two working days.", { date: dateText(p.applied_at) })}</p>
      {p.review_note && <p className="studio-note"><strong>{t("From TrackCal:")}</strong> {p.review_note}</p>}</div>
    {(p.status === "approved" || p.status === "paused") && <button className="account-secondary" disabled={busy}
      onClick={() => void run(async () => setMine(await expertsRequest<Mine>("me/pause", { paused: p.status === "approved" })), p.status === "approved" ? t("Paused.") : t("You're live again."))}>
      {p.status === "approved" ? t("Pause new bookings") : t("Take bookings again")}</button>}
  </section>;

  const formCard = <form className="account-card studio-form" onSubmit={ev => void save(ev)}>
    <h2>{p ? t("Your profile") : t("Apply to join")}</h2>
    {!p && <p>{t("Coaches, dietitians and yoga teachers can offer paid one-to-one video sessions. We check every application by hand.")}</p>}
    <fieldset><legend>{t("I am a")}</legend><div className="experts-chips">{KINDS.map(k =>
      <button type="button" key={k} aria-pressed={form.kind === k} onClick={() => set("kind", k as Kind)}>{t(KIND_LABELS[k])}</button>)}</div></fieldset>
    <label>{t("Name shown to members")}<input required minLength={2} maxLength={60} value={form.name} onChange={e => set("name", e.target.value)} /></label>
    <label>{t("One line about how you help")}<input required minLength={10} maxLength={120} value={form.headline} onChange={e => set("headline", e.target.value)} placeholder={t("e.g. Indian home food for diabetes and PCOS")} /></label>
    <label>{t("About you")}<textarea required minLength={40} maxLength={2000} rows={5} value={form.bio} onChange={e => set("bio", e.target.value)} /></label>
    <fieldset><legend>{t("What you help with (up to 6)")}</legend><div className="experts-chips">{Object.entries(SPECIALTIES).map(([key, label]) =>
      <button type="button" key={key} aria-pressed={form.specialties.includes(key)} onClick={() => toggle("specialties", key, 6)}>{t(label)}</button>)}</div></fieldset>
    <fieldset><legend>{t("Languages you speak (up to 6)")}</legend><div className="experts-chips">{Object.entries(LANGUAGE_NAMES).map(([code, name]) =>
      <button type="button" key={code} aria-pressed={form.languages.includes(code)} onClick={() => toggle("languages", code, 6)}>{name}</button>)}</div></fieldset>
    <div className="studio-row">
      <label>{t("Years of experience")}<input type="number" min={0} max={60} value={form.years} onChange={e => set("years", Number(e.target.value))} /></label>
      <label>{t("Session length")}<select value={form.session_minutes} onChange={e => set("session_minutes", Number(e.target.value) as 30 | 45 | 60)}>
        {[30, 45, 60].map(n => <option key={n} value={n}>{t("{n} min", { n })}</option>)}</select></label>
      <label>{t("Price per session (₹)")}<input inputMode="numeric" value={form.rupees} aria-invalid={!priceOk} onChange={e => set("rupees", e.target.value.replace(/[^\d]/g, ""))} /></label>
    </div>
    <p className="push-note">{priceOk && Number(form.rupees) > 0 ? t("Members pay {price} (GST included). TrackCal keeps {percent}%; you earn {earning} a session.", {
      price: rupees(Number(form.rupees) * 100), percent, earning: rupees(Math.round(Number(form.rupees) * 100 * (100 - percent) / 100)) }) : t("₹99 to ₹9,999, or 0 for free sessions.")}</p>
    <label>{t("Qualifications")}<input required minLength={5} maxLength={300} value={form.credentials} onChange={e => set("credentials", e.target.value)} placeholder={t("e.g. MSc Nutrition; Registered Dietitian")} /></label>
    <label>{t("Registration or licence number (we check it)")}<input maxLength={80} value={form.registration} onChange={e => set("registration", e.target.value)} /></label>
    <label>{t("Your video call link")}<input type="url" maxLength={300} pattern="https://.*" value={form.meeting_link} onChange={e => set("meeting_link", e.target.value)} placeholder="https://" /></label>
    <p className="push-note">{t("Google Meet, Zoom or similar. Only members with a booked session see it.")}</p>
    <label>{t("UPI ID for your earnings")}<input maxLength={80} value={form.payout_upi} onChange={e => set("payout_upi", e.target.value.trim())} placeholder="name@bank" /></label>
    {p?.status === "approved" && <p className="push-note">{t("Changing your kind, qualifications or registration number sends your profile to be checked again.")}</p>}
    <div className="account-actions"><button className="account-primary" disabled={busy || !mine?.can_apply}>{busy ? t("Saving…") : p ? t("Save profile") : t("Send application")}</button>
      {p && <button type="button" className="account-secondary" onClick={() => { setEditing(false); setForm(toForm(p)); }}>{t("Close")}</button>}</div>
    {mine && !mine.can_apply && <p className="account-error">{t("Verify your email first, in Me, Account.")}</p>}
  </form>;

  return <main className="account-page experts-page studio-page">
    <Link className="experts-back" href="/experts"><ArrowLeft size={16} aria-hidden="true" />{t("Coaches and dietitians")}</Link>
    <div className="account-title"><span className="eyebrow">{t("FOR EXPERTS")}</span><h1>{t("Coach on TrackCal")}</h1>
      <p>{t("Set your price and your hours. TrackCal finds the members, takes the payment and keeps {percent}% of each paid session.", { percent })}</p></div>
    <div className="wellness-feedback"><p role="status">{notice}</p>{error && <p role="alert" className="account-error">{error}</p>}</div>
    {!mine ? <div className="account-card expert-skeleton" aria-busy="true" /> : <>
      {statusCard}
      {(!p || editing || p.status === "rejected") ? formCard : <section className="account-card expert-studio-preview">
        <ExpertAvatar name={p.name} kind={p.kind} />
        <div><h2>{p.name}</h2><p>{p.headline}</p><p className="push-note">{t(KIND_LABELS[p.kind])} · {p.price ? rupees(p.price) : t("Free")} · {t("{n} min", { n: p.session_minutes })}</p></div>
        <button className="account-secondary" onClick={() => setEditing(true)}>{t("Edit profile")}</button></section>}
      {mine.can_publish && <>
        <section className="account-card studio-times"><h2>{t("Your free times")}</h2>
          <form className="studio-row" onSubmit={ev => void publish(ev)}>
            <label>{t("Start")}<input type="datetime-local" required value={starts} onChange={e => setStarts(e.target.value)} /></label>
            <button className="account-primary" disabled={busy || !starts}>{t("Add time")}</button></form>
          {slots.length === 0 ? <p className="push-note">{t("No free times yet. Add a few so members can book you.")}</p> : <ul className="studio-slots">{slots.map(s => <li key={s.id}>
            <span>{whenText(s.starts_at)}</span>
            <button className="account-secondary" disabled={busy} aria-label={t("Remove {when}", { when: whenText(s.starts_at) })} onClick={() => void run(async () => {
              const r = await fetch("/api/coaching/unpublish", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ id: s.id }) });
              if (!r.ok) throw new Error((await r.json()).error || t("Please try again.")); setSlots(list => list.filter(x => x.id !== s.id)); }, t("Time removed."))}>{t("Remove")}</button></li>)}</ul>}
          <Link href="/experts/sessions">{t("See your booked sessions →")}</Link>
        </section>
        {earnings && <section className="account-card studio-earnings"><h2><Wallet size={20} aria-hidden="true" />{t("Earnings")}</h2>
          <div className="studio-totals">
            <div><small>{t("Due to you")}</small><strong>{rupees(earnings.totals.due)}</strong></div>
            <div><small>{t("Waiting")}</small><strong>{rupees(earnings.totals.held + earnings.totals.upcoming)}</strong></div>
            <div><small>{t("Paid out")}</small><strong>{rupees(earnings.totals.paid_out)}</strong></div>
          </div>
          <p className="push-note">{t("A session's earning is due {n} hours after it ends, in case a member reports a problem. TrackCal keeps {percent}%.", { n: earnings.dispute_hours, percent: earnings.commission_percent })}</p>
          {earnings.sessions.length > 0 && <div className="studio-table-wrap"><table className="studio-table"><thead><tr><th>{t("Session")}</th><th>{t("Price")}</th><th>{t("You earn")}</th><th>{t("State")}</th></tr></thead>
            <tbody>{earnings.sessions.map(s => <tr key={s.id}><td>{whenText(s.starts_at)}<small>{s.member}</small></td><td>{rupees(s.price)}</td><td>{rupees(s.earning)}</td>
              <td><span className={`session-status session-status-${s.state}`}>{t(STATES[s.state] ?? s.state, { n: earnings.dispute_hours })}</span></td></tr>)}</tbody></table></div>}
          {earnings.payouts.length > 0 && <><h3>{t("Payouts")}</h3><ul className="studio-slots">{earnings.payouts.map(o => <li key={o.id}><span>{dateText(o.at)} · {rupees(o.amount)}</span><small>{o.reference}</small></li>)}</ul></>}
        </section>}
        <section className="account-card"><h2>{t("What your members share")}</h2>
          {clients.length === 0 ? <p className="push-note">{t("Members can choose to share their food totals, workouts or weight when they book. Nothing is shared unless they choose.")}</p>
            : <ul className="studio-clients">{clients.map(c => <li key={c.id}><strong>{c.name}</strong>
              <span>{[c.diary ? t("{n} of 7 days logged", { n: c.diary.days_logged }) + (c.diary.average_kcal ? " · " + t("{n} kcal a day", { n: c.diary.average_kcal }) : "") : "",
                c.workouts ? t("{count} workouts, {m} min", { count: c.workouts.count, m: c.workouts.minutes }) : "",
                c.weight?.latest_kg ? t("{n} kg", { n: c.weight.latest_kg }) + (c.weight.change_kg ? ` (${c.weight.change_kg > 0 ? "+" : ""}${c.weight.change_kg})` : "") : ""].filter(Boolean).join(" · ") || t("Nothing logged this week")}</span></li>)}</ul>}
        </section>
      </>}
    </>}
  </main>;
}
