// What a partner sees (Phase 21): for each person who shares with you, only the parts they chose (when the next period is
// due, the fertile window, the cycle phase, today's mood). Never symptoms, notes, tests or pregnancy details.
import { date, t, msg } from "@/lib/i18n";
import { useCallback, useEffect, useState } from "react";
import Link from "@/lib/navigation";
import { useAccount } from "@/components/account-session";
import { CalendarHeart, HeartHandshake } from "lucide-react";
import { MOOD_TEXT, PHASE_TEXT, addDays, cycleApi, parseDay, type PartnerView, type Share } from "@/lib/cycle";

export const metadata = { title: msg("TrackCal — Partner's cycle") };

const shortDay = (day: string) => date(parseDay(day), { day: "numeric", month: "short" });

export default function Page() {
  const { ready, user } = useAccount();
  if (!ready) return <main className="account-loading">{t("Loading…")}</main>;
  if (!user) return <main className="account-page"><section className="account-card"><h1>{t("Partner's cycle")}</h1><Link className="account-primary" href="/login?next=/cycle/partner">{t("Sign in")}</Link></section></main>;
  return <Partners />;
}

function Partners() {
  const [views, setViews] = useState<(PartnerView & { id: string })[] | null>(null), [problem, setProblem] = useState("");
  const [entered, setEntered] = useState(""), [busy, setBusy] = useState(false);
  const load = useCallback(async () => {
    try {
      const { received } = await cycleApi<{ received: Share[] }>("shares");
      setViews(await Promise.all(received.map(async s => ({ id: s.id, ...await cycleApi<PartnerView>(`partner/${s.id}`) }))));
    } catch (e) { setProblem(e instanceof Error ? e.message : t("Something went wrong.")); }
  }, []);
  useEffect(() => { void load(); }, [load]);
  const stop = async (id: string) => {
    if (!window.confirm(t("Stop seeing this person's cycle?"))) return;
    try { await cycleApi(`shares/${id}`, "DELETE"); await load(); } catch (e) { setProblem(e instanceof Error ? e.message : t("Something went wrong.")); }
  };
  const accept = async () => {
    setBusy(true); setProblem("");
    try { await cycleApi("shares/accept", "POST", { code: entered }); setEntered(""); await load(); }
    catch (e) { setProblem(e instanceof Error ? e.message : t("Something went wrong.")); } finally { setBusy(false); }
  };
  return <main className="ds-page cyc-page">
    <section className="ds-hero cyc-hero is-partner"><span className="ds-hero-orbit" aria-hidden="true" /><span className="eyebrow"><HeartHandshake size={14} aria-hidden="true" /> {t("SHARED WITH YOU")}</span>
      <h1>{t("Your partner's cycle")}</h1><p>{t("Only what they chose to share. A kind word on a hard day goes a long way.")}</p></section>
    {problem && <p role="alert" className="camera-alert">{problem}</p>}
    {!views && !problem && <div className="ds-skeleton cyc-skeleton" aria-hidden="true" />}
    {views && !views.length && <p className="ds-card">{t("Nobody shares their cycle with you yet. Ask your partner to make a code in TrackCal → Cycle → Share with a partner, then enter it below.")}</p>}
    <div className="ds-grid">{views?.map(v => <article key={v.id} className="ds-card cyc-partner">
      <h2><CalendarHeart size={20} aria-hidden="true" />{v.name}</h2>
      {v.paused ? <p className="ds-sub">{t("Nothing to show right now.")}</p> : <dl>
        {v.shows.includes("period") && <div><dt>{t("Next period")}</dt><dd>{v.next_start ? t("{from} to {to}", { from: shortDay(addDays(v.next_start, -(v.spread ?? 2))), to: shortDay(addDays(v.next_start, v.spread ?? 2)) }) : t("Not known yet")}</dd></div>}
        {v.shows.includes("phase") && <div><dt>{t("Phase")}</dt><dd>{v.phase ? t("{phase}, day {day}", { phase: t(PHASE_TEXT[v.phase]), day: v.cycle_day ?? "" }) : t("Not known yet")}</dd></div>}
        {v.shows.includes("fertile") && <div><dt>{t("Fertile window")}</dt><dd>{v.fertile ? t("{from} to {to}", { from: shortDay(v.fertile[0]), to: shortDay(v.fertile[1]) }) : t("Not shown")}</dd></div>}
        {v.shows.includes("mood") && <div><dt>{t("Today's mood")}</dt><dd>{v.moods?.length ? v.moods.map(m => t(MOOD_TEXT[m] ?? m)).join(", ") : t("Not logged")}</dd></div>}
      </dl>}
      <button type="button" className="ds-btn ds-btn-quiet" onClick={() => void stop(v.id)}>{t("Stop seeing this")}</button>
    </article>)}</div>
    <form className="ds-card cyc-accept" onSubmit={e => { e.preventDefault(); void accept(); }}>
      <label className="onb-field">{t("Got a code from your partner?")}<input value={entered} onChange={e => setEntered(e.target.value.toUpperCase())} placeholder="CY-XXXX-XXXX" maxLength={20} autoComplete="off" /></label>
      <button type="submit" className="ds-btn ds-btn-primary" disabled={busy || entered.length < 6}>{t("Add")}</button></form>
    <p className="health-disclaimer">{t("These are estimates, not birth control.")}</p>
    <p><Link href="/cycle">{t("Back to Cycle")}</Link></p>
  </main>;
}
