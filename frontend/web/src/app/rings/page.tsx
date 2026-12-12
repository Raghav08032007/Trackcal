// Rings (Phase 23): today's three rings in full, what each one counts, the daily goals, the ring streak with its freezes and
// rest days over the last five weeks, the person's club leagues, and the way into the monthly and yearly recap.
import { useState } from "react";
import { date, number, t, msg } from "@/lib/i18n";
import Link from "@/lib/navigation";
import { useAccount } from "@/components/account-session";
import { CalendarHeart, Flame, Minus, Plus, Snowflake, Trophy, Users } from "lucide-react";
import { Freezes, RestButton, RingLegend, RingStack, useRings } from "@/components/rings";
import { RINGS, STATUS_TEXT, ringsApi, weekdayDate, type Overview, type RingId } from "@/lib/rings";

export const metadata = { title: msg("TrackCal — Rings") };

const STEP: Record<RingId, number> = { eat: 1, move: 5, mind: 1 };

export default function Page() {
  const { ready, user } = useAccount();
  if (!ready) return <main className="account-loading">{t("Loading…")}</main>;
  if (!user) return <main className="account-page"><section className="account-card"><h1>{t("Rings")}</h1><p>{t("Sign in to see your rings. They fill from the meals, workouts and calm minutes you already log.")}</p><Link href="/login?next=/rings" className="account-primary">{t("Sign in")}</Link></section></main>;
  return <RingsPage />;
}

function RingsPage() {
  const { data, setData, error } = useRings();
  if (error && !data) return <main className="ds-page rings-page"><p role="alert" className="camera-alert">{error}</p></main>;
  if (!data) return <main className="ds-page rings-page"><div className="ds-skeleton rings-skeleton" aria-hidden="true" /></main>;
  const s = data.streak;
  return <main className="ds-page rings-page">
    <section className="ds-hero rings-hero"><span className="ds-hero-orbit" aria-hidden="true" />
      <div className="rings-hero-copy"><span className="eyebrow">{t("RINGS")}</span><h1>{t("Eat, move, breathe.")}</h1>
        <p>{t("Three rings fill from what you already log. Close two a day to keep your streak.")}</p>
        <dl className="rings-hero-stats">
          <div><dt>{t("Ring streak")}</dt><dd><Flame size={22} aria-hidden="true" />{number(s.current)}</dd></div>
          <div><dt>{t("Best")}</dt><dd>{number(s.best)}</dd></div>
          <div><dt>{t("Freezes")}</dt><dd><Freezes count={s.freezes} /></dd></div>
        </dl></div>
      <div className="rings-hero-art"><RingStack rings={data.rings} size={190} /></div>
    </section>

    <section className="ds-card rings-today" aria-labelledby="h-today">
      <h2 id="h-today">{t("Today")}</h2>
      <RingLegend rings={data.rings} />
      <ul className="rings-what">{RINGS.map(r => <li key={r.id} style={{ ["--ring" as string]: r.colour }}><strong>{t(r.name)}</strong> {t(r.what)}</li>)}</ul>
      {data.kcal_today > 0 && <p className="ds-sub">{t("Food logged today: {kcal} kcal.", { kcal: number(data.kcal_today) })}</p>}
    </section>

    <Goals data={data} onSaved={setData} />

    <section className="ds-card rings-streak-card" aria-labelledby="h-streak">
      <h2 id="h-streak"><Flame size={20} aria-hidden="true" /> {t("Your streak")}</h2>
      <p className="ds-sub">{data.rule}</p>
      <div className="rings-streak-facts">
        <span><Snowflake size={16} aria-hidden="true" /> {s.next_freeze_in === null ? t("You hold the most freezes you can.") : t("Days to the next freeze: {n}", { n: s.next_freeze_in })}</span>
        {data.rest.weekdays.length > 0 && <span>{t("Planned rest days: {days}", { days: data.rest.weekdays.map(d => date(weekdayDate(d), { weekday: "long" })).join(", ") })}</span>}
        <RestButton data={data} onChange={setData} />
      </div>
      <StreakCalendar history={s.history} />
    </section>

    <section className="ds-card rings-more" aria-labelledby="h-more">
      <h2 id="h-more" className="sr-only">{t("More")}</h2>
      <Link href="/recap" className="rings-tile rings-tile-recap"><CalendarHeart size={26} aria-hidden="true" /><span><strong>{t("Your recap")}</strong><span>{t("Your month and your year in rings, meals and minutes, ready to share.")}</span></span></Link>
      <div className="rings-tile rings-tile-league"><Trophy size={26} aria-hidden="true" /><span><strong>{t("Weekly league")}</strong>
        <span>{data.leagues.length ? t("Club leagues you're in: {n}", { n: data.leagues.length }) : t("Join a club and its weekly league to compare ring points with friends.")}</span>
        {data.leagues.length > 0 && <span className="rings-league-links">{data.leagues.map(l => <Link key={l.slug} href={`/c/${l.slug}#league`}>{l.name}</Link>)}</span>}
        <Link href="/communities" className="rings-league-find"><Users size={15} aria-hidden="true" />{t("Find a club")}</Link></span></div>
    </section>
  </main>;
}

