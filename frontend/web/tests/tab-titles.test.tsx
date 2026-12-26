// Browser-tab titles follow the language: every page's title (its `metadata`, and the router's own) is translated in every
// language, from the shared catalog or, where that lacks it, from src/lib/i18n/screens/titles (scripts/i18n/screens/titles.py),
// which the router loads when a page sets its title.
import { describe, it, expect, afterEach } from "vitest";
import fs from "node:fs";
import path from "node:path";
import { render, waitFor, cleanup } from "@testing-library/react";
import { MemoryRouter } from "react-router";
import { LOCALES } from "@/lib/i18n/locales";
import { setCatalogForTests } from "@/lib/i18n";
import { routes } from "@/routes";
import { SHELL_TEXTS } from "../scripts/localized-shells";

const pages = (dir: string): string[] => fs.readdirSync(dir, { withFileTypes: true }).flatMap(entry =>
  entry.isDirectory() ? pages(path.join(dir, entry.name)) : entry.name === "page.tsx" ? [path.join(dir, entry.name)] : []);
const TITLE = /(?:title:\s*(?:msg\()?|\b(?:t|msg)\()"(TrackCal(?: Play)? — [^"]*)"/g;
const titles = [...new Set([...pages("src/app"), "src/routes.tsx"].flatMap(file => [...fs.readFileSync(file, "utf8").matchAll(TITLE)].map(m => m[1])))];
const json = (file: string) => fs.existsSync(file) ? JSON.parse(fs.readFileSync(file, "utf8")) as Record<string, unknown> : {};

afterEach(() => { cleanup(); setCatalogForTests("en", {}); });

describe("tab titles", () => {
  it("finds the pages' titles", () => { expect(titles.length).toBeGreaterThan(60); expect(titles).toContain("TrackCal — Food · Movement · Sleep · Habits"); });

  for (const { code } of LOCALES.filter(l => l.code !== "en")) {
    it(`every tab title is translated in ${code}`, () => {
      const texts = { ...json(`src/lib/i18n/messages/${code}.json`), ...json(`src/lib/i18n/screens/titles/${code}.json`) };
      const missing = titles.filter(title => typeof texts[title] !== "string" || !(texts[title] as string).startsWith("TrackCal"));
      expect(missing, code).toEqual([]);
    });
  }

  it("gives pages without their own title the page header's words, in every language", () => {
    const fallback = SHELL_TEXTS.title.join("");
    expect(fs.readFileSync("src/routes.tsx", "utf8")).toContain(`DEFAULT_TITLE = msg(${JSON.stringify(fallback)})`);
    for (const { code } of LOCALES.filter(l => l.code !== "en")) {
      const header = SHELL_TEXTS.title.map(part => (json(`src/lib/i18n/screens/landing/${code}.json`)[part] as string | undefined) ?? part).join("");
      expect(json(`src/lib/i18n/screens/titles/${code}.json`)[fallback], code).toBe(header);
    }
  });

  it("loads a language's missing titles when a page sets its title, and keeps English as it is", async () => {
    const notFound = routes[0].children!.find(r => r.path === "*")!.element;
    setCatalogForTests("fr", {});
    render(<MemoryRouter>{notFound}</MemoryRouter>);
    await waitFor(() => expect(document.title).toBe("TrackCal — Page introuvable"));
    cleanup();
    setCatalogForTests("en", {});
    render(<MemoryRouter>{notFound}</MemoryRouter>);
    expect(document.title).toBe("TrackCal — Page not found");
  });

  it("still follows the language when the page's own effects have been torn down (a suspended part of the tree)", async () => {
    const notFound = routes[0].children!.find(r => r.path === "*")!.element;
    render(<MemoryRouter>{notFound}</MemoryRouter>);
    cleanup();
    setCatalogForTests("de", {});
    await waitFor(() => expect(document.title).toBe("TrackCal — Seite nicht gefunden"));
  });
});
