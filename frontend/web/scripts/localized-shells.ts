/** Link previews (WhatsApp, Facebook, LinkedIn, X) and most search engines read a page's HTML without running its scripts, so a
 *  shared ?lang=hi link would show the English title and description. The build writes one copy of the app shell per language
 *  (index.<code>.html) with the page language, direction, title and descriptions translated, and the Caddyfile serves that copy
 *  whenever an address carries ?lang=<code>. The app itself is unchanged: it still picks its language as detectLocale() does.
 *  The texts are the landing page's own (src/lib/i18n/screens/landing, written by scripts/i18n/screens/landing.py), so the
 *  preview says what the page says. tests/localized-shells.test.ts checks the copies and the Caddyfile rule. */
import { readFileSync } from "node:fs";
import type { Plugin } from "vite";
import { LOCALES } from "../src/lib/i18n/locales";

/** The English source of each text; index.html carries exactly these, so every copy is made the same way. */
export const SHELL_TEXTS = {
  title: ["TrackCal — ", "Food · Movement · Sleep · Habits"],
  heading: ["TrackCal — ", "Feel better,", " ", "one small win at a time."],
  description: ["Log Indian and international meals in a tap, train with a coach that counts your reps through the camera, and build habits that last, in your own language."],
} as const;

const escape = (text: string) => text.replace(/&/g, "&amp;").replace(/"/g, "&quot;").replace(/</g, "&lt;").replace(/>/g, "&gt;");
// The separators ("TrackCal — ", " ") have no translation and stay as they are; a missing text falls back to English, as t() does.
const say = (parts: readonly string[], texts: Record<string, string>) => parts.map(part => texts[part] ?? part).join("");

/** The shell as English visitors get it, with every text swapped for its translation. Throws if index.html no longer has a tag
 *  this relies on, so a change there can't quietly leave a language with English previews. */
export function localizeShell(html: string, code: string, dir: "ltr" | "rtl", texts: Record<string, string>, origin: string | null = null): string {
  const title = escape(say(SHELL_TEXTS.title, texts)), heading = escape(say(SHELL_TEXTS.heading, texts)), description = escape(say(SHELL_TEXTS.description, texts));
  const swaps: Array<[RegExp, string]> = [
    [/<html lang="en"/, `<html lang="${code}" dir="${dir}"`],
    [/<title>[^<]*<\/title>/, `<title>${title}</title>`],
    [/(<meta name="description" content=")[^"]*(")/, `$1${description}$2`],
    [/(<meta property="og:title" content=")[^"]*(")/, `$1${heading}$2`],
    [/(<meta property="og:description" content=")[^"]*(")/, `$1${description}$2`],
  ];
  if (origin) swaps.push([/(<meta property="og:url" content=")[^"]*(")/, `$1${origin}/?lang=${code}$2`]);
  return swaps.reduce((out, [pattern, value]) => {
    if (!pattern.test(out)) throw new Error(`localized shell (${code}): index.html has no match for ${pattern}`);
    return out.replace(pattern, value);
  }, html);
}

export function localizedShells(textsDir = new URL("../src/lib/i18n/screens/landing/", import.meta.url)): Plugin {
  return {
    name: "trackcal-localized-shells",
    apply: "build",
    enforce: "post",   // after localePreload, so each copy also carries its script tag
    generateBundle(_options, bundle) {
      const page = bundle["index.html"];
      if (!page || page.type !== "asset") return;
      const html = String(page.source), origin = /<meta property="og:url" content="([^"/]+\/\/[^"/]+)\//.exec(html)?.[1] ?? null;
      for (const locale of LOCALES) {
        if (locale.code === "en") continue;
        const texts = JSON.parse(readFileSync(new URL(`${locale.code}.json`, textsDir), "utf8")) as Record<string, string>;
        this.emitFile({ type: "asset", fileName: `index.${locale.code}.html`, source: localizeShell(html, locale.code, locale.dir, texts, origin) });
      }
    },
  };
}
