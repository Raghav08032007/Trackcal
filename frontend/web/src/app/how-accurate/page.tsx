// How accurate is TrackCal (Phase 20): our measured scores, in public. No sign-in. Each score says what was measured, on
// what, how (real, sample or simulated) and when, whether it meets our target, and its weak spots; then what we have not
// measured with real people yet, and live figures from real use once there are enough of them.
import { date, number, t, msg } from "@/lib/i18n";
import { useEffect, useState } from "react";
import Link from "@/lib/navigation";
import { CheckCircle2, CircleDashed, FlaskConical, Microscope, Users } from "lucide-react";
import { KIND_TEXT, NOT_YET, RECORD, launch, type Kind, type Live, type LiveArea } from "@/lib/launch";

export const metadata = { title: msg("TrackCal — How accurate is TrackCal?") };

const KIND_ICON: Record<Kind, typeof Users> = { real: Users, sample: Microscope, simulated: FlaskConical };
const pct = (share?: number) => share === undefined ? "—" : number(share, { style: "percent", maximumFractionDigits: 0 });

export default function HowAccurate() {
  const [live, setLive] = useState<Live | null>(null);
  useEffect(() => { launch<Live>("accuracy").then(setLive).catch(() => setLive(null)); }, []);
  const met = RECORD.filter(r => r.meets).length;
  return <main className="ds-page acc-page">
    <section className="ds-hero acc-hero"><span className="ds-hero-orbit" aria-hidden="true" /><span className="eyebrow">{t("OUR NUMBERS, IN PUBLIC")}</span>
      <h1>{t("How accurate is TrackCal?")}</h1>
      <p>{t("Every estimate in TrackCal is measured against a known answer. Here is what we measured, how, and where we still fall short.")}</p>
      <p className="acc-score t-num" aria-label={t("{met} of {n} meet our target", { met, n: RECORD.length })}><strong>{met}</strong>/{RECORD.length} <span>{t("meet our target")}</span></p></section>

    <section className="ds-section" aria-labelledby="h-record"><h2 id="h-record">{t("What we measured")}</h2>
      <div className="acc-grid">{RECORD.map((r, i) => { const Icon = KIND_ICON[r.kind]; return <article key={r.id} className={`ds-card acc-card ${r.meets ? "is-met" : "is-short"}`} style={{ animationDelay: `${Math.min(i, 8) * 50}ms` }}>
        <header><h3>{t(r.area)}</h3><span className={`acc-badge ${r.meets ? "is-met" : "is-short"}`}>{r.meets ? <CheckCircle2 size={14} aria-hidden="true" /> : <CircleDashed size={14} aria-hidden="true" />}{r.meets ? t("Meets our target") : t("Not there yet")}</span></header>
        <p className="acc-what">{t(r.what)}</p>
        <p className="acc-result t-num"><strong>{r.result}</strong><span>{t("target {target}", { target: t(r.target) })}</span></p>
        <dl className="acc-facts"><div><dt>{t("Tested on")}</dt><dd>{t(r.sample)}</dd></div>
          <div><dt>{t("Kind of test")}</dt><dd><Icon size={14} aria-hidden="true" /> {t(KIND_TEXT[r.kind])}</dd></div>
          <div><dt>{t("Measured")}</dt><dd>{date(r.date + "T12:00:00", { day: "numeric", month: "long", year: "numeric" })}</dd></div></dl>
        {r.weak && <p className="acc-weak"><strong>{t("Weak spots:")}</strong> {t(r.weak)}</p>}
      </article>; })}</div></section>

    <section className="ds-section" aria-labelledby="h-kinds"><h2 id="h-kinds">{t("How to read these")}</h2>
      <ul className="acc-kinds">
        <li><Users size={18} aria-hidden="true" /><span><strong>{t(KIND_TEXT.real)}</strong> {t("Openly licensed photos, real questions or real menus, checked against a known answer.")}</span></li>
        <li><Microscope size={18} aria-hidden="true" /><span><strong>{t(KIND_TEXT.sample)}</strong> {t("Documents laid out the way real ones are, with the true values written down first.")}</span></li>
        <li><FlaskConical size={18} aria-hidden="true" /><span><strong>{t(KIND_TEXT.simulated)}</strong> {t("A computer-made body, sensor or route whose true answer is known. Useful, but real people are the final judge.")}</span></li>
      </ul></section>

    <section className="ds-section" aria-labelledby="h-notyet"><h2 id="h-notyet">{t("Not measured with real people yet")}</h2>
      <p className="ds-sub">{t("We will add these as testers help us. Until then, treat these areas as estimates.")}</p>
      <ul className="acc-notyet">{NOT_YET.map(x => <li key={x}><CircleDashed size={16} aria-hidden="true" />{t(x)}</li>)}</ul></section>

    <section className="ds-section" aria-labelledby="h-live"><h2 id="h-live">{t("From real use, last 90 days")}</h2>
      <p className="ds-sub">{t("When you correct an estimate, that correction shows how close we were. Only totals are shown, and only once there are at least {n}.", { n: live?.min_samples ?? 30 })}</p>
      <div className="acc-live">{(live?.areas ?? []).map(a => <LiveTile key={a.area} area={a} />)}
        {!live && <p className="ds-card acc-live-empty">{t("Not enough corrections yet to show.")}</p>}</div></section>

    <section className="ds-card acc-cta"><h2>{t("Help us measure the rest")}</h2><p>{t("Testers try TrackCal before launch and tell us what is wrong. Your recordings and corrections are how these numbers get better.")}</p>
      <Link className="ds-btn ds-btn-primary" href="/beta">{t("Become a beta tester")}</Link></section>
    <p className="health-disclaimer">{t("Estimates help you plan. They are not a medical assessment, and no number here is a promise for your own meals, body or device.")}</p>
  </main>;
}

const LIVE_NAME: Record<LiveArea["area"], string> = { food_photo: msg("Food photos kept as estimated"), camera_reps: msg("Camera sets within one rep"), barcode_coverage: msg("Barcodes found") };

function LiveTile({ area }: { area: LiveArea }) {
  const value = area.area === "food_photo" ? area.within_target : area.area === "camera_reps" ? area.within_one_rep : area.found;
  return <div className="ds-card acc-live-tile"><span className="acc-live-name">{t(LIVE_NAME[area.area])}</span>
    {area.enough ? <strong className="t-num">{pct(value)}</strong> : <span className="acc-live-wait">{t("Not enough yet")}</span>}</div>;
}
