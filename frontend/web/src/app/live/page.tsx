// A live location link (Phase 12), opened by a trusted contact without signing in. Shows where the person is, how far they've gone
// and when the position last updated. Refreshes every 15 seconds while the activity is going.
import { t, msg } from "@/lib/i18n";
import { useEffect, useState } from "react";
import { useParams } from "react-router";
import { StreetMap } from "@/components/street-map";
import { sportTitle } from "@/lib/activities";
import { clock, distanceText, liveView, type LatLon, type LiveView } from "@/lib/outdoors";

export const metadata = { title: msg("TrackCal — Live location") };

export default function Page() {
  const { token = "" } = useParams();
  const [view, setView] = useState<LiveView | null>(null), [gone, setGone] = useState(false), [error, setError] = useState(""), [, tick] = useState(0);
  useEffect(() => {
    let live = true, timer = 0;
    const load = async () => {
      try { const v = await liveView(token); if (!live) return; setView(v); setError(""); if (v.status !== "finished") timer = window.setTimeout(load, 15000); }
      catch (f) { if (!live) return; if ((f as { status?: number }).status === 404) setGone(true); else { setError(t("Can't reach TrackCal right now. Trying again…")); timer = window.setTimeout(load, 20000); } }
    };
    void load();
    const clockTimer = window.setInterval(() => tick(n => n + 1), 5000);
    return () => { live = false; clearTimeout(timer); clearInterval(clockTimer); };
  }, [token]);
  if (gone) return <main className="account-page live-page"><section className="account-card"><h1>{t("This live link has ended")}</h1><p>{t("Live links stop working an hour after the activity ends, or as soon as the person stops sharing.")}</p></section></main>;
  if (!view) return <main className="account-loading">{error || t("Loading…")}</main>;
  const trail = view.trail.map(p => [p[0], p[1]] as LatLon), last = trail[trail.length - 1];
  const since = view.updated_at ? Math.max(0, Math.round((Date.now() - new Date(view.updated_at).getTime()) / 1000)) : null;
  const status = view.status === "finished" ? t("Finished") : view.status === "waiting" ? t("Waiting for the first position") : view.status === "quiet" ? t("No update for a while") : view.progress?.paused ? t("Paused") : t("Moving");
  return <main className="wellness-page live-page">
    <section className="camera-intro outdoors-hero"><span className="eyebrow">{t("LIVE LOCATION")}</span><h1>{t("{name} is out for a {sport}", { name: view.name, sport: sportTitle(view.sport).toLowerCase() })}</h1>
      <p className="live-status" data-status={view.status}><span aria-hidden="true" /> {status}{since !== null && <> · {t("updated {time} ago", { time: clock(since) })}</>}</p></section>
    {error && <p role="alert" className="camera-alert">{error}</p>}
    <section className="account-card">
      {last ? <StreetMap lines={[{ points: trail, tone: "trail" }]} markers={[{ at: last, kind: "me" }]} streets label={t("Where {name} is", { name: view.name })} height={380} follow={last} />
        : <p>{t("The map appears as soon as their phone sends its first position.")}</p>}
      {view.progress && <div className="gps-stats"><div><strong>{distanceText(view.progress.distance_m)}</strong><small>{t("so far")}</small></div><div><strong>{clock(view.progress.elapsed_s)}</strong><small>{t("time")}</small></div><div><strong>±{view.progress.accuracy_m} m</strong><small>{t("GPS")}</small></div></div>}
      {last && <p className="rep-replay-note"><a href={`https://www.openstreetmap.org/?mlat=${last[0]}&mlon=${last[1]}#map=17/${last[0]}/${last[1]}`} target="_blank" rel="noreferrer">{t("Open this position in a map app")}</a></p>}
    </section>
    <p className="rep-replay-note live-privacy">{t("{name} shared this link with you. It shows only this activity and stops working an hour after it ends. If you are worried, call them, or your local emergency number.", { name: view.name })}</p>
  </main>;
}
