// URL -> page module. Each page loads on first visit and sets the tab title from its `metadata` export.
import { useEffect, type ComponentType } from "react";
import { createBrowserRouter, isRouteErrorResponse, matchPath, useRouteError, type RouteObject } from "react-router";
import { RootLayout } from "@/app/root-layout";
import { Link } from "@/lib/navigation";
import { loadScreenTexts, locale, msg, t, subscribe } from "@/lib/i18n";
import { reportError } from "@/lib/launch";

const DEFAULT_TITLE = msg("TrackCal — Food · Movement · Sleep · Habits");   // as the page header (index.html)
type PageModule = { default: ComponentType; metadata?: { title?: string } };
/** Tab titles the shared catalog lacks in some languages (scripts/i18n/screens/titles.py); a language with none has no file. */
const TITLES = import.meta.glob<{ default: Record<string, string> }>("./lib/i18n/screens/titles/*.json");
const titlesAsked = new Set<string>();
let shownTitle: string | null = null;   // the open page's title, before translation
/** Puts the open page's title in the tab, in the current language, and fetches that language's missing titles once. */
function showTitle() {
  if (shownTitle) document.title = t(shownTitle);
  const code = locale();
  if (titlesAsked.has(code)) return;
  titlesAsked.add(code);   // the redraw their arrival causes calls this again, which stops here
  loadScreenTexts(TITLES, code).catch(() => { titlesAsked.delete(code); /* offline: English until the next language change */ });
}
// One listener for the whole app, not one per page: a page's own effects can be torn down while it stays on screen (a
// suspended part of the tree), and the title must still follow a language change or the titles arriving.
if (typeof document !== "undefined") subscribe(showTitle);
function useTabTitle(title: string) {
  useEffect(() => { shownTitle = title; showTitle(); }, [title]);
}

