// Phase 14, Me → Account → Ways to sign in: email and password, and Google. Link Google with Google's button, unlink it (only
// while a password is set, so the account can always be reached), and see when Google was last used.
import { locale, t } from "@/lib/i18n";
import { useEffect, useRef, useState } from "react";
import Link from "@/lib/navigation";
import { KeyRound, Mail } from "lucide-react";
import { GoogleButton } from "./google-button";

export type Methods = { password: boolean; email: string; google_client_id: string | null; google: { email: string; linked_at: string | null; last_used_at: string | null } | null };

async function request(action: string, body?: unknown): Promise<Methods> {
  const response = await fetch(`/api/account/${action}`, body === undefined ? {} : { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) });
  const data = await response.json().catch(() => ({})); if (!response.ok) throw new Error(data.error || t("Please try again.")); return data;
}
const day = (at: string | null) => at ? new Date(at).toLocaleDateString(locale(), { day: "numeric", month: "short", year: "numeric" }) : "";

export function SignInMethods({ onChange }: { onChange?: (methods: Methods) => void }) {
  const [methods, setMethods] = useState<Methods | null>(null), [busy, setBusy] = useState(false), [notice, setNotice] = useState(""), [error, setError] = useState("");
  const changed = useRef(onChange);
  useEffect(() => { changed.current = onChange; });
  function show(next: Methods) { setMethods(next); changed.current?.(next); }
  useEffect(() => {
    request("sign-in-methods").then(next => { setMethods(next); changed.current?.(next); }).catch(reason => setError(reason instanceof Error ? reason.message : t("Request failed.")));
  }, []);
  async function run(task: () => Promise<Methods>, done: string) {
    if (busy) return; setBusy(true); setNotice(""); setError("");
    try { show(await task()); setNotice(done); } catch (reason) { setError(reason instanceof Error ? reason.message : t("Request failed.")); } finally { setBusy(false); }
  }
  const google = methods?.google;
  return <section className="account-card signin-methods" aria-busy={busy || !methods}>
    <span className="auth-icon"><KeyRound size={22} /></span>
    <h2>{t("Ways to sign in")}</h2>
    {methods && <ul className="signin-list">
      <li className="signin-method">
        <span className="signin-method-icon" aria-hidden="true"><Mail size={18} /></span>
        <span className="signin-method-text"><strong>{t("Email and password")}</strong><small>{methods.password ? methods.email : t("No password yet.")}</small></span>
        <span className={methods.password ? "signin-state on" : "signin-state"}>{methods.password ? t("On") : t("Off")}</span>
      </li>
      <li className="signin-method">
        <span className="signin-method-icon signin-g" aria-hidden="true">G</span>
        <span className="signin-method-text"><strong>Google</strong><small>{google ? (google.last_used_at ? t("{email} · last used {date}", { email: google.email, date: day(google.last_used_at) }) : google.email) : t("Not linked")}</small></span>
        {google ? <button type="button" className="account-secondary signin-unlink" disabled={busy || !methods.password} onClick={() => void run(() => request("google-unlink", {}), t("Google is unlinked. Sign in with your email and password."))}>{t("Unlink")}</button>
          : <span className="signin-state">{t("Off")}</span>}
      </li>
    </ul>}
    {methods && !google && methods.google_client_id && <><p>{t("Link Google to sign in with one tap on your phone and laptop.")}</p>
      <GoogleButton clientId={methods.google_client_id} context="use" onCredential={credential => void run(() => request("google-link", { credential }), t("Google is linked. You can now sign in with it."))} /></>}
    {methods && !google && !methods.google_client_id && <p className="account-fine">{t("Sign in with Google is not available on this server yet.")}</p>}
    {google && !methods?.password && <p className="account-fine">{t("Google is your only way in, so it can't be unlinked yet.")} <Link href="/forgot-password">{t("Set a password")}</Link></p>}
    {notice && <p role="status" className="account-success">{notice}</p>}
    {error && <p role="alert" className="account-error">{error}</p>}
  </section>;
}
