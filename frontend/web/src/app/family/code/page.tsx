// A child opens their profile on their own phone with a code from their parent (Phase 17). No email or password: their
// name as the parent wrote it, and the 6-digit code that works once, for 10 minutes.
import { t, msg } from "@/lib/i18n";
import { useState } from "react";
import { KeyRound } from "lucide-react";
import Link from "@/lib/navigation";
import { familyRequest } from "@/lib/family";

export const metadata = { title: msg("TrackCal — Sign in with a code") };

export default function Page() {
  const [name, setName] = useState(""), [code, setCode] = useState(""), [busy, setBusy] = useState(false), [error, setError] = useState("");
  const go = async () => {
    setBusy(true); setError("");
    try { await familyRequest("code", { name: name.trim(), code }); window.location.assign("/"); }
    catch (e) { setError(e instanceof Error ? e.message : t("That didn't work. Please try again.")); setBusy(false); }
  };
  return <main className="account-page family-page"><form className="account-card family-join family-code-form" onSubmit={e => { e.preventDefault(); void go(); }}>
    <span className="family-hero-mark" aria-hidden="true"><KeyRound size={26} /></span>
    <h1>{t("Sign in with a code from my parent")}</h1>
    <p>{t("Your parent makes the code in TrackCal, under Me → Family. It works once, for 10 minutes.")}</p>
    <label>{t("Your first name")}<input value={name} maxLength={40} autoComplete="given-name" onChange={e => setName(e.target.value)} required /></label>
    <label>{t("The code")}<input className="family-code-input" value={code} inputMode="numeric" autoComplete="one-time-code" pattern="\d{6}" maxLength={6} placeholder="000000"
      onChange={e => setCode(e.target.value.replace(/\D/g, "").slice(0, 6))} required /></label>
    {error && <p className="account-error" role="alert">{error}</p>}
    <button className="account-primary" disabled={busy || !name.trim() || code.length !== 6}>{t("Open my profile")}</button>
    <Link className="family-text-button" href="/login">{t("Sign in with email instead")}</Link>
  </form></main>;
}
