// One expert: who they are, what they've studied, what others said, and their free times. Booking shows the price, the
// cancellation rule and what (if anything) the member chooses to share before Razorpay opens.
import { t, msg } from "@/lib/i18n";
import { useEffect, useMemo, useState } from "react";
import { ArrowLeft, CalendarCheck, GraduationCap, Languages, MessageCircle, Quote } from "lucide-react";
import Link, { useSearch } from "@/lib/navigation";
import { useAccount } from "@/components/account-session";
import { ExpertAvatar, KindChip, Rating, Verified } from "@/components/expert-bits";
import { rupees, dateText } from "@/lib/billing";
import { bookSession, chatHref, dayKey, dayText, expertsRequest, LANGUAGE_NAMES, SPECIALTIES, timeText, whenText, type Booking, type ExpertPage, type Share } from "@/lib/experts";

export const metadata = { title: msg("TrackCal — Expert") };
const SHARES: [keyof Share, string, string][] = [
  ["diary", msg("Food diary totals"), msg("Calories each day against your target. Never your meals, photos or notes.")],
  ["workouts", msg("Workouts"), msg("How many and how long, each day.")],
  ["weight", msg("Weight"), msg("Your latest weight and the change.")]];

export default function Page() {
  const { ready, user } = useAccount();
  const id = new URLSearchParams(useSearch()).get("id") || "";
  const [page, setPage] = useState<ExpertPage | null>(null), [error, setError] = useState(""), [notice, setNotice] = useState("");
  const [day, setDay] = useState(""), [slot, setSlot] = useState(""), [busy, setBusy] = useState(false), [done, setDone] = useState<Booking | null>(null);
  const [share, setShare] = useState<Share>({ diary: false, workouts: false, weight: false });
  function load() { expertsRequest<ExpertPage>(encodeURIComponent(id)).then(setPage).catch(e => setError(e instanceof Error ? e.message : t("Unavailable."))); }
  useEffect(() => { if (user && id) load(); }, [user, id]);   // eslint-disable-line react-hooks/exhaustive-deps
  const days = useMemo(() => {
    const out = new Map<string, ExpertPage["slots"]>();
    for (const s of page?.slots ?? []) out.set(dayKey(s.starts_at), [...(out.get(dayKey(s.starts_at)) ?? []), s]);
    return [...out.entries()];
  }, [page]);
  const today = day || days[0]?.[0] || "";
  const chosen = page?.slots.find(s => s.id === slot);

  async function book() {
    if (!chosen || busy) return;
    setBusy(true); setError(""); setNotice("");
    try {
      const booking = await bookSession(chosen.id, share);
      if (booking) setDone(booking); else { setNotice(t("Payment window closed. Nothing was charged and the time is free again.")); setSlot(""); load(); }
    } catch (e) { setError(e instanceof Error ? e.message : t("Booking failed. You haven't been charged.")); setSlot(""); load(); }
    finally { setBusy(false); }
  }

  if (ready && !user) return <main className="account-page experts-page"><section className="account-card"><p>{t("Sign in to book a session.")}</p><Link className="account-primary" href="/login">{t("Sign in")}</Link></section></main>;
  if (!page) return <main className="account-page experts-page"><Link className="experts-back" href="/experts"><ArrowLeft size={16} aria-hidden="true" />{t("All experts")}</Link>
    {error ? <p role="alert" className="account-error">{error}</p> : <div className="account-card expert-skeleton expert-skeleton-tall" aria-busy="true" />}</main>;
  const e = page.expert;
  if (done) return <main className="account-page experts-page">
    <section className="account-card expert-booked" role="status">
      <CalendarCheck size={40} aria-hidden="true" />
      <h1>{t("You're booked")}</h1>
      <p>{t("{when} with {name}.", { when: whenText(done.starts_at), name: e.name })}</p>
      {done.paid && <p className="push-note">{t("Paid {price}. Your invoice is in Me, Premium, Payments.", { price: rupees(done.price) })}</p>}
      <p className="push-note">{t("You can cancel for a full refund up to {n} hours before.", { n: page.cancel_hours })}</p>
      <div className="account-actions">
        <Link className="account-primary" href="/experts/sessions">{t("See my sessions")}</Link>
        {user && <Link className="account-secondary" href={chatHref(e.id, user.id)}><MessageCircle size={16} aria-hidden="true" />{t("Say hello")}</Link>}
      </div>
    </section></main>;

  return <main className="account-page experts-page expert-page">
    <Link className="experts-back" href="/experts"><ArrowLeft size={16} aria-hidden="true" />{t("All experts")}</Link>
    <section className={`account-card expert-profile expert-card-${e.kind}`}>
      <ExpertAvatar name={e.name} kind={e.kind} size="lg" />
      <div className="expert-profile-text">
        <h1>{e.name}</h1>
        <div className="expert-meta"><KindChip kind={e.kind} />{e.verified && <Verified />}<Rating rating={e.rating} reviews={e.reviews} /></div>
        <p className="expert-headline">{e.headline}</p>
        <p className="expert-sub">{[e.years ? t("{count} years' experience", { count: e.years }) : "", e.sessions ? t("{count} sessions on TrackCal", { count: e.sessions }) : ""].filter(Boolean).join(" · ")}</p>
      </div>
      {page.can_chat && user && <Link className="account-secondary expert-chat-link" href={chatHref(e.id, user.id)}><MessageCircle size={16} aria-hidden="true" />{t("Message")}</Link>}
    </section>
    <div className="expert-columns">
      <div className="expert-about">
        <section className="account-card"><h2>{t("About")}</h2><p className="expert-bio">{e.bio}</p>
          {e.specialties.length > 0 && <ul className="expert-tags">{e.specialties.map(s => <li key={s}>{t(SPECIALTIES[s] ?? s)}</li>)}</ul>}
          <p className="expert-line"><Languages size={16} aria-hidden="true" />{e.languages.map(c => LANGUAGE_NAMES[c] ?? c).join(" · ")}</p>
        </section>
        <section className="account-card"><h2>{t("Qualifications")}</h2><p className="expert-line"><GraduationCap size={18} aria-hidden="true" />{e.credentials}</p>
          {e.registration_checked && <p className="push-note">{e.since ? t("Their registration number was checked by TrackCal on {date}.", { date: dateText(e.since) }) : t("Their registration number was checked by TrackCal.")}</p>}</section>
        <section className="account-card"><h2>{t("What people said")}</h2>
          {page.reviews.length === 0 ? <p className="push-note">{t("No reviews yet.")}</p> : <ul className="expert-reviews">{page.reviews.map(r => <li key={r.id}>
            <Rating rating={r.rating} reviews={1} />{r.text && <p><Quote size={14} aria-hidden="true" />{r.text}</p>}
            <small>{[r.by, dateText(r.at)].filter(Boolean).join(" · ")}</small></li>)}</ul>}</section>
      </div>
      <section className="account-card expert-book" aria-labelledby="book-title">
        <h2 id="book-title">{t("Book a session")}</h2>
        <p className="expert-price-line"><strong className="expert-price">{e.price ? rupees(e.price) : t("Free")}</strong> · {t("{n} min video call", { n: e.session_minutes })}</p>
        {days.length === 0 ? <p className="push-note">{t("No free times right now. Message them, or check back soon.")}</p> : <>
          <div className="expert-days" role="tablist" aria-label={t("Day")}>{days.map(([key, list]) => <button key={key} role="tab" aria-selected={today === key}
            onClick={() => { setDay(key); setSlot(""); }}><span>{dayText(list[0].starts_at)}</span><small>{t("{count} times", { count: list.length })}</small></button>)}</div>
          <div className="expert-times" role="radiogroup" aria-label={t("Time")}>{(days.find(([key]) => key === today)?.[1] ?? []).map(s =>
            <button key={s.id} role="radio" aria-checked={slot === s.id} onClick={() => setSlot(s.id)}>{timeText(s.starts_at)}</button>)}</div>
          <p className="push-note">{t("Times are in your time zone.")}</p>
        </>}
        {chosen && <div className="expert-confirm">
          <h3>{whenText(chosen.starts_at)}</h3>
          <fieldset><legend>{t("Share with {name} (optional)", { name: e.name })}</legend>
            {SHARES.map(([key, label, hint]) => <label key={key} className="expert-share"><input type="checkbox" checked={share[key]} onChange={ev => setShare({ ...share, [key]: ev.target.checked })} />
              <span><strong>{t(label)}</strong><small>{t(hint)}</small></span></label>)}
            <p className="push-note">{t("You can stop sharing at any time in Me.")}</p></fieldset>
          <ul className="expert-rules">
            {e.price > 0 && <li>{t("We hold this time for {n} minutes while you pay.", { n: page.hold_minutes })}</li>}
            <li>{e.price > 0 ? t("Cancel up to {n} hours before for a full refund. Later, the session is paid.", { n: page.cancel_hours }) : t("Cancel any time before it starts.")}</li>
            <li>{t("If the expert cancels or doesn't come, you get your money back.")}</li>
          </ul>
          <button className="account-primary expert-pay" disabled={busy} onClick={() => void book()}>
            {busy ? t("Booking…") : e.price ? t("Book and pay {price}", { price: rupees(e.price) }) : t("Book for free")}</button>
          {e.price > 0 && <p className="push-note">{t("Prices include GST. You get an invoice.")}</p>}
        </div>}
        <div className="wellness-feedback"><p role="status">{notice}</p>{error && <p role="alert" className="account-error">{error}</p>}</div>
      </section>
    </div>
  </main>;
}
