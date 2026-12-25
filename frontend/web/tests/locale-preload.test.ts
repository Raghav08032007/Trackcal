// The build adds a tiny script that preloads the translation catalog with the app's code (scripts/locale-preload.ts). It must pick
// the same language as detectLocale(), or it downloads a catalog the app won't use and the right one still comes late.
import { describe, it, expect, afterEach, vi } from "vitest";
import fs from "node:fs";
import { FIRST_VISIT_KEYS, landingFiles, preloadScript, STORAGE_KEY, type LandingFiles } from "../scripts/locale-preload";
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

describe("starting the landing page's files for a first-time visitor on the home page", () => {
  const landing: LandingFiles = { js: ["/assets/landing-page-a1.js", "/assets/gauge-b2.js"], css: ["/assets/landing-page-c3.css"], texts: { hi: "/assets/hi-d4.js", ta: "/assets/ta-e5.js" } };
  const links = () => {
    document.head.querySelectorAll("link[rel=modulepreload], link[rel=preload]").forEach(n => n.remove());
    new Function(preloadScript(catalogs, landing))();
    return [...document.head.querySelectorAll<HTMLLinkElement>("link[rel=modulepreload], link[rel=preload]")].map(n => `${n.rel}${n.as ? ":" + n.as : ""} ${n.getAttribute("href")}`);
  };
  const landingLinks = ["modulepreload /assets/landing-page-a1.js", "modulepreload /assets/gauge-b2.js", "preload:style /assets/landing-page-c3.css"];

  it("adds its code, stylesheet and texts in the visitor's language, beside the catalog", () => {
    browser(["hi-IN"], "hi-IN");
    expect(links()).toEqual([`modulepreload ${catalogs.hi}`, ...landingLinks, "modulepreload /assets/hi-d4.js"]);
    browser(["en-US"], "en-US");
    expect(links()).toEqual(landingLinks);   // English texts are built in
  });

  it("a language choice alone still counts as a first visit", () => {
    localStorage.setItem(LANGUAGE_STORAGE_KEY, "ta"); localStorage.setItem("trackcal:appearance", "dark");
    expect(links()).toEqual([`modulepreload ${catalogs.ta}`, ...landingLinks, "modulepreload /assets/ta-e5.js"]);
  });

  it("skips them on other pages, on shared meal ideas, for devices that used TrackCal before, and when storage is blocked", () => {
    browser(["en-US"], "en-US");
    history.replaceState(null, "", "/login"); expect(links()).toEqual([]);
    history.replaceState(null, "", "/?mealIdea=poha"); expect(links()).toEqual([]);
    history.replaceState(null, "", "/"); localStorage.setItem("trackcal:explore", "1"); expect(links()).toEqual([]);
    localStorage.clear(); vi.spyOn(Storage.prototype, "key").mockImplementation(() => { throw new Error("blocked"); });
    vi.spyOn(Storage.prototype, "length", "get").mockReturnValue(1);
    expect(links()).toEqual([]);
  });

  it("uses the same first-visit rule as the home page's gate", () => {
    expect(fs.readFileSync("src/components/home-gate.tsx", "utf8")).toContain(`/${FIRST_VISIT_KEYS}/`);
  });

  it("finds the landing chunk, what it imports (not the app's entry), its stylesheets and its texts in the bundle", () => {
    const chunk = (fileName: string, facadeModuleId: string | null, extra: object = {}) => ({ type: "chunk", fileName, facadeModuleId, ...extra });
    const bundle = {
      "assets/index-1.js": chunk("assets/index-1.js", "/app/src/main.tsx", { isEntry: true }),
      "assets/landing-page-2.js": chunk("assets/landing-page-2.js", "/app/src/components/landing-page.tsx", { imports: ["assets/index-1.js", "assets/gauge-3.js"], viteMetadata: { importedCss: new Set(["assets/landing-page-4.css"]) } }),
      "assets/gauge-3.js": chunk("assets/gauge-3.js", null, { imports: ["assets/index-1.js"] }),
      "assets/hi-5.js": chunk("assets/hi-5.js", "/app/src/lib/i18n/screens/landing/hi.json"),
      "assets/hi-6.js": chunk("assets/hi-6.js", "/app/src/lib/i18n/messages/hi.json"),
      "index.html": { type: "asset", fileName: "index.html" },
    };
    expect(landingFiles(bundle)).toEqual({ js: ["/assets/landing-page-2.js", "/assets/gauge-3.js"], css: ["/assets/landing-page-4.css"], texts: { hi: "/assets/hi-5.js" } });
    expect(landingFiles({ "index.html": { type: "asset", fileName: "index.html" } })).toBeUndefined();
  });
});
