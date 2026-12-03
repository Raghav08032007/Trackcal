// Your heatmap (Phase 12): every route you've recorded on one map. Lines are drawn faint, so streets you return to glow brighter.
import { t, msg } from "@/lib/i18n";
import { useEffect, useState } from "react";
import Link from "@/lib/navigation";
import { useAccount } from "@/components/account-session";
import { StreetMap, StreetsToggle } from "@/components/street-map";
import { SPORTS, type Sport } from "@/lib/activities";
import { outdoors, setStreets, streetsOn, type LatLon } from "@/lib/outdoors";

export const metadata = { title: msg("TrackCal — Heatmap") };
type Heat = { lines: { sport: Sport; points: LatLon[] }[]; activities: number };

export default function Page() {
  const { ready, user } = useAccount();
  if (!ready) return <main className="account-loading">{t("Loading…")}</main>;
  if (!user) return <main className="account-page"><section className="account-card"><h1>{t("Your heatmap")}</h1><p>{t("Sign in to see every route you've recorded on one map.")}</p><Link className="account-primary" href="/login?next=/heatmap">{t("Sign in")}</Link></section></main>;
  return <Heatmap />;
}

function Heatmap() {
  const [sport, setSport] = useState<Sport | "">(""), [heat, setHeat] = useState<Heat | null>(null), [error, setError] = useState(""), [streets, setOn] = useState(streetsOn);
  useEffect(() => { let live = true; setError(""); outdoors<Heat>("heatmap" + (sport ? `?sport=${sport}` : "")).then(h => { if (live) setHeat(h); }).catch(f => { if (live) setError(f instanceof Error ? f.message : t("Could not load your heatmap.")); }); return () => { live = false; }; }, [sport]);
  const lines = heat?.lines ?? [];
  return <main className="wellness-page heatmap-page">
    <section className="camera-intro outdoors-hero"><span className="eyebrow">{t("OUTDOORS")}</span><h1>{t("Your heatmap")}</h1><p>{t("Every route you've recorded, on one map. The streets you return to glow brighter. Only you can see it.")}</p></section>
    {error && <p role="alert" className="camera-alert">{error}</p>}
    <div className="segmented activity-filter" role="group" aria-label={t("Sport")}><button type="button" aria-pressed={sport === ""} onClick={() => setSport("")}>{t("All")}</button>{SPORTS.map(s => <button key={s.id} type="button" aria-pressed={sport === s.id} onClick={() => setSport(s.id)}>{s.title}</button>)}</div>
    <section className="account-card heat-card">
      {heat && !lines.length ? <div className="empty-state"><h2>{t("Nothing to show yet")}</h2><p>{t("Record a few walks, runs or rides and they light up here.")}</p><Link className="account-primary" href="/workouts/gps">{t("Record an activity")}</Link></div>
        : <StreetMap className="heat-map" lines={lines.map(l => ({ points: l.points, tone: "heat" as const }))} streets={streets} label={t("Heatmap of {n} activities", { n: heat?.activities ?? 0 })} height={460} />}
      {heat && lines.length > 0 && <p className="route-total">{t("{n} activities", { n: heat.activities })}</p>}
      <StreetsToggle on={streets} onChange={on => { setOn(on); setStreets(on); }} />
    </section>
  </main>;
}
