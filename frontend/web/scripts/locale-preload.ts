// Starts downloading the translation catalog together with the app's code, not after it (build only; see vite.config.ts).
// Without this, the catalog request waits until the main script has downloaded and run initI18n (src/lib/i18n/index.ts): one more
// round trip before the first screen for everyone who doesn't use English. The security policy forbids inline scripts, so a tiny
// script file (hashed name) picks the language the same way detectLocale() does (saved choice, ?lang=, browser) and adds <link rel="modulepreload"> for it.
// tests/locale-preload.test.ts checks that the choice matches detectLocale() and that the build wires it up.
import type { Plugin } from "vite";

export const STORAGE_KEY = "trackcal:locale";   // LANGUAGE_STORAGE_KEY in src/lib/i18n/index.ts (the test keeps them equal)

/** The browser script: catalogs maps a language code to its chunk's URL. English ("en") has no catalog, so it preloads nothing. */
export function preloadScript(catalogs: Record<string, string>): string {
  return `(function(){var m=${JSON.stringify(catalogs)},k=${JSON.stringify(STORAGE_KEY)},c=null,s=null;` +
    `try{s=localStorage.getItem(k)}catch(e){}` +
    `var q=null;try{q=new URLSearchParams(location.search).get("lang")}catch(e){}` +
    `if(s==="en"||m.hasOwnProperty(s))c=s;else if(q==="en"||m.hasOwnProperty(q))c=q;else{var l=[].concat(navigator.languages||[],navigator.language);` +
    `for(var i=0;i<l.length;i++){var b=String(l[i]||"").toLowerCase().split("-")[0];if(b==="en"||m.hasOwnProperty(b)){c=b;break}}}` +
    `if(c&&m.hasOwnProperty(c)){var n=document.createElement("link");n.rel="modulepreload";n.href=m[c];document.head.appendChild(n)}})();\n`;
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
      const ref = this.emitFile({ type: "asset", name: "locale-preload.js", source: preloadScript(catalogs) });
      page.source = String(page.source).replace("</head>", `  <script src="/${this.getFileName(ref)}" async></script>\n  </head>`);
    },
  };
}
