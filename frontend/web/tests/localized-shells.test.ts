import { readFileSync } from "node:fs";
import { resolve } from "node:path";
import { pathToFileURL } from "node:url";
import { describe, expect, it } from "vitest";
import { LOCALES } from "../src/lib/i18n/locales";
import { SHELL_TEXTS, localizeShell, localizedShells } from "../scripts/localized-shells";

// vitest runs from frontend/web
const html = readFileSync("index.html", "utf8");
const textsOf = (code: string) => JSON.parse(readFileSync(`src/lib/i18n/screens/landing/${code}.json`, "utf8")) as Record<string, string>;
const others = LOCALES.filter(l => l.code !== "en");
const attr = (page: string, name: string) => new RegExp(`<meta (?:name|property)="${name}" content="([^"]*)"`).exec(page)?.[1];
const title = (page: string) => /<title>([^<]*)<\/title>/.exec(page)?.[1];

describe("a translated app shell per language (link previews and search engines that don't run scripts)", () => {
  it("index.html carries the English texts the copies are made from", () => {
    expect(title(html)).toBe(SHELL_TEXTS.title.join(""));
    expect(attr(html, "og:title")).toBe(SHELL_TEXTS.heading.join(""));
    expect(attr(html, "description")).toBe(SHELL_TEXTS.description.join(""));
    expect(attr(html, "og:description")).toBe(SHELL_TEXTS.description.join(""));
  });

  it("every other language gets its own language, direction, title and descriptions", () => {
    for (const locale of others) {
      const texts = textsOf(locale.code), page = localizeShell(html, locale.code, locale.dir, texts);
      expect(page).toContain(`<html lang="${locale.code}" dir="${locale.dir}"`);
      expect(title(page)).toBe(`TrackCal — ${texts["Food · Movement · Sleep · Habits"]}`);
      expect(attr(page, "og:title")).toBe(`TrackCal — ${texts["Feel better,"]} ${texts["one small win at a time."]}`);
      expect(attr(page, "description")).toBe(texts[SHELL_TEXTS.description[0]]);
      expect(attr(page, "og:description")).toBe(texts[SHELL_TEXTS.description[0]]);
      // Everything else (scripts, styles, the first screen) stays exactly as in the English shell.
      expect(page.split("\n")).toHaveLength(html.split("\n").length);
      expect(page.slice(page.indexOf("<body"))).toBe(html.slice(html.indexOf("<body")));
    }
    expect(localizeShell(html, "ar", "rtl", textsOf("ar"))).toContain('<html lang="ar" dir="rtl"');
  });

  it("points og:url at the language's own address when the site is known", () => {
    const withUrl = html.replace('<meta property="og:image"', '<meta property="og:url" content="https://trackcal.example.com/" />\n    <meta property="og:image"');
    const page = localizeShell(withUrl, "ta", "ltr", textsOf("ta"), "https://trackcal.example.com");
    expect(attr(page, "og:url")).toBe("https://trackcal.example.com/?lang=ta");
    expect(attr(localizeShell(html, "ta", "ltr", textsOf("ta")), "og:url")).toBeUndefined();
  });

  it("escapes translated text and falls back to English for a missing one", () => {
    const page = localizeShell(html, "xx", "ltr", { "Food · Movement · Sleep · Habits": 'Food "&" <more>' });
    expect(title(page)).toBe("TrackCal — Food &quot;&amp;&quot; &lt;more&gt;");
    expect(attr(page, "description")).toBe(SHELL_TEXTS.description[0]);
  });

  it("refuses to write a copy if index.html lost a tag it translates", () => {
    expect(() => localizeShell(html.replace(/<title>[^<]*<\/title>/, ""), "hi", "ltr", textsOf("hi"))).toThrow(/title/);
  });

  it("the build writes index.<code>.html for the 16 other languages from the built shell", () => {
    const plugin = localizedShells(pathToFileURL(resolve("src/lib/i18n/screens/landing") + "/"));
    const emitted: Array<{ fileName: string; source: string }> = [];
    const generate = plugin.generateBundle as unknown as (this: unknown, options: unknown, bundle: unknown) => void;
    generate.call({ emitFile: (file: { fileName: string; source: string }) => emitted.push(file) }, {}, { "index.html": { type: "asset", source: html } });
    expect(emitted.map(f => f.fileName).sort()).toEqual(others.map(l => `index.${l.code}.html`).sort());
    expect(emitted.find(f => f.fileName === "index.ur.html")!.source).toContain('<html lang="ur" dir="rtl"');
    expect(readFileSync("vite.config.ts", "utf8")).toMatch(/localePreload\(\), socialMeta\(\), localizedShells\(\)/);
  });

  it("the web server sends that copy for ?lang=<code>, before the usual fallback to the shell", () => {
    const caddy = readFileSync("Caddyfile", "utf8");
    for (const name of ["@translated_home", "@translated_route"]) {
      const block = new RegExp(`${name} \\{([\\s\\S]*?)\\r?\\n\\t\\}`).exec(caddy)?.[1] ?? "";   // up to the block's closing brace
      expect(block).toContain("vars_regexp lang {query.lang} ^[a-z]{2}$");
      expect(block).toContain("file /index.{query.lang}.html");
      expect(caddy).toContain(`rewrite ${name} /index.{query.lang}.html`);
      expect(caddy.indexOf(`rewrite ${name}`)).toBeLessThan(caddy.indexOf("try_files {path} /index.html"));
    }
    expect(caddy).toMatch(/@translated_home \{\s*path \/\r?\n/);
    expect(caddy).toMatch(/@translated_route \{\s*not file \{path\}\r?\n/);
  });
});
