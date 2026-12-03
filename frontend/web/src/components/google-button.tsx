// Phase 14: Google's own "Sign in with Google" button (Google requires its button to be drawn by its script), plus One Tap on the
// sign-in and sign-up pages. Hands the ID token to onCredential; the caller sends it to the server.
import { t } from "@/lib/i18n";
import { useEffect, useRef, useState } from "react";
import { buttonWidth, googleLocale, loadGoogle } from "@/lib/google-signin";

type Props = { clientId: string; context: "signin" | "signup" | "use"; oneTap?: boolean; onCredential: (credential: string) => void };

export function GoogleButton({ clientId, context, oneTap = false, onCredential }: Props) {
  const box = useRef<HTMLDivElement>(null), latest = useRef(onCredential);
  const [failed, setFailed] = useState(false), [ready, setReady] = useState(false);
  useEffect(() => { latest.current = onCredential; });
  useEffect(() => {
    let live = true, started: Awaited<ReturnType<typeof loadGoogle>> | null = null;
    loadGoogle().then(google => {
      if (!live || !box.current) return;
      started = google;
      google.accounts.id.initialize({ client_id: clientId, context, ux_mode: "popup", auto_select: false, cancel_on_tap_outside: true, itp_support: true,
        use_fedcm_for_prompt: true, use_fedcm_for_button: true, callback: response => { if (response.credential) latest.current(response.credential); } });
      google.accounts.id.renderButton(box.current, { type: "standard", size: "large", shape: "pill", logo_alignment: "center",
        theme: document.documentElement.dataset.theme === "dark" ? "filled_black" : "outline",
        text: context === "signup" ? "signup_with" : context === "use" ? "continue_with" : "signin_with",
        width: buttonWidth(box.current.clientWidth), locale: googleLocale() });
      setReady(true);
      if (oneTap) google.accounts.id.prompt();
    }).catch(() => { if (live) setFailed(true); });
    return () => { live = false; started?.accounts.id.cancel(); };
  }, [clientId, context, oneTap]);
  return <div className="google-signin" data-ready={ready || undefined}>
    <div ref={box} className="google-signin-button" />
    {failed && <p className="account-fine" role="status">{t("Google sign-in could not load. Check your connection, or use your email and password.")}</p>}
  </div>;
}
