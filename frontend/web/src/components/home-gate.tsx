// "/" decides who it is for before downloading anything big. Signed-out visitors first see what TrackCal is (landing-page.tsx, a
// small file with its own texts); the home dashboard (home-dashboard.tsx, with all its cards) is fetched only for people who are
// signed in, are trying TrackCal as a guest, or open a shared meal idea. "Try it first" opens the guest home and is remembered;
// a guest who already has meals, targets or workouts on this device goes straight to them.
import { lazy, Suspense, useEffect, useState } from "react";
import { t } from "@/lib/i18n";
import { useAccount } from "./account-session";

export const EXPLORE_KEY = "trackcal:explore";
export function exploringAsGuest() {
  try {
    if (localStorage.getItem(EXPLORE_KEY) === "1") return true;
    for (let i = 0; i < localStorage.length; i++) if (/^trackcal:(journal|burn|target|wellness):/.test(localStorage.key(i) || "")) return true;
    return false;
  } catch { return true; }
}

/** Someone who has used TrackCal on this device before (anything saved besides a language or theme choice) most likely gets the
 *  dashboard, so it starts downloading at once, together with the sign-in check, rather than after it. The early script in
 *  index.html (scripts/locale-preload.ts, FIRST_VISIT_KEYS) uses the same rule to start the landing page's files for everyone else. */
function returning() {
  try {
    for (let i = 0; i < localStorage.length; i++) { const key = localStorage.key(i) || ""; if (key.startsWith("trackcal:") && !/^trackcal:(locale|appearance|theme)$/.test(key)) return true; }
    return false;
  } catch { return true; }
}

let memberHome: Promise<{ default: () => React.JSX.Element }> | null = null;
const loadMemberHome = () => (memberHome ??= import("./home-dashboard").then(m => ({ default: m.MemberHome }), error => { memberHome = null; throw error; }));
const MemberHome = lazy(loadMemberHome);
let landingPage: Promise<{ default: (props: { onTry: () => void }) => React.JSX.Element }> | null = null;
const loadLandingPage = () => (landingPage ??= import("./landing-page").then(async m => { await m.loadLandingTexts().catch(() => { /* English until it arrives */ }); return { default: m.LandingPage }; }, error => { landingPage = null; throw error; }));   // its texts before the first draw
const LandingPage = lazy(loadLandingPage);
// Whichever one this device most likely needs starts downloading now, alongside the sign-in check, instead of after it.
if (import.meta.env.PROD && typeof window !== "undefined") {
  if (returning() || new URLSearchParams(window.location.search).has("mealIdea")) loadMemberHome().catch(() => { /* the lazy load shows the error */ });
  else loadLandingPage().catch(() => { /* the lazy load shows the error */ });
}

const saveData = () => Boolean((navigator as Navigator & { connection?: { saveData?: boolean } }).connection?.saveData);

export function HomeDashboard() {
  const { ready, user } = useAccount();
  const [exploring, setExploring] = useState(exploringAsGuest);
  const visitor = ready && !user && !exploring && !new URLSearchParams(window.location.search).has("mealIdea");
  // A visitor still reading the page after a few seconds may well try it: fetch the guest home then, so it opens at once (not on Data Saver).
  useEffect(() => { if (!visitor || saveData()) return; const id = setTimeout(() => { loadMemberHome().catch(() => { /* fetched again on click */ }); }, 4000); return () => clearTimeout(id); }, [visitor]);
  const loading = <main className="account-loading">{t("Opening your workspace…")}</main>;
  if (!ready) return loading;
  if (visitor) return <Suspense fallback={loading}><LandingPage onTry={() => { try { localStorage.setItem(EXPLORE_KEY, "1"); } catch { /* storage off: still opens for now */ } setExploring(true); window.scrollTo(0, 0); }} /></Suspense>;
  return <Suspense fallback={loading}><MemberHome key={user?.id || "guest"} /></Suspense>;
}
