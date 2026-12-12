import { StrictMode, useMemo, useSyncExternalStore } from "react";
import { createRoot } from "react-dom/client";
import { RouterProvider } from "react-router";
// Fonts are bundled with the app (no requests to third-party font services).
import { noteAndroidApp } from "@/lib/health-sync";
import "@fontsource-variable/dm-sans";
import "@fontsource/poppins/500.css";
import "@fontsource/poppins/600.css";
import "@fontsource/poppins/700.css";
import "@/app/globals.css";
import "@/app/studio.css";
import "@/app/focused.css";
import "@/app/navigation.css";
import "@/app/layout.css";
import "@/app/theme.css";
import "@/app/polish.css";
import "@/app/clay.css";
import "@/app/refine.css";
import "@/app/vibe.css";
import "@/app/ds.css";
import "@/app/foundation.css";   // one font, palette and button look for every page
import "@/app/vivid.css";        // section colours and the type pair
import "@/app/motion.css";       // last: colour transitions, presses, depth and the footer
import "@/app/joy.css";          // after motion: a colour for every tab and card, rewarding feedback
import "@/app/spectrum.css";     // last: three colours per section on pages, headers, tiles, cards, buttons and tabs
import "@/app/flow.css";         // very last: page transitions, no sideways scroll, phone page links, reminder card, library cards
import "@/app/outdoors.css";     // GPS outdoors (Phase 12): street map, route builder, heatmap, running plans, live link
import "@/app/watch.css";        // Me → Watch (Phase 13): linking a Wear OS watch and its workouts
import "@/app/signin.css";       // Sign in with Google (Phase 14): Google's button, the divider, Me → Account → Ways to sign in
import "@/app/billing.css";      // Premium, Premium+ and lifetime (Phase 15): plans, refunds, invoice details, the printable invoice
import "@/app/experts.css";      // coaches, dietitians and yoga teachers (Phase 16): browse, book, chat, studio, desk
import "@/app/family.css";       // families (Phase 17): people, meals, the shared shopping list, child profiles
import "@/app/health.css";       // blood reports (Phase 18): grouped results, foods that help, questions and the sheet for the doctor
import "@/app/glucose.css";
import "@/app/launch.css";
import "@/app/mind.css";         // calm mind (Phase 22)
import "@/app/rings.css";        // rings, streaks, the recap and the club league (Phase 23)
import "@/app/partners.css";     // rewards, partner offers and TrackCal at work (Phase 24)
import "@/app/cycle.css";        // cycle tracking (Phase 21)       // launch (Phase 20): the public accuracy record, the beta form, the rating card, the launch room      // glucose and meals (Phase 19): day chart, meal curves, foods that spike you
import "@/app/delight.css";      // after everything: section-coloured heroes on inner pages, rings that fill, bars that grow
import { createRouter } from "@/routes";
import { initI18n, locale, sendLanguageToServer, subscribe } from "@/lib/i18n";
import { watchErrors } from "@/lib/launch";

/** The app, redrawn once in the new language when the language changes (lib/i18n), so components just call t(). */
function App() {
  const code = useSyncExternalStore(subscribe, locale, locale);
  const router = useMemo(() => createRouter(), [code]);   // eslint-disable-line react-hooks/exhaustive-deps
  return <RouterProvider key={code} router={router} />;
}

/** In a production build the app stylesheet is only preloaded (vite.config.ts), so the static first screen paints at once.
 *  Attach it and wait for it, then draw: nothing is shown unstyled. In development the styles come with the scripts. */
function appStyles(): Promise<void> {
  const preload = document.querySelector<HTMLLinkElement>("link[data-app-css]");
  if (!preload) return Promise.resolve();
  const sheet = document.createElement("link");
  sheet.rel = "stylesheet"; sheet.href = preload.href; sheet.crossOrigin = preload.crossOrigin;
  return new Promise(resolve => { sheet.onload = sheet.onerror = () => resolve(); document.head.appendChild(sheet); });
}

// Styles and the chosen language's text first, so the first draw is styled and in the right language.
if (import.meta.env.PROD) watchErrors();   // crashes nothing caught go to the launch room, without personal data
sendLanguageToServer();   // the server writes its messages in the chosen language
noteAndroidApp();   // opened by the TrackCal Android app: Health Connect can be linked from here (Phase 11)
void Promise.all([appStyles(), initI18n().catch(() => {})]).then(() => createRoot(document.getElementById("root")!).render(<StrictMode><App /></StrictMode>));
