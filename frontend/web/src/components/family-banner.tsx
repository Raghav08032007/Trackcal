// Child profiles (Phase 17). The banner says whose profile is open when a parent opened their child's on their own
// device, with the way back. AdultsOnly shows a kind page instead of the adult areas, which the server refuses anyway.
import { t } from "@/lib/i18n";
import { useEffect, useState } from "react";
import { ArrowLeftRight, Lock } from "lucide-react";
import Link, { usePathname } from "@/lib/navigation";
import { useAccount } from "@/components/account-session";
import { adultOnly } from "@/lib/sections";
import { backToParent, parentWaiting } from "@/lib/family";

export function FamilyBanner() {
  const { user } = useAccount();
  const [parent, setParent] = useState(false), [busy, setBusy] = useState(false), [error, setError] = useState("");
  const child = !!user?.is_minor;
  useEffect(() => { if (child) void parentWaiting().then(setParent); else setParent(false); }, [child, user?.id]);
  if (!child || !parent) return null;
  const back = async () => {
    setBusy(true); setError("");
    try { await backToParent(); } catch (e) { setError(e instanceof Error ? e.message : t("That didn't work. Please try again.")); setBusy(false); }
  };
  return <div className="family-banner" role="region" aria-label={t("Child profile")}>
    <span className="family-banner-dot" aria-hidden="true" />
    <p>{t("You're in {name}'s profile.", { name: user?.profile.display_name || t("your child") })}</p>
    <button onClick={() => void back()} disabled={busy}><ArrowLeftRight size={16} aria-hidden="true" />{t("Back to you")}</button>
    {error && <p className="family-banner-error" role="alert">{error}</p>}
  </div>;
}

export function AdultsOnly({ children }: { children: React.ReactNode }) {
  const { user } = useAccount(), path = usePathname();
  if (!user?.is_minor || !adultOnly(path)) return <>{children}</>;
  return <main className="account-page family-page"><section className="account-card family-join">
    <span className="family-hero-mark" aria-hidden="true"><Lock size={26} /></span>
    <h1>{t("This part of TrackCal is for adults.")}</h1>
    <p>{t("Your quests, workouts, meals and family list are all still here.")}</p>
    <div className="account-actions"><Link className="account-primary" href="/">{t("Go to Today")}</Link><Link className="account-secondary" href="/family">{t("Family")}</Link></div>
  </section></main>;
}
