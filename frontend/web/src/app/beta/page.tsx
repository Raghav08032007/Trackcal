// Join the beta (Phase 20): a public form for people who want to try TrackCal before launch. The team reads each application
// on the launch room and sends an invite code. We never say someone was turned down; an existing account is told to sign in.
import { LOCALES, locale, t, msg } from "@/lib/i18n";
import { useMemo, useState, type FormEvent } from "react";
import Link from "@/lib/navigation";
import { CheckCircle2, FlaskConical, Mail, MessageSquareHeart, Smartphone } from "lucide-react";
import { INTERESTS, launch } from "@/lib/launch";

export const metadata = { title: msg("TrackCal — Become a beta tester") };

const COUNTRIES = ["IN", "BD", "PK", "LK", "NP", "AE", "SA", "QA", "EG", "ID", "MY", "SG", "BR", "PT", "MX", "AR", "CO", "ES", "FR", "DE", "GB", "IE", "US", "CA",
  "AU", "NZ", "NG", "KE", "ZA"];
const PHONES: [string, string][] = [["android", msg("Android")], ["iphone", msg("iPhone")], ["both", msg("Both")], ["none", msg("Only a computer")]];

type Result = { status: "waiting" | "invited" | "has_account" };

export default function Beta() {
  const code = locale();
  const format = LOCALES.find(l => l.code === code)?.format ?? "en-IN";
  const names = useMemo(() => { try { return new Intl.DisplayNames([format], { type: "region" }); } catch { return null; } }, [format]);
  const countries = useMemo(() => COUNTRIES.map(c => [c, names?.of(c) ?? c] as const).sort((a, b) => a[1].localeCompare(b[1], format)), [names, format]);
  const [form, setForm] = useState({ name: "", email: "", country: format.split("-")[1] ?? "IN", phone: "android", note: "", consent: false });
  const [interests, setInterests] = useState<string[]>([]);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [result, setResult] = useState<Result | null>(null);
  const set = (k: keyof typeof form) => (e: { target: { value: string } }) => setForm(f => ({ ...f, [k]: e.target.value }));
  const toggle = (id: string) => setInterests(xs => xs.includes(id) ? xs.filter(x => x !== id) : [...xs, id]);

  async function submit(e: FormEvent) {
    e.preventDefault(); setError("");
    if (!form.consent) { setError(t("Tick the box so we may email you about the beta.")); return; }
    setBusy(true);
    try { setResult(await launch<Result>("beta", "POST", { ...form, note: form.note.trim() || null, interests, language: code })); }
    catch (err) { setError(err instanceof Error ? t(err.message) : t("Could not send. Nothing was changed; retry in a moment.")); }
    finally { setBusy(false); }
  }

  return <main className="ds-page beta-page">
    <section className="ds-hero beta-hero"><span className="ds-hero-orbit" aria-hidden="true" /><span className="eyebrow">{t("BEFORE LAUNCH")}</span>
      <h1>{t("Become a beta tester")}</h1>
      <p>{t("Try TrackCal before everyone else, tell us what is wrong, and help us measure how accurate it is with real people.")}</p></section>

    <div className="beta-layout">
      <section className="ds-card beta-what" aria-labelledby="h-what"><h2 id="h-what">{t("What testers do")}</h2>
        <ul>
          <li><Smartphone size={18} aria-hidden="true" /><span>{t("Use TrackCal for at least two weeks: meals, workouts, sleep, whatever you track.")}</span></li>
          <li><MessageSquareHeart size={18} aria-hidden="true" /><span>{t("Tell us when an estimate is wrong. Every correction makes the numbers better.")}</span></li>
          <li><FlaskConical size={18} aria-hidden="true" /><span>{t("If you like, help with one of our accuracy checks, such as a few recorded camera sets.")}</span></li>
          <li><Mail size={18} aria-hidden="true" /><span>{t("We email you an invite code. Your answers here are used only for the beta.")}</span></li>
        </ul>
        <p className="ds-sub">{t("We are looking for 50 testers in different countries, languages and phones.")} <Link href="/how-accurate">{t("See what we have measured so far")}</Link></p></section>

      {result ? <section className="ds-card beta-done" role="status" aria-live="polite"><CheckCircle2 size={36} aria-hidden="true" />
        {result.status === "has_account" ? <><h2>{t("You already have an account")}</h2><p>{t("Sign in with that email. You can use TrackCal already.")}</p>
          <Link className="ds-btn ds-btn-primary" href="/login">{t("Sign in")}</Link></>
        : result.status === "invited" ? <><h2>{t("You are already invited")}</h2><p>{t("Look for our email with your invite code. Check spam too.")}</p></>
        : <><h2>{t("Thank you. You are on the list.")}</h2><p>{t("We read every application. If you are chosen, an invite code comes to your email.")}</p></>}
      </section>
      : <form className="ds-card beta-form" onSubmit={submit} noValidate>
        <h2>{t("Apply")}</h2>
        <label>{t("Your name")}<input required maxLength={80} autoComplete="name" value={form.name} onChange={set("name")} /></label>
        <label>{t("Email")}<input required type="email" maxLength={200} autoComplete="email" value={form.email} onChange={set("email")} /></label>
        <label>{t("Country")}<select value={form.country} onChange={set("country")}>{countries.map(([c, n]) => <option key={c} value={c}>{n}</option>)}</select></label>
        <fieldset className="beta-phones"><legend>{t("Your phone")}</legend>
          {PHONES.map(([id, label]) => <label key={id} className={`ds-chip ${form.phone === id ? "is-on" : ""}`}><input type="radio" name="phone" value={id} checked={form.phone === id} onChange={set("phone")} />{t(label)}</label>)}</fieldset>
        <fieldset className="beta-interests"><legend>{t("What would you test? Choose any.")}</legend>
          {INTERESTS.map(([id, label]) => <button key={id} type="button" className={`ds-chip ${interests.includes(id) ? "is-on" : ""}`} aria-pressed={interests.includes(id)} onClick={() => toggle(id)}>{t(label)}</button>)}</fieldset>
        <label>{t("Anything else? (optional)")}<textarea maxLength={500} rows={3} value={form.note} onChange={set("note")} /></label>
        <label className="beta-consent"><input type="checkbox" checked={form.consent} onChange={e => setForm(f => ({ ...f, consent: e.target.checked }))} />
          <span>{t("You may email me about the beta. I can ask you to delete my application at any time.")} <Link href="/privacy">{t("Your data and choices")}</Link></span></label>
        {error && <p className="form-error" role="alert">{error}</p>}
        <button className="ds-btn ds-btn-primary" disabled={busy || !form.name.trim() || !form.email.includes("@")}>{busy ? t("Sending…") : t("Send my application")}</button>
      </form>}
    </div>
  </main>;
}