const pages: Record<string, () => Promise<PageModule>> = {
  "/": () => import("@/app/page"),
  "/account": () => import("@/app/account/page"),
  "/barcode": () => import("@/app/barcode/page"),
  "/describe": () => import("@/app/describe/page"),
  "/food-library": () => import("@/app/food-library/page"),
  "/forgot-password": () => import("@/app/forgot-password/page"),
  "/guide": () => import("@/app/guide/page"),
  "/help": () => import("@/app/help/page"),
  "/journal": () => import("@/app/journal/page"),
  "/login": () => import("@/app/login/page"),
  "/nutrition": () => import("@/app/nutrition/page"),
  "/offline": () => import("@/app/offline/page"),
  "/onboarding": () => import("@/app/onboarding/page"),
  "/plan": () => import("@/app/plan/page"),
  "/play": () => import("@/app/play/page"),
  "/play/sports": () => import("@/app/play/sports/page"),
  "/privacy": () => import("@/app/privacy/page"),
  "/progress": () => import("@/app/progress/page"),
  "/tracker": () => import("@/app/tracker/page"),
  "/me/character": () => import("@/app/me/character/page"),
  "/recipes": () => import("@/app/recipes/page"),
  "/reset-password": () => import("@/app/reset-password/page"),
  "/routine": () => import("@/app/routine/page"),
  "/premium": () => import("@/app/premium/page"),
  "/invoice": () => import("@/app/invoice/page"),
  "/experts": () => import("@/app/experts/page"),
  "/expert": () => import("@/app/expert/page"),
  "/experts/sessions": () => import("@/app/experts/sessions/page"),
  "/experts/chat": () => import("@/app/experts/chat/page"),
  "/experts/studio": () => import("@/app/experts/studio/page"),
  "/experts/admin": () => import("@/app/experts/admin/page"),
  "/family": () => import("@/app/family/page"),
  "/family/join": () => import("@/app/family/join/page"),
  "/family/code": () => import("@/app/family/code/page"),
  "/feed": () => import("@/app/feed/page"),
  "/u/:handle": () => import("@/app/profile/page"),
  "/moderation": () => import("@/app/moderation/page"),
  "/accuracy": () => import("@/app/accuracy/page"),
  "/launch": () => import("@/app/launch/page"),
  "/how-accurate": () => import("@/app/how-accurate/page"),
  "/beta": () => import("@/app/beta/page"),
  "/communities": () => import("@/app/communities/page"),
  "/credits": () => import("@/app/credits/page"),
  "/events": () => import("@/app/events/page"),
  "/body-preview": () => import("@/app/body-preview/page"),
  "/challenges": () => import("@/app/challenges/page"),
  "/challenges/:id": () => import("@/app/challenge/page"),
  "/events/:id": () => import("@/app/event/page"),
  "/events/:id/check-in": () => import("@/app/event-check-in/page"),
  "/c/:slug": () => import("@/app/community/page"),
  "/scanner": () => import("@/app/scanner/page"),
  "/signup": () => import("@/app/signup/page"),
  "/terms": () => import("@/app/terms/page"),
  "/tools": () => import("@/app/tools/page"),
  "/verify-email": () => import("@/app/verify-email/page"),
  "/workouts": () => import("@/app/workouts/page"),
  "/workouts/camera": () => import("@/app/workouts/camera/page"),
  "/workouts/camera/lab": () => import("@/app/workouts/camera/lab/page"),
  "/workouts/holds": () => import("@/app/workouts/holds/page"),
  "/workouts/muscles": () => import("@/app/workouts/muscles/page"),
  "/workouts/gps": () => import("@/app/workouts/gps/page"),
  "/design": () => import("@/app/design/page"),
  "/health": () => import("@/app/health/page"),
  "/glucose": () => import("@/app/glucose/page"),
  "/cycle": () => import("@/app/cycle/page"),
  "/mind": () => import("@/app/mind/page"),
  "/rings": () => import("@/app/rings/page"),
  "/recap": () => import("@/app/recap/page"),
  "/rewards": () => import("@/app/rewards/page"),
  "/work": () => import("@/app/work/page"),
  "/work/admin": () => import("@/app/work/admin/page"),
  "/partners": () => import("@/app/partners/page"),
  "/cycle/partner": () => import("@/app/cycle/partner/page"),
  "/medicine": () => import("@/app/medicine/page"),
  "/habits": () => import("@/app/habits/page"),
  "/sleep": () => import("@/app/sleep/page"),
  "/classes": () => import("@/app/classes/page"),
  "/health-connect": () => import("@/app/health-connect/page"),
  "/watch": () => import("@/app/watch/page"),
  "/activities": () => import("@/app/activities/page"),
  "/activities/:id": () => import("@/app/activity/page"),
  "/run-plan": () => import("@/app/run-plan/page"),
  "/routes": () => import("@/app/routes/page"),
  "/heatmap": () => import("@/app/heatmap/page"),
  "/live/:token": () => import("@/app/live/page"),
  "/segments": () => import("@/app/segments/page"),
  "/weekly": () => import("@/app/weekly/page"),
  "/segments/:id": () => import("@/app/segment/page"),
  "/recovery": () => import("@/app/recovery/page"),
  "/coach": () => import("@/app/coach/page"),
  "/coach/clients": () => import("@/app/coach/clients/page"),
  "/menu": () => import("@/app/menu/page"),
  "/meal-plans": () => import("@/app/meal-plans/page"),
  "/programs": () => import("@/app/programs/page"),
  "/fasting": () => import("@/app/fasting/page"),
  "/food": () => import("@/app/food/page"),
  "/move": () => import("@/app/move/page"),
  "/yoga": () => import("@/app/yoga/page"),
  "/me": () => import("@/app/me/page"),
};

/** The page being opened starts downloading as soon as this file runs, together with the translations, instead of after them
 *  and the first draw (src/main.tsx waits for both). The router's own import() later gets the same module, so nothing loads twice.
 *  Production only: in tests and development pages load when they are shown. */
