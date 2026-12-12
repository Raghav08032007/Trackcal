// Rewards (Phase 24): points from verified steps, workouts and GPS, how they are counted, today so far, partner rewards to
// spend them on (always labelled, the same for everyone), partner links, the codes you got and the points history.
import { useCallback, useEffect, useState } from "react";
import { date, number, t, msg } from "@/lib/i18n";
import Link from "@/lib/navigation";
import { useAccount } from "@/components/account-session";
import { Check, Copy, Dumbbell, ExternalLink, Footprints, Gift, MapPin, ShieldCheck, Sparkles, Tag } from "lucide-react";
import { CATEGORY, PartnersError, rewardsApi, type Offer, type PointsLine, type Rewards } from "@/lib/partners";

export const metadata = { title: msg("TrackCal — Rewards") };

export default function Page() {
  const { ready, user } = useAccount();
  if (!ready) return <main className="account-loading">{t("Loading…")}</main>;
  if (!user) return <main className="account-page"><section className="account-card"><h1>{t("Rewards")}</h1><p>{t("Sign in to earn points from your steps, workouts and GPS walks and runs.")}</p><Link href="/login?next=/rewards" className="account-primary">{t("Sign in")}</Link></section></main>;
  return <RewardsPage />;
}

function RewardsPage() {
  const [data, setData] = useState<Rewards | null>(null), [error, setError] = useState(""), [off, setOff] = useState(false), [busy, setBusy] = useState(false);
  const load = useCallback(() => rewardsApi<Rewards>().then(setData).catch(e => { if (e instanceof PartnersError && e.status === 404) setOff(true); else setError(e instanceof Error ? e.message : String(e)); }), []);
  useEffect(() => { void load(); }, [load]);
  const toggle = async (on: boolean) => { setBusy(true); setError(""); try { setData(await rewardsApi<Rewards>("join", "POST", { on })); } catch (e) { setError(e instanceof Error ? e.message : String(e)); } finally { setBusy(false); } };

  if (off) return <main className="ds-page pw-page"><section className="ds-card"><h1>{t("Rewards")}</h1><p>{t("Rewards are not available yet.")}</p></section></main>;
  if (error && !data) return <main className="ds-page pw-page"><p role="alert" className="camera-alert">{error}</p></main>;
  if (!data) return <main className="ds-page pw-page"><div className="ds-skeleton pw-skeleton" aria-hidden="true" /></main>;
  const L = data.limits, today = data.today;
  return <main className="ds-page pw-page">
    <section className="ds-hero pw-hero"><span className="ds-hero-orbit" aria-hidden="true" />
      <div className="pw-hero-copy"><span className="eyebrow">{t("REWARDS")}</span><h1>{t("Move, earn, treat yourself.")}</h1>
        <p>{t("Points come from steps your phone counts, workouts you record and GPS walks, runs and rides. Nothing typed by hand counts.")}</p></div>
      <div className="pw-balance" aria-live="polite"><span className="pw-coin" aria-hidden="true"><Sparkles size={26} /></span>
        <strong>{number(data.balance)}</strong><span>{t("points")}</span></div>
    </section>

    {error && <p role="alert" className="camera-alert">{error}</p>}

    {!data.joined && <section className="ds-card pw-join" aria-labelledby="h-join">
      <h2 id="h-join"><Gift size={20} aria-hidden="true" /> {t("Turn on rewards")}</h2>
      <p>{t("Points count from the moment you turn rewards on. You can turn them off at any time and keep what you earned.")}</p>
      <button className="ds-btn ds-btn-primary" onClick={() => toggle(true)} disabled={busy}>{t("Turn on rewards")}</button>
    </section>}

    {today && <section className="ds-card pw-today" aria-labelledby="h-today">
      <h2 id="h-today">{t("Today so far")}</h2>
      <div className="pw-meter" role="progressbar" aria-valuemin={0} aria-valuemax={today.max} aria-valuenow={today.points} aria-label={t("Points today: {n} of {max}", { n: today.points, max: today.max })}>
        <span style={{ width: `${Math.min(100, (100 * today.points) / today.max)}%` }} /></div>
      <p className="pw-meter-label">{t("Points today: {n} of {max}", { n: number(today.points), max: number(today.max) })} · {t("Paid when the day ends.")}</p>
      <ul className="pw-parts">
        <li><Footprints size={18} aria-hidden="true" /><strong>{number(today.steps)}</strong><span>{t("phone steps")}</span><em>+{number(today.parts.steps)}</em></li>
        <li><Dumbbell size={18} aria-hidden="true" /><strong>{number(today.workouts)}</strong><span>{t("workouts")}</span><em>+{number(today.parts.workouts)}</em></li>
        <li><MapPin size={18} aria-hidden="true" /><strong>{number(today.km, { maximumFractionDigits: 1 })}</strong><span>{t("km by GPS")}</span><em>+{number(today.parts.km)}</em></li>
      </ul>
    </section>}

    <section className="ds-card pw-rules" aria-labelledby="h-rules">
      <h2 id="h-rules">{t("How points work")}</h2>
      <ol>
        <li>{t("1 point for every {n} steps your phone counts, up to {max} a day. Steps typed in by hand earn nothing.", { n: number(L.step_block), max: L.steps_max })}</li>
        <li>{t("{n} points for each workout of 10 minutes or more that you record, up to {max} a day.", { n: L.workout, max: L.workouts_max })}</li>
        <li>{t("1 point for each kilometre walked, run or ridden with GPS, up to {max} a day.", { max: L.km_max })}</li>
        <li>{t("Up to {max} points a day. A day is paid when it ends, and a late phone sync can still add to it for {days} days.", { max: L.day_max, days: L.top_up_days })}</li>
      </ol>
    </section>

    <section className="pw-offers" aria-labelledby="h-rewards">
      <h2 id="h-rewards"><Gift size={20} aria-hidden="true" /> {t("Spend your points")}</h2>
      {data.rewards.length === 0 ? <p className="ds-card ds-sub">{t("No partner rewards yet. Your points are kept until there are.")}</p>
        : <ul className="pw-grid">{data.rewards.map(o => <RewardCard key={o.id} offer={o} balance={data.balance} joined={data.joined} onDone={setData} data={data} />)}</ul>}
    </section>

    {data.links.length > 0 && <section className="pw-offers" aria-labelledby="h-links">
      <h2 id="h-links"><Tag size={20} aria-hidden="true" /> {t("Offers from partners")}</h2>
      <ul className="pw-grid">{data.links.map(o => <li key={o.id} className="ds-card pw-offer">
        <OfferHead offer={o} />
        <a className="ds-btn ds-btn-quiet" href={o.url ?? "#"} target="_blank" rel="sponsored noopener noreferrer">{t("Open the partner's page")} <ExternalLink size={16} aria-hidden="true" /></a>
      </li>)}</ul>
    </section>}

    {data.codes.length > 0 && <section className="ds-card pw-codes" aria-labelledby="h-codes">
      <h2 id="h-codes">{t("Your codes")}</h2>
      <ul>{data.codes.map(c => <li key={c.code}><div><strong>{c.title}</strong><span className="ds-sub">{c.partner} · {date(c.at, { day: "numeric", month: "short" })}</span></div><CodeBox code={c.code} sample={c.sample} /></li>)}</ul>
    </section>}

    {data.history.length > 0 && <section className="ds-card pw-history" aria-labelledby="h-history">
      <h2 id="h-history">{t("Points history")}</h2>
      <ul>{data.history.map(h => <li key={h.key}><span>{lineText(h)}</span><strong className={h.points < 0 ? "pw-minus" : "pw-plus"}>{h.points > 0 ? "+" : "−"}{number(Math.abs(h.points))}</strong></li>)}</ul>
    </section>}

    <section className="ds-card pw-promise"><ShieldCheck size={22} aria-hidden="true" />
      <p>{t("Partner offers are the same for everyone and only appear on this page. No health data picks them, and partners are never told who you are.")}</p></section>

    {data.joined && <p className="pw-off"><button className="ds-btn ds-btn-quiet" onClick={() => toggle(false)} disabled={busy}>{t("Turn off rewards")}</button>
      <span className="ds-sub">{t("You keep the points you have. New days stop counting.")}</span></p>}
  </main>;
}

