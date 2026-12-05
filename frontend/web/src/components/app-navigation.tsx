// App navigation: five sections (Today, Food, Move, Play, Me) — a bottom tab bar on phones, a top bar on wide screens —
// with a "+" quick add in the middle, plus a slim header with the brand, the section's main pages and the page companion ("Ask Pip").
// The structure lives in lib/sections.ts. Sign-in screens and the offline journal stay free of navigation.
import { t } from "@/lib/i18n";
import { Fragment, useEffect, useRef } from "react";
import { Link, usePathname } from "@/lib/navigation";
import { adultOnly, pageTitle, sectionFor, SECTIONS } from "@/lib/sections";
import { useAccount } from "./account-session";
import { PageCompanion } from "./feature-companion";
import { QuickAdd } from "./quick-add";
import { CommandSearch } from "./command-search";
import { SyncDot } from "./sync-status";

export { SECTIONS, sectionFor };
const BARE = ["/login", "/signup", "/forgot-password", "/reset-password", "/verify-email", "/offline", "/family/code"];

/** A section's main pages. On any other page of the section, that page is added at the end so you can see where you are. */
function SectionPages({ label, pages, path }: { label: string; pages: [string, string][]; path: string }) {
  const current = useRef<HTMLAnchorElement>(null);
  // Bring the current page link into view by scrolling this row only. scrollIntoView also scrolled the page itself
  // sideways whenever anything stuck out, which clipped whole pages on laptops.
  useEffect(() => { const link = current.current, row = link?.parentElement; if (!link || !row || row.scrollWidth <= row.clientWidth) return;
    row.scrollLeft = Math.max(0, link.offsetLeft - row.offsetLeft - (row.clientWidth - link.offsetWidth) / 2); }, [path]);
  const here = pages.some(([href]) => href === path) ? null : pageTitle(path);
  const shown: [string, string][] = here ? [...pages, [path, here]] : pages;
  return <nav className="app-section-pages" aria-label={t("{section} pages", { section: t(label) })}>
    {shown.map(([href, text]) => <Link key={href} ref={href === path ? current : undefined} href={href} aria-current={href === path ? "page" : undefined}>{t(text)}</Link>)}
  </nav>;
}

export function AppNavigation() {
  const path = usePathname();
  const section = sectionFor(path);
  const child = !!useAccount().user?.is_minor;   // a child profile: the adult areas are left out of the page links
  // Each section has its own colour: the page root says which one this is, for the stylesheet.
  useEffect(() => { document.documentElement.dataset.section = section?.id ?? "none"; }, [section?.id]);
  if (BARE.includes(path)) return null;
  return <>
    {path !== "/" && <header className="app-topbar">
      <div className="app-topbar-row">
        <Link href="/" className="app-brand" aria-label={t("TrackCal home")}>trackcal<span>.</span></Link>
        <div className="app-topbar-tools"><CommandSearch compact /><PageCompanion /></div>
      </div>
      {section && section.pages.length > 1 && <SectionPages key={section.id} label={section.label} pages={child ? section.pages.filter(([href]) => !adultOnly(href)) : section.pages} path={path} />}
    </header>}
    <nav className="app-tabbar" aria-label={t("Main")}>
      {SECTIONS.map(({ id, label, href, icon: Icon }, i) => <Fragment key={id}>
        {i === 3 && <QuickAdd />}
        <Link href={href} data-sec={id} aria-current={section?.id === id ? "page" : undefined}><Icon aria-hidden="true" size={22} strokeWidth={2.2} /><span>{t(label)}</span>{id === "me" && <SyncDot />}</Link>
      </Fragment>)}
    </nav>
  </>;
}
