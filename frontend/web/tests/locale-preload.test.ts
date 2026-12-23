// The build adds a tiny script that preloads the translation catalog with the app's code (scripts/locale-preload.ts). It must pick
// the same language as detectLocale(), or it downloads a catalog the app won't use and the right one still comes late.
import { describe, it, expect, afterEach, vi } from "vitest";
import fs from "node:fs";
import { preloadScript, STORAGE_KEY } from "../scripts/locale-preload";
import { detectLocale, LANGUAGE_STORAGE_KEY } from "@/lib/i18n";
import { LOCALES } from "@/lib/i18n/locales";

const catalogs = Object.fromEntries(LOCALES.filter(l => l.code !== "en").map(l => [l.code, `/assets/${l.code}-abc123.js`]));
const run = () => {
  document.head.querySelectorAll("link[rel=modulepreload]").forEach(n => n.remove());
  new Function(preloadScript(catalogs))();
  const links = [...document.head.querySelectorAll<HTMLLinkElement>("link[rel=modulepreload]")];
  return links.map(n => n.getAttribute("href"));
};
const browser = (languages: string[] | undefined, language: string) => {
  vi.spyOn(navigator, "languages", "get").mockReturnValue(languages as readonly string[]);
  vi.spyOn(navigator, "language", "get").mockReturnValue(language);
};

afterEach(() => { vi.restoreAllMocks(); localStorage.clear(); history.replaceState(null, "", "/"); });

describe("preloading the translation catalog", () => {
  it("uses the same storage key as the app", () => expect(STORAGE_KEY).toBe(LANGUAGE_STORAGE_KEY));

  it("every language but English has a catalog file the build can find", () => {
    for (const code of Object.keys(catalogs)) expect(fs.existsSync(`src/lib/i18n/messages/${code}.json`), code).toBe(true);
  });

  const cases: Array<[string, string | null, string[] | undefined, string, string, string?]> = [
    ["a language chosen before", "ta", ["en-US"], "en-US", "ta"],
    ["English chosen before, Hindi browser", "en", ["hi-IN"], "hi-IN", "en"],
    ["a browser language with a region", null, ["pt-BR", "en"], "pt-BR", "pt"],
    ["the first language we speak", null, ["xx", "ja-JP", "mr-IN", "hi"], "xx", "mr"],
    ["English before a language we speak", null, ["en-GB", "hi-IN"], "en-GB", "en"],
    ["only navigator.language", null, undefined, "bn-IN", "bn"],
    ["a saved value we don't know", "zz", ["te-IN"], "te-IN", "te"],
    ["nothing we speak", null, ["ja", "ko"], "ja", "en"],
    ["a language in the address", null, ["en-US"], "en-US", "ta", "?lang=ta"],
    ["English in the address, Hindi browser", null, ["hi-IN"], "hi-IN", "en", "?lang=en"],
    ["a saved choice before the address", "bn", ["en-US"], "en-US", "bn", "?lang=ta"],
    ["an address language we don't know", null, ["te-IN"], "te-IN", "te", "?lang=zz"],
    ["the address among other parameters", null, ["en"], "en", "ar", "?ref=share&lang=ar"],
  ];
  for (const [name, saved, languages, language, code, query] of cases) it(`picks what the app picks: ${name}`, () => {
    if (saved) localStorage.setItem(LANGUAGE_STORAGE_KEY, saved);
    if (query) history.replaceState(null, "", `/${query}`);
    browser(languages, language);
    const expected = detectLocale();
    expect(expected).toBe(code);
    expect(run()).toEqual(expected === "en" ? [] : [catalogs[expected]]);
  });

  it("still works when storage is blocked", () => {
    vi.spyOn(Storage.prototype, "getItem").mockImplementation(() => { throw new Error("blocked"); });
    browser(["id-ID"], "id-ID");
    expect(run()).toEqual([catalogs.id]);
  });

  it("never saves the address's language", () => {
    history.replaceState(null, "", "/?lang=ta");
    expect(detectLocale()).toBe("ta");
    expect(localStorage.getItem(LANGUAGE_STORAGE_KEY)).toBeNull();
  });
});