function lineText(h: PointsLine) {
  if (h.kind === "day") return t("Points for {day}", { day: date(h.key.slice(4) + "T12:00:00", { weekday: "short", day: "numeric", month: "short" }) });
  if (h.kind === "challenge") return t("Sponsored challenge finished: {name}", { name: String(h.detail?.challenge ?? "") });
  if (h.kind === "redeem") return t("Spent on {name}", { name: String(h.detail?.offer ?? "") });
  return t("Points returned");
}

function OfferHead({ offer }: { offer: Offer }) {
  return <>
    <div className="pw-tags"><span className="pw-label">{t("Partner offer")}</span><span className="pw-cat">{t(CATEGORY[offer.category])}</span>
      {offer.sample && <span className="pw-sample" title={t("Sample offer: no partner has signed up for it yet, so its code is for testing only.")}>{t("Sample")}</span>}</div>
    <h3>{offer.title}</h3><p className="pw-partner">{offer.partner}</p>
    {offer.body && <p className="ds-sub">{offer.body}</p>}
    {(offer.regions || offer.ends_on) && <p className="pw-small">{[offer.regions && t("Where: {places}", { places: offer.regions }), offer.ends_on && t("Until {day}", { day: date(offer.ends_on + "T12:00:00", { day: "numeric", month: "short" }) })].filter(Boolean).join(" · ")}</p>}
  </>;
}

