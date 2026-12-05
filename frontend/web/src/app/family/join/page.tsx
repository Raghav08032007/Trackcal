// Joining a family from an invite link (/family/join?code=…). Someone not signed in yet keeps the code on this device,
// signs in or creates an account, and /family brings them back here.
import { t, msg } from "@/lib/i18n";
import { useEffect, useState } from "react";
import { Users } from "lucide-react";
import Link, { useRouter, useSearch } from "@/lib/navigation";
import { useAccount } from "@/components/account-session";
import { PENDING_INVITE, familyRequest, type Preview } from "@/lib/family";

export const metadata = { title: msg("TrackCal — Join a family") };

export default function Page() {
  const { ready, user } = useAccount();
  const router = useRouter();
  const code = (new URLSearchParams(useSearch()).get("code") ?? "").trim().toUpperCase().slice(0, 20);
  const [preview, setPreview] = useState<Preview | null>(null), [error, setError] = useState(""), [busy, setBusy] = useState(false);

  useEffect(() => {
    if (!code || !ready) return;
    if (!user) { localStorage.setItem(PENDING_INVITE, code); return; }
    familyRequest<Preview>("invites/" + encodeURIComponent(code)).then(setPreview).catch(e => { localStorage.removeItem(PENDING_INVITE); setError(e instanceof Error ? e.message : t("Unavailable.")); });
  }, [code, ready, user]);

  const join = async () => {
    setBusy(true); setError("");
    try { await familyRequest("join", { code }); localStorage.removeItem(PENDING_INVITE); router.replace("/family"); }
    catch (e) { setError(e instanceof Error ? e.message : t("That didn't work. Please try again.")); } finally { setBusy(false); }
  };

  return <main className="account-page family-page"><section className="account-card family-join">
    <span className="family-hero-mark" aria-hidden="true"><Users size={26} /></span>
    {!code ? <><h1>{t("Join a family")}</h1><p>{t("Open the invite link you were sent. It looks like trackcal…/family/join?code=…")}</p></>
      : ready && !user ? <><h1>{t("You've been invited to a family")}</h1><p>{t("Sign in or create your account first. We'll bring you back here to join.")}</p>
        <div className="account-actions"><Link className="account-primary" href="/signup">{t("Create an account")}</Link><Link className="account-secondary" href="/login">{t("Sign in")}</Link></div></>
      : error ? <><h1>{t("Join a family")}</h1><p className="account-error" role="alert">{error}</p><Link className="account-secondary" href="/family">{t("Go to Family")}</Link></>
      : !preview ? <div className="family-skeleton" aria-busy="true" aria-label={t("Loading…")}><span /><span /></div>
      : <><h1>{t("Join {family}", { family: preview.family })}</h1>
        <p>{t("{name} invited you. {size} of 5 places are used.", { name: preview.from, size: preview.size })}</p>
        {user?.is_minor ? <p className="push-note">{t("Ask a parent to do this.")}</p>
          : preview.in_a_family ? <p className="push-note">{t("You're already in a family. Leave it first.")}</p>
          : preview.full ? <p className="push-note">{t("This family is full (5 people).")}</p>
          : <><ul className="family-child-promises"><li>{t("You keep your own account, diary and history.")}</li><li>{t("Nothing about you is shared until you choose to share it.")}</li>
            <li>{t("If the family has a Family plan, you get Premium too.")}</li></ul>
            <button className="account-primary" disabled={busy} onClick={() => void join()}>{t("Join the family")}</button></>}
      </>}
  </section></main>;
}