export function pageFor(path: string): (() => Promise<PageModule>) | undefined {
  const clean = path.replace(/\/+$/, "") || "/";
  return pages[clean] ?? Object.entries(pages).find(([pattern]) => pattern.includes(":") && matchPath(pattern, clean))?.[1];
}
if (import.meta.env.PROD && typeof location !== "undefined") pageFor(location.pathname)?.().catch(() => { /* the router's own load shows the error */ });

/** A page whose tab title follows its `metadata` (and the language). */
function titled(module: PageModule): ComponentType {
  const Page = module.default, title = module.metadata?.title || DEFAULT_TITLE;
  return function TitledPage() { useTabTitle(title); return <Page />; };
}

const RELOADED = "trackcal:chunk-reload";
const chunkFailed = (error: unknown) => /dynamically imported module|Importing a module script failed|error loading dynamically|Failed to fetch/i.test(String((error as Error)?.message || error));
/** Download a page. React Router drops errors from `lazy` on routes without a loader (the page would render empty),
 *  so a failed download becomes a page that throws while rendering, which the route's error screen catches. */
async function loadPage(load: () => Promise<PageModule>): Promise<ComponentType> {
  try { const m = await load(); try { sessionStorage.removeItem(RELOADED); } catch { /* storage off */ } return titled(m); }
  catch (error) { return function PageFailed(): never { throw error; }; }
}

function NotFound() {
  useTabTitle(msg("TrackCal — Page not found"));
  return <main className="account-page"><section className="account-card"><h1>{t("Page not found")}</h1><p>{t("This address does not match a TrackCal page.")}</p><p><Link href="/">{t("Go to the workspace →")}</Link></p></section></main>;
}

/** Shown in place of a page that crashed or could not load; the navigation and footer stay usable. */
function RouteError() {
  const error = useRouteError(), offline = typeof navigator !== "undefined" && navigator.onLine === false;
  const missing = isRouteErrorResponse(error) && error.status === 404;
  // A page's code failed to download: usually a new version was deployed and the old files are gone. The address already
  // shows the page being opened, so reload once to get the new version there; if that already happened, offer a retry.
  const reload = !missing && !offline && chunkFailed(error) && (() => { try { return !sessionStorage.getItem(RELOADED); } catch { return false; } })();
  useEffect(() => { if (!reload) return; try { sessionStorage.setItem(RELOADED, "1"); } catch { /* storage off */ } window.location.reload(); }, [reload]);
  useEffect(() => { if (!missing && !reload && !offline) { console.error("Page failed:", error); reportError(error); } }, [error, missing, reload, offline]);
  if (missing) return <NotFound />;
  if (reload) return <main className="account-loading" aria-busy="true">{t("Loading…")}</main>;
  return <main className="account-page"><section className="account-card route-error" role="alert"><h1>{offline ? t("You're offline") : t("This page didn't open")}</h1>
    <p>{offline ? t("Reconnect and try again. Your saved records are safe on this device.") : t("Something went wrong while opening it. Nothing you saved was lost.")}</p>
    <p className="route-error-actions"><button className="account-primary" onClick={() => window.location.reload()}>{t("Try again")}</button> <Link href="/">{t("Go to the workspace →")}</Link></p></section></main>;
}

function Loading() { return <main className="account-loading" aria-busy="true">{t("Loading…")}</main>; }
export const routes: RouteObject[] = [{
  element: <RootLayout />,
  hydrateFallbackElement: <Loading />,
  children: [
    // `lazy` downloads the page before the address changes, so the current page stays on screen (with the progress bar)
    // and the transition runs once, straight to the finished page, instead of flashing "Loading…".
    ...Object.entries(pages).map(([path, load]): RouteObject => ({ path, errorElement: <RouteError />, lazy: async () => ({ Component: await loadPage(load) }) })),
    { path: "*", element: <NotFound />, errorElement: <RouteError /> },
  ],
}];

export const createRouter = () => createBrowserRouter(routes);