function RewardCard({ offer, balance, joined, onDone, data }: { offer: Offer; balance: number; joined: boolean; onDone: (d: Rewards) => void; data: Rewards }) {
  const [asking, setAsking] = useState(false), [busy, setBusy] = useState(false), [note, setNote] = useState(""), [code, setCode] = useState<{ code: string; sample: boolean } | null>(null);
  const cost = offer.cost ?? 0, enough = balance >= cost, out = offer.left === 0;
  const redeem = async () => {
    setBusy(true); setNote("");
    try {
      const got = await rewardsApi<{ code: string; sample: boolean; balance: number }>(`offers/${offer.id}/redeem`, "POST");
      setCode({ code: got.code, sample: got.sample }); setAsking(false); onDone({ ...data, balance: got.balance }); void rewardsApi<Rewards>().then(onDone).catch(() => undefined);
    } catch (e) { setNote(e instanceof Error ? e.message : String(e)); } finally { setBusy(false); }
  };
  return <li className="ds-card pw-offer">
    <OfferHead offer={offer} />
    <div className="pw-cost"><Sparkles size={16} aria-hidden="true" /><strong>{t("{n} points", { n: number(cost) })}</strong>
      {offer.left !== null && <span className="pw-small">{out ? t("All taken") : t("Codes left: {n}", { n: number(offer.left) })}</span>}</div>
    {!enough && <div className="pw-meter pw-meter-small" aria-hidden="true"><span style={{ width: `${Math.min(100, (100 * balance) / Math.max(1, cost))}%` }} /></div>}
    {code ? <CodeBox code={code.code} sample={code.sample} />
      : asking ? <div className="pw-confirm" role="group" aria-label={t("Spend {n} points?", { n: number(cost) })}>
          <span>{t("Spend {n} points?", { n: number(cost) })}</span>
          <button className="ds-btn ds-btn-primary" onClick={redeem} disabled={busy}>{busy ? t("Getting your code…") : t("Yes, get the code")}</button>
          <button className="ds-btn ds-btn-quiet" onClick={() => setAsking(false)} disabled={busy}>{t("Cancel")}</button></div>
        : <button className="ds-btn ds-btn-primary" onClick={() => setAsking(true)} disabled={!joined || !enough || out}>
          {!joined ? t("Turn on rewards first") : out ? t("All taken") : enough ? t("Get this reward") : t("Points to go: {n}", { n: number(cost - balance) })}</button>}
    {note && <p role="alert" className="pw-note">{note}</p>}
  </li>;
}

function CodeBox({ code, sample }: { code: string; sample: boolean }) {
  const [copied, setCopied] = useState(false);
  const copy = async () => { try { await navigator.clipboard.writeText(code); setCopied(true); setTimeout(() => setCopied(false), 1800); } catch { /* the code stays on screen to copy by hand */ } };
  return <div className="pw-code"><code>{code}</code>
    <button className="ds-btn ds-btn-quiet" onClick={copy} aria-label={t("Copy the code")}>{copied ? <Check size={16} aria-hidden="true" /> : <Copy size={16} aria-hidden="true" />}{copied ? t("Copied") : t("Copy")}</button>
    {sample && <span className="pw-small">{t("Sample code, for testing only.")}</span>}</div>;
}
