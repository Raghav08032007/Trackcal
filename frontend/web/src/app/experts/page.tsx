// Find a real coach, dietitian or yoga teacher (flag experts). Every profile here was checked by an operator; the price
// is per session, shown before anything else, with no subscription.
import { t, msg } from "@/lib/i18n";
import { useEffect, useState } from "react";
import { CalendarClock, Clock, Languages, MessagesSquare, ShieldCheck, Sparkles } from "lucide-react";
import Link from "@/lib/navigation";
import { useAccount } from "@/components/account-session";
import { ExpertAvatar, KindChip, Rating, Verified } from "@/components/expert-bits";
import { rupees } from "@/lib/billing";
import { expertsRequest, KIND_PLURAL, KINDS, LANGUAGE_NAMES, SPECIALTIES, whenText, type ExpertCard, type Kind, type Thread } from "@/lib/experts";

export const metadata = { title: msg("TrackCal — Coaches and dietitians") };

export default function Page() {
  const { ready, user } = useAccount();
  const [experts, setExperts] = useState<ExpertCard[] | null>(null), [error, setError] = useState("");
  const [kind, setKind] = useState<"" | Kind>(""), [specialty, setSpecialty] = useState(""), [language, setLanguage] = useState("");
  const [unread, setUnread] = useState(0);
  useEffect(() => {
    if (!user) return;
    const query = new URLSearchParams(Object.entries({ kind, specialty, language }).filter(([, v]) => v)).toString();
    setError("");
    expertsRequest<{ experts: ExpertCard[] }>(query ? "?" + query : "").then(v => setExperts(v.experts)).catch(e => setError(e instanceof Error ? e.message : t("Unavailable.")));
  }, [user, kind, specialty, language]);
  useEffect(() => { if (user) expertsRequest<{ threads: Thread[] }>("threads").then(v => setUnread(v.threads.reduce((n, th) => n + th.unread, 0))).catch(() => {}); }, [user]);

  const head = <div className="account-title experts-hero">
    <span className="eyebrow">{t("REAL PEOPLE, CHECKED")}</span>
    <h1>{t("Talk to a coach or dietitian")}</h1>
    <p>{t("One-to-one video sessions with experts whose qualifications we've checked. Pay per session, no subscription.")}</p>
    <ul className="experts-promises">
      <li><ShieldCheck size={18} aria-hidden="true" />{t("Qualifications checked")}</li>
      <li><CalendarClock size={18} aria-hidden="true" />{t("Free cancellation up to 24 hours before")}</li>
      <li><MessagesSquare size={18} aria-hidden="true" />{t("Chat with your expert")}</li>
    </ul>
  </div>;
  if (ready && !user) return <main className="account-page experts-page">{head}<section className="account-card"><p>{t("Sign in to see coaches and dietitians.")}</p><Link className="account-primary" href="/login">{t("Sign in")}</Link></section></main>;

  return <main className="account-page experts-page">
    {head}
    <nav className="experts-links" aria-label={t("Your sessions")}>
      <Link className="account-secondary" href="/experts/sessions">{t("My sessions")}{unread > 0 && <span className="experts-unread" aria-label={t("{n} unread", { n: unread })}>{unread}</span>}</Link>
      <Link className="account-secondary" href="/experts/studio"><Sparkles size={16} aria-hidden="true" />{t("Are you an expert? Join")}</Link>
    </nav>
    <div className="experts-filters">
      <div className="experts-chips" role="group" aria-label={t("Kind of expert")}>
        <button aria-pressed={kind === ""} onClick={() => setKind("")}>{t("All")}</button>
        {KINDS.map(k => <button key={k} aria-pressed={kind === k} onClick={() => setKind(k)}>{t(KIND_PLURAL[k])}</button>)}
      </div>
      <label>{t("Help with")}<select value={specialty} onChange={e => setSpecialty(e.target.value)}><option value="">{t("Anything")}</option>
        {Object.entries(SPECIALTIES).map(([key, label]) => <option key={key} value={key}>{t(label)}</option>)}</select></label>
      <label>{t("Speaks")}<select value={language} onChange={e => setLanguage(e.target.value)}><option value="">{t("Any language")}</option>
        {Object.entries(LANGUAGE_NAMES).map(([code, name]) => <option key={code} value={code}>{name}</option>)}</select></label>
    </div>
    {error && <p role="alert" className="account-error">{error}</p>}
    {experts === null && !error ? <div className="experts-grid" aria-busy="true">{[0, 1, 2].map(i => <div key={i} className="account-card expert-card expert-skeleton" />)}</div>
      : experts && experts.length === 0 ? <section className="account-card experts-empty"><h2>{t("No experts match yet")}</h2>
        <p>{kind || specialty || language ? t("Try fewer filters.") : t("We're checking the first coaches and dietitians now. Come back soon.")}</p></section>
      : <div className="experts-grid">{experts?.map((e, i) => <article key={e.id} className={`account-card expert-card expert-card-${e.kind}`} style={{ animationDelay: `${Math.min(i, 8) * 40}ms` }}>
        <div className="expert-card-head">
          <ExpertAvatar name={e.name} kind={e.kind} />
          <div><h2>{e.name}</h2><div className="expert-meta"><KindChip kind={e.kind} />{e.verified && <Verified />}</div></div>
        </div>
        <p className="expert-headline">{e.headline}</p>
        {e.specialties.length > 0 && <ul className="expert-tags">{e.specialties.slice(0, 3).map(s => <li key={s}>{t(SPECIALTIES[s] ?? s)}</li>)}</ul>}
        <dl className="expert-facts">
          <div><dt><Languages size={15} aria-hidden="true" /><span className="sr-only">{t("Speaks")}</span></dt><dd>{e.languages.map(c => LANGUAGE_NAMES[c] ?? c).join(" · ")}</dd></div>
          <div><dt><Clock size={15} aria-hidden="true" /><span className="sr-only">{t("Next free time")}</span></dt><dd>{e.next_slot ? whenText(e.next_slot) : t("No free times right now")}</dd></div>
        </dl>
        <div className="expert-card-foot">
          <div><strong className="expert-price">{e.price ? rupees(e.price) : t("Free")}</strong><span> · {t("{n} min", { n: e.session_minutes })}</span></div>
          <Rating rating={e.rating} reviews={e.reviews} />
        </div>
        <Link className="account-primary" href={`/expert?id=${encodeURIComponent(e.id)}`}>{t("See times")}</Link>
      </article>)}</div>}
    <p className="push-note experts-note">{t("Experts give advice on food, training and habits. They don't diagnose or treat illness: for that, see your doctor.")}</p>
  </main>;
}
