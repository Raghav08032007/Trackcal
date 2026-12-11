// "How is TrackCal for you?" (Phase 20). Shown on Today only when the server says so: an adult, a week in, three days of
// meals logged, not asked recently. On Android every answer gets the same Play Store link, whatever the stars (Google Play
// forbids asking only happy people to review).
import { t, msg } from "@/lib/i18n";
import { useEffect, useState } from "react";
import { Star, X } from "lucide-react";
import { PLAY_STORE, launch, type RatingResult } from "@/lib/launch";
import { inAndroidApp } from "@/lib/health-sync";

const WORDS = [msg("Poor"), msg("Not great"), msg("Okay"), msg("Good"), msg("Excellent")];

export function RatingCard() {
  const [ask, setAsk] = useState(false);
  const [stars, setStars] = useState(0);
  const [hover, setHover] = useState(0);
  const [comment, setComment] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [done, setDone] = useState<RatingResult | null>(null);
  useEffect(() => { let live = true; launch<{ ask: boolean }>("rating-prompt").then(r => { if (live) setAsk(r.ask); }).catch(() => {}); return () => { live = false; }; }, []);
  if (!ask) return null;

  const platform = inAndroidApp() ? "android" : "web";
  async function send(value: number | null) {
    setBusy(true); setError("");
    try {
      const result = await launch<RatingResult>("ratings", "POST", { stars: value, comment: value && comment.trim() ? comment.trim() : null, platform });
      if (value === null) setAsk(false); else setDone(result);
    } catch (err) { setError(err instanceof Error ? t(err.message) : t("Could not save. Nothing was changed.")); }
    finally { setBusy(false); }
  }

  if (done) return <section className="ds-card rating-card is-done" role="status" aria-live="polite">
    <button className="rating-close" type="button" aria-label={t("Close")} onClick={() => setAsk(false)}><X size={18} /></button>
    <h2>{t("Thank you")}</h2>
    <p>{(done.stars ?? 0) >= 4 ? t("Glad it helps. We read every note.") : t("Thank you for telling us. We read every note and fix what we can.")}</p>
    {done.store && <a className="ds-btn" href={PLAY_STORE} target="_blank" rel="noopener noreferrer">{t("Review on Google Play")}</a>}
  </section>;

  const shown = hover || stars;
  return <section className="ds-card rating-card" aria-labelledby="rating-title">
    <h2 id="rating-title">{t("How is TrackCal for you so far?")}</h2>
    <div className="rating-stars" role="radiogroup" aria-label={t("Your rating")} onMouseLeave={() => setHover(0)}>
      {[1, 2, 3, 4, 5].map(n => <button key={n} type="button" role="radio" aria-checked={stars === n} aria-label={t("{n} of 5 — {word}", { n, word: t(WORDS[n - 1]) })}
        className={n <= shown ? "is-lit" : ""} onMouseEnter={() => setHover(n)} onFocus={() => setHover(n)} onBlur={() => setHover(0)} onClick={() => setStars(n)}>
        <Star size={30} aria-hidden="true" /></button>)}
    </div>
    <p className="rating-word" aria-hidden="true">{shown ? t(WORDS[shown - 1]) : " "}</p>
    {stars > 0 && <label className="rating-note">{stars >= 4 ? t("What do you like most? (optional)") : t("What should we fix first? (optional)")}
      <textarea rows={2} maxLength={1000} value={comment} onChange={e => setComment(e.target.value)} /></label>}
    {error && <p className="form-error" role="alert">{error}</p>}
    <div className="rating-actions">
      <button className="ds-btn ds-btn-primary" type="button" disabled={!stars || busy} onClick={() => send(stars)}>{t("Send")}</button>
      <button className="ds-btn ds-btn-ghost" type="button" disabled={busy} onClick={() => send(null)}>{t("Not now")}</button>
    </div>
  </section>;
}