function Goals({ data, onSaved }: { data: Overview; onSaved: (o: Overview) => void }) {
  const [goals, setGoals] = useState(data.goals), [busy, setBusy] = useState(false), [note, setNote] = useState("");
  const changed = RINGS.some(r => goals[r.id] !== data.goals[r.id]);
  const bump = (id: RingId, by: number) => { const [lo, hi] = data.limits[id]; setGoals(g => ({ ...g, [id]: Math.min(hi, Math.max(lo, g[id] + by)) })); setNote(""); };
  const save = async () => { setBusy(true); try { onSaved(await ringsApi<Overview>("settings", "PUT", goals)); setNote(t("Saved.")); } catch (e) { setNote(e instanceof Error ? e.message : String(e)); } finally { setBusy(false); } };
  return <section className="ds-card rings-goals" aria-labelledby="h-goals">
    <h2 id="h-goals">{t("Daily goals")}</h2>
    <p className="ds-sub">{t("Pick goals you can reach on an ordinary day. You can change them whenever you like.")}</p>
    <div className="rings-goal-grid">{RINGS.map(r => {
      const [lo, hi] = data.limits[r.id];
      return <div key={r.id} className="rings-goal" style={{ ["--ring" as string]: r.colour }}>
        <span className="rings-goal-name" id={`goal-${r.id}`}>{t(r.name)}</span>
        <div className="rings-stepper" role="group" aria-labelledby={`goal-${r.id}`}>
          <button type="button" aria-label={t("Less")} disabled={goals[r.id] <= lo} onClick={() => bump(r.id, -STEP[r.id])}><Minus size={18} aria-hidden="true" /></button>
          <output aria-live="polite"><strong>{number(goals[r.id])}</strong> {t(r.unit)}</output>
          <button type="button" aria-label={t("More")} disabled={goals[r.id] >= hi} onClick={() => bump(r.id, STEP[r.id])}><Plus size={18} aria-hidden="true" /></button>
        </div>
      </div>;
    })}</div>
    <div className="rings-goal-actions"><button type="button" className="ds-btn ds-btn-primary" disabled={!changed || busy} onClick={() => void save()}>{busy ? t("Saving…") : t("Save goals")}</button>
      {note && <span role="status" className="ds-sub">{note}</span>}</div>
  </section>;
}

function StreakCalendar({ history }: { history: Overview["streak"]["history"] }) {
  if (!history.length) return <p className="ds-sub">{t("Log a meal, a workout or a check-in to start your streak.")}</p>;
  const first = new Date(history[0].day + "T12:00:00Z"), pad = (first.getUTCDay() + 6) % 7;   // Monday first
  return <div className="rings-calendar-wrap">
    <div className="rings-calendar" role="list" aria-label={t("The last 5 weeks")}>
      {Array.from({ length: pad }, (_, i) => <span key={`p${i}`} className="rings-cal-pad" aria-hidden="true" />)}
      {history.map(h => <span key={h.day} role="listitem" className="rings-cal-day" data-status={h.status} title={`${date(h.day + "T12:00:00Z", { day: "numeric", month: "short" })}: ${t(STATUS_TEXT[h.status])}`}>
        <span aria-hidden="true">{h.status === "frozen" ? <Snowflake size={13} /> : Number(h.day.slice(8))}</span>
        <span className="sr-only">{date(h.day + "T12:00:00Z", { day: "numeric", month: "long" })}: {t(STATUS_TEXT[h.status])}</span>
      </span>)}
    </div>
    <ul className="rings-cal-key">{(["counted", "rest", "frozen", "missed", "today"] as const).map(k => <li key={k}><span className="rings-cal-day" data-status={k} aria-hidden="true" />{t(STATUS_TEXT[k])}</li>)}</ul>
  </div>;
}
