import { readFileSync } from "node:fs";
import { describe, expect, it } from "vitest";
import { LOCALES } from "../src/lib/i18n/locales";
import { PUBLIC_PAGES, absoluteSocialMeta, robotsTxt, siteUrl, sitemapXml } from "../scripts/social-meta";

const html = readFileSync("index.html", "utf8");   // vitest runs from frontend/web

describe("link-preview tags", () => {
  it("index.html carries a large-image card whose picture ships in public/", () => {
    expect(html).toContain('<meta property="og:image" content="/og-card.jpg" />');
    expect(html).toContain('<meta name="twitter:card" content="summary_large_image" />');
    expect(() => readFileSync("public/og-card.jpg")).not.toThrow();
  });

  it("makes the image absolute and adds og:url when the build knows the site", () => {
    const out = absoluteSocialMeta(html, "https://trackcal.example.com/");
    expect(out).toContain('<meta property="og:image" content="https://trackcal.example.com/og-card.jpg" />');
    expect(out).toContain('<meta property="og:url" content="https://trackcal.example.com/" />');
    expect(out.match(/og:url/g)).toHaveLength(1);
    expect(out.indexOf("og:url")).toBeLessThan(out.indexOf('property="og:image"'));
  });

  it("leaves the page unchanged without a usable address", () => {
    for (const value of [undefined, "", "not a url", "http://trackcal.example.com", "javascript:alert(1)"]) expect(absoluteSocialMeta(html, value)).toBe(html);
  });

  it("accepts https sites and local http, keeping only the origin", () => {
    expect(siteUrl("https://trackcal.example.com/app?x=1")).toBe("https://trackcal.example.com");
    expect(siteUrl("http://localhost:3017")).toBe("http://localhost:3017");
    expect(siteUrl("ftp://trackcal.example.com")).toBeNull();
  });

  it("robots.txt keeps crawlers out of the API and names the sitemap only when the site is known", () => {
    expect(robotsTxt(undefined)).toBe("User-agent: *\nDisallow: /api/\nAllow: /\n");
    expect(robotsTxt("https://trackcal.example.com")).toContain("\nSitemap: https://trackcal.example.com/sitemap.xml\n");
  });

  it("the sitemap lists every public page, each one a real route", () => {
    const routes = readFileSync("src/routes.tsx", "utf8");
    for (const path of PUBLIC_PAGES) expect(routes).toContain(`"${path}": () => import(`);
    const xml = sitemapXml("https://trackcal.example.com");
    expect(xml.match(/<loc>/g)).toHaveLength(PUBLIC_PAGES.length * (LOCALES.length + 1));
    expect(xml).toContain("<loc>https://trackcal.example.com/how-accurate</loc>");
    expect(xml).toContain("<loc>https://trackcal.example.com/how-accurate?lang=ta</loc>");
    expect(xml.startsWith('<?xml version="1.0" encoding="UTF-8"?>')).toBe(true);
  });

  it("every version of a page lists all 17 versions, itself included", () => {
    const xml = sitemapXml("https://trackcal.example.com");
    const entries = xml.split("<url>").slice(1);
    for (const entry of entries) {
      const loc = /<loc>([^<]+)<\/loc>/.exec(entry)![1];
      const links = [...entry.matchAll(/hreflang="([^"]+)" href="([^"]+)"/g)];
      expect(links).toHaveLength(LOCALES.length + 1);
      expect(links.map(([, , href]) => href)).toContain(loc);
      expect(new Set(links.map(([, lang]) => lang)).size).toBe(LOCALES.length + 1);
    }
    expect(xml).toContain('hreflang="x-default" href="https://trackcal.example.com/privacy"/>');
    expect(xml).toContain('hreflang="ur" href="https://trackcal.example.com/privacy?lang=ur"/>');
  });
});
