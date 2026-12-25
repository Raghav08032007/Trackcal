// Starts downloading the translation catalog together with the app's code, not after it (build only; see vite.config.ts).
// Without this, the catalog request waits until the main script has downloaded and run initI18n (src/lib/i18n/index.ts): one more
// round trip before the first screen for everyone who doesn't use English. The security policy forbids inline scripts, so a tiny
// script file (hashed name) picks the language the same way detectLocale() does (saved choice, ?lang=, browser) and adds <link rel="modulepreload"> for it.
// On the home page it also starts the landing page's files (code, stylesheet, texts) for a device that has never used TrackCal,
// the visitors components/home-gate.tsx shows that page to; otherwise they would only start once the app's code has run.
// tests/locale-preload.test.ts checks that the choice matches detectLocale() and that the build wires it up.
import type { Plugin } from "vite";

export const STORAGE_KEY = "trackcal:locale";   // LANGUAGE_STORAGE_KEY in src/lib/i18n/index.ts (the test keeps them equal)

/** Keys that don't make a device "returning" (home-gate.tsx uses the same rule to start the dashboard instead). */
export const FIRST_VISIT_KEYS = "^trackcal:(locale|appearance|theme)$";

/** The landing page's files: its code and the chunks it imports, its stylesheets, and its texts per language. */
export type LandingFiles = { js: string[]; css: string[]; texts: Record<string, string> };

/** The browser script: catalogs maps a language code to its chunk's URL. English ("en") has no catalog, so it preloads nothing. */
export function preloadScript(catalogs: Record<string, string>, landing?: LandingFiles): string {
  return `(function(){var m=${JSON.stringify(catalogs)},k=${JSON.stringify(STORAGE_KEY)},c=null,s=null;` +
    `function a(r,h,t){var n=document.createElement("link");n.rel=r;n.href=h;if(t)n.as=t;n.crossOrigin="";document.head.appendChild(n)}` +
    `try{s=localStorage.getItem(k)}catch(e){}` +
    `var q=null;try{q=new URLSearchParams(location.search).get("lang")}catch(e){}` +
    `if(s==="en"||m.hasOwnProperty(s))c=s;else if(q==="en"||m.hasOwnProperty(q))c=q;else{var l=[].concat(navigator.languages||[],navigator.language);` +
    `for(var i=0;i<l.length;i++){var b=String(l[i]||"").toLowerCase().split("-")[0];if(b==="en"||m.hasOwnProperty(b)){c=b;break}}}` +
    `if(c&&m.hasOwnProperty(c))a("modulepreload",m[c]);` +
    (landing ? `var L=${JSON.stringify(landing)},f=new RegExp(${JSON.stringify(FIRST_VISIT_KEYS)}),r=/[?&]mealIdea(=|&|$)/.test(location.search);` +
      `if(location.pathname==="/"&&!r){try{for(var j=0;j<localStorage.length;j++){var x=localStorage.key(j)||"";if(x.indexOf("trackcal:")===0&&!f.test(x)){r=true;break}}}catch(e){r=true}` +
      `if(!r){for(var u=0;u<L.js.length;u++)a("modulepreload",L.js[u]);for(var v=0;v<L.css.length;v++)a("preload",L.css[v],"style");if(c&&L.texts.hasOwnProperty(c))a("modulepreload",L.texts[c])}}` : "") +
    `})();\n`;
}

/** The landing page chunk, every chunk it imports (except the app's entry, already loading) and their stylesheets. */
export function landingFiles(bundle: Record<string, { type: string; fileName: string; facadeModuleId?: string | null; imports?: string[]; isEntry?: boolean; viteMetadata?: { importedCss?: Set<string> } }>): LandingFiles | undefined {
  const chunks = Object.values(bundle).filter(f => f.type === "chunk");
  const page = chunks.find(f => /[\\/]components[\\/]landing-page\.tsx$/.test(f.facadeModuleId ?? ""));
  if (!page) return undefined;
  const js: string[] = [], css = new Set<string>(), seen = new Set<string>();
  const visit = (name: string) => {
    const chunk = bundle[name];
    if (!chunk || chunk.type !== "chunk" || chunk.isEntry || seen.has(name)) return;
    seen.add(name); js.push(`/${chunk.fileName}`);
    chunk.viteMetadata?.importedCss?.forEach(file => css.add(`/${file}`));
    chunk.imports?.forEach(visit);
  };
  visit(page.fileName);
  const texts: Record<string, string> = {};
  for (const chunk of chunks) { const code = /[\\/]screens[\\/]landing[\\/]([a-z]{2})\.json$/.exec(chunk.facadeModuleId ?? "")?.[1]; if (code) texts[code] = `/${chunk.fileName}`; }
  return { js, css: [...css], texts };
}

export function localePreload(): Plugin {
  return {
    name: "trackcal-locale-preload",
    apply: "build",
    enforce: "post",
    generateBundle(_options, bundle) {
      const catalogs: Record<string, string> = {};
      for (const file of Object.values(bundle)) {
        const code = file.type === "chunk" && /[\\/]i18n[\\/]messages[\\/]([a-z]{2})\.json$/.exec(file.facadeModuleId ?? "")?.[1];
        if (code) catalogs[code] = `/${file.fileName}`;
      }
      const page = bundle["index.html"];
      if (!page || page.type !== "asset" || !Object.keys(catalogs).length) return;
      const ref = this.emitFile({ type: "asset", name: "locale-preload.js", source: preloadScript(catalogs, landingFiles(bundle as Parameters<typeof landingFiles>[0])) });
      page.source = String(page.source).replace("</head>", `  <script src="/${this.getFileName(ref)}" async></script>\n  </head>`);
    },
  };
}
