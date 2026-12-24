/** Link previews and search engines need absolute addresses: Facebook, WhatsApp, LinkedIn and X ignore a site-relative og:image,
 *  and a sitemap lists full URLs. The domain is only known at deploy time, so compose passes SITE_URL (https://$APP_DOMAIN) to the
 *  web build; without it the tags stay relative and no sitemap is written. */

import { LOCALES } from "../src/lib/i18n/locales";

/** Pages anyone can open without signing in (the site footer, plus sign-up and sign-in). */
export const PUBLIC_PAGES = ["/", "/how-accurate", "/guide", "/help", "/beta", "/signup", "/login", "/privacy", "/terms", "/credits"];

export function siteUrl(value: string | undefined): string | null {
  if (!value) return null;
  try {
    const url = new URL(value);
    return url.protocol === "https:" || url.hostname === "localhost" || url.hostname === "127.0.0.1" ? url.origin : null;
  } catch {
    return null;
  }
}

export function absoluteSocialMeta(html: string, value: string | undefined): string {
  const origin = siteUrl(value);
  if (!origin) return html;
  return html
    .replace(/(<meta property="og:image" content=")\//, `$1${origin}/`)
    .replace(/(\s*)(<meta property="og:image" )/, `$1<meta property="og:url" content="${origin}/" />$1$2`);
}

export function robotsTxt(value: string | undefined): string {
  const origin = siteUrl(value);
  return `User-agent: *\nDisallow: /api/\nAllow: /\n${origin ? `\nSitemap: ${origin}/sitemap.xml\n` : ""}`;
}

/** One entry per page and language: the plain address (the default, in the visitor's own language) and ?lang=xx for each of the
 *  17 languages (src/lib/i18n detectLocale). Search engines want every version to list all of them, itself included. */
export function sitemapXml(origin: string): string {
  const entries = PUBLIC_PAGES.flatMap((path) => {
    const base = `${origin}${path}`;
    const versions: Array<[string, string]> = [["x-default", base], ...LOCALES.map((l): [string, string] => [l.code, `${base}?lang=${l.code}`])];
    const links = versions.map(([lang, href]) => `    <xhtml:link rel="alternate" hreflang="${lang}" href="${href}"/>`).join("\n");
    return versions.map(([, href]) => `  <url>\n    <loc>${href}</loc>\n${links}\n  </url>`);
  });
  return `<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" xmlns:xhtml="http://www.w3.org/1999/xhtml">\n${entries.join("\n")}\n</urlset>\n`;
}

export function socialMeta() {
  return {
    name: "trackcal-social-meta",
    apply: "build" as const,
    transformIndexHtml: (html: string) => absoluteSocialMeta(html, process.env.SITE_URL),
    generateBundle(this: { emitFile: (file: { type: "asset"; fileName: string; source: string }) => void }) {
      this.emitFile({ type: "asset", fileName: "robots.txt", source: robotsTxt(process.env.SITE_URL) });
      const origin = siteUrl(process.env.SITE_URL);
      if (origin) this.emitFile({ type: "asset", fileName: "sitemap.xml", source: sitemapXml(origin) });
    },
  };
}
