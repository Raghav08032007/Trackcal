/** Link previews need absolute addresses: Facebook, WhatsApp, LinkedIn and X ignore a site-relative og:image. The domain is only
 *  known at deploy time, so compose passes SITE_URL (https://$APP_DOMAIN) to the web build; without it the relative tags stay. */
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

export function socialMeta() {
  return {
    name: "trackcal-social-meta",
    apply: "build" as const,
    transformIndexHtml: (html: string) => absoluteSocialMeta(html, process.env.SITE_URL),
  };
}
