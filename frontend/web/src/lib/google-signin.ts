// Phase 14, Sign in with Google: loads Google Identity Services (GIS) only on the pages that show the button, draws Google's own
// button and offers One Tap. Google hands back an ID token ("credential"); the server checks it (backend/services/google_signin.py)
// and the session goes into the usual HttpOnly cookies. The client ID is public; it comes from /api/account/signup-config.
import { locale } from "@/lib/i18n";

export const GIS_SRC = "https://accounts.google.com/gsi/client";

type Button = { type?: "standard" | "icon"; theme?: "outline" | "filled_blue" | "filled_black"; size?: "large" | "medium" | "small";
  text?: "signin_with" | "signup_with" | "continue_with"; shape?: "pill" | "rectangular"; width?: number; locale?: string; logo_alignment?: "left" | "center" };
export type Gis = { accounts: { id: {
  initialize(options: { client_id: string; callback: (response: { credential?: string }) => void; context?: "signin" | "signup" | "use";
    ux_mode?: "popup"; auto_select?: boolean; cancel_on_tap_outside?: boolean; itp_support?: boolean; use_fedcm_for_prompt?: boolean;
    use_fedcm_for_button?: boolean }): void;
  renderButton(parent: HTMLElement, options: Button): void;
  prompt(): void;
  cancel(): void;
  disableAutoSelect(): void;
} } };
declare global { interface Window { google?: Gis } }

let loading: Promise<Gis> | null = null;

/** Adds Google's script once; a failed load can be retried (it is forgotten). */
export function loadGoogle(): Promise<Gis> {
  if (window.google?.accounts?.id) return Promise.resolve(window.google);
  loading ??= new Promise<Gis>((resolve, reject) => {
    const script = document.createElement("script");
    script.src = GIS_SRC; script.async = true;
    script.onload = () => window.google?.accounts?.id ? resolve(window.google) : (loading = null, reject(new Error("Google sign-in did not start")));
    script.onerror = () => { loading = null; script.remove(); reject(new Error("Google sign-in could not load")); };
    document.head.appendChild(script);
  });
  return loading;
}

/** Google's button speaks the app's language: our codes are Google's, except Portuguese, which is Brazil's in TrackCal. */
export const googleLocale = (code: string = locale()) => code === "pt" ? "pt-BR" : code;

/** Google's button is 200 to 400 px wide; it fills its box within that. */
export const buttonWidth = (box: number) => Math.round(Math.max(200, Math.min(400, box || 320)));

