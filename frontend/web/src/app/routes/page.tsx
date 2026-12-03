// Route builder (Phase 12): tap the map to draw a route, see its distance and how long it takes at your pace, save it, and follow it
// on a run. Also your saved routes, including ones kept from an activity.
import { t, msg } from "@/lib/i18n";
import { useEffect, useMemo, useState } from "react";
import Link from "@/lib/navigation";
import { useAccount } from "@/components/account-session";
import { StreetMap, StreetsToggle, type MapMarker } from "@/components/street-map";
import { RouteThumb } from "@/components/route-map";
import { SPORTS, sportTitle, type Sport } from "@/lib/activities";
import { clock, distanceText, outdoors, pathLength, setStreets, streetsOn, type LatLon, type SavedRoute } from "@/lib/outdoors";

export const metadata = { title: msg("TrackCal — Routes") };
/** A typical pace for an estimate when there is no plan: seconds per km. */
const TYPICAL: Record<Sport, number> = { walk: 720, run: 390, hike: 900, ride: 150 };

export default function Page() {
  const { ready, user } = useAccount();
  if (!ready) return <main className="account-loading">{t("Loading…")}</main>;
  if (!user) return <main className="account-page"><section className="account-card"><h1>{t("Route builder")}</h1><p>{t("Sign in to draw routes and follow them on your runs.")}</p><Link className="account-primary" href="/login?next=/routes">{t("Sign in")}</Link></section></main>;
  return <Routes />;
}

function Routes() {
  const [routes, setRoutes] = useState<SavedRoute[] | null>(null), [drawing, setDrawing] = useState(false), [error, setError] = useState(""), [open, setOpen] = useState<SavedRoute | null>(null);
  const load = () => outdoors<{ routes: SavedRoute[] }>("routes").then(r => setRoutes(r.routes)).catch(f => setError(f instanceof Error ? f.message : t("Could not load your routes.")));
  useEffect(() => { void load(); }, []);
  async function remove(r: SavedRoute) {
    if (!window.confirm(t("Delete the route “{name}”?", { name: r.name }))) return;
    try { await outdoors(`routes/${r.id}`, "DELETE"); setOpen(null); void load(); } catch (f) { setError(f instanceof Error ? f.message : t("Could not delete. Try again.")); }
  }
  async function show(r: SavedRoute) { try { setOpen((await outdoors<{ route: SavedRoute }>(`routes/${r.id}`)).route); } catch (f) { setError(f instanceof Error ? f.message : t("Could not load the route.")); } }
  if (drawing) return <Builder onDone={saved => { setDrawing(false); if (saved) void load(); }} />;
  return <main className="wellness-page routes-page">
    <section className="camera-intro outdoors-hero"><span className="eyebrow">{t("OUTDOORS")}</span><h1>{t("Route builder")}</h1>
      <p>{t("Draw a route on the map and see exactly how far it is. Follow it on your next run: the app tells you how far is left and if you wander off it.")}</p>
      <button className="account-primary" onClick={() => setDrawing(true)}>{t("Draw a new route")}</button></section>
    {error && <p role="alert" className="camera-alert">{error}</p>}
    {open && <section className="account-card route-open"><h2>{open.name}</h2>
      <OpenRoute route={open} />
      <div className="account-actions"><Link className="account-primary" href={`/workouts/gps?route=${open.id}`}>{t("Follow this route")}</Link><button onClick={() => setOpen(null)}>{t("Close")}</button><button className="danger-button" onClick={() => void remove(open)}>{t("Delete")}</button></div></section>}
    <section className="activity-list" aria-label={t("Your routes")}>
      {routes && !routes.length && <div className="account-card empty-state"><h2>{t("No routes yet")}</h2><p>{t("Draw one, or open an activity you liked and choose “Save as a route”.")}</p></div>}
      {routes?.map(r => <button key={r.id} type="button" className="account-card activity-card route-card" onClick={() => void show(r)}>
        <RouteThumb preview={r.preview ?? []} />
        <div><span className="activity-meta">{sportTitle(r.sport)}{r.loop ? ` · ${t("Loop")}` : ""}</span><h3>{r.name}</h3>
          <dl className="activity-numbers"><div><dt>{t("Distance")}</dt><dd>{distanceText(r.distance_m)}</dd></div><div><dt>{t("About")}</dt><dd>{clock(r.distance_m / 1000 * TYPICAL[r.sport])}</dd></div></dl></div>
      </button>)}
    </section>
    <p className="gps-footnote"><Link href="/heatmap">{t("See every route you've run on one map →")}</Link></p>
  </main>;
}

function OpenRoute({ route }: { route: SavedRoute }) {
  const [streets, setOn] = useState(streetsOn), pts = route.points ?? [];
  const pathPoints = route.loop && pts.length > 2 ? [...pts, pts[0]] : pts;
  return <><StreetMap lines={[{ points: pathPoints, tone: "plan" }]} markers={pts.length ? [{ at: pts[0], kind: "start" }, ...(route.loop ? [] : [{ at: pts[pts.length - 1], kind: "end" } as MapMarker])] : []} streets={streets} label={t("Map of {name}", { name: route.name })} height={300} />
    <p className="route-total"><strong>{distanceText(route.distance_m)}</strong> · {sportTitle(route.sport)}{route.loop ? ` · ${t("Loop")}` : ""}</p>
    <StreetsToggle on={streets} onChange={on => { setOn(on); setStreets(on); }} /></>;
}

const WORLD: LatLon[] = [];

function Builder({ onDone }: { onDone: (saved: boolean) => void }) {
  const [points, setPoints] = useState<LatLon[]>([]), [loop, setLoop] = useState(false), [sport, setSport] = useState<Sport>("run"), [name, setName] = useState("");
  const [streets, setOn] = useState(streetsOn), [centre, setCentre] = useState<LatLon[] | undefined>(undefined), [note, setNote] = useState(""), [busy, setBusy] = useState(false);
  const distance = useMemo(() => pathLength(points, loop), [points, loop]);
  useEffect(() => { if (!streets) return; findMe(true); }, []); // eslint-disable-line react-hooks/exhaustive-deps
  function findMe(quiet = false) {
    if (!("geolocation" in navigator)) { if (!quiet) setNote(t("This device has no GPS in the browser.")); return; }
    navigator.geolocation.getCurrentPosition(p => setCentre([[p.coords.latitude, p.coords.longitude]]), () => { if (!quiet) setNote(t("Location permission is off. Move the map to your area instead.")); }, { enableHighAccuracy: false, timeout: 10000, maximumAge: 600000 });
  }
  async function save() {
    if (points.length < 2 || busy) return;
    setBusy(true); setNote("");
    try { await outdoors("routes", "POST", { name: name.trim() || t("{km} route", { km: distanceText(distance) }), sport, loop, points }); onDone(true); }
    catch (f) { setNote(f instanceof Error ? f.message : t("Could not save.")); setBusy(false); }
  }
  // Until we know the area (no location yet), the map shows the world: the first tap zooms in there instead of adding a point.
  // The view is never refitted to the line while drawing, so the map never moves under the finger.
  const tap = (at: LatLon) => { if (!centre && !points.length) setCentre([at]); else setPoints(p => [...p, at]); };
  const line = loop && points.length > 2 ? [...points, points[0]] : points;
  const markers: MapMarker[] = points.map((p, i) => ({ at: p, kind: i === 0 ? "start" : i === points.length - 1 && !loop ? "end" : "point" }));
  return <main className="wellness-page routes-page route-builder">
    <button type="button" className="back-link" onClick={() => onDone(false)}>{t("← Routes")}</button>
    <section className="camera-intro"><span className="eyebrow">{t("ROUTE BUILDER")}</span><h1>{t("Tap the map to draw your route")}</h1><p>{t("Each tap adds a point. Drag to move the map, pinch or use + and − to zoom.")}</p></section>
    {!streets && <section className="account-card route-needs-streets"><p>{t("Drawing a route needs the street map, so you can see the roads.")}</p><StreetsToggle on={streets} onChange={on => { setOn(on); setStreets(on); if (on) findMe(true); }} /></section>}
    <section className="account-card route-canvas">
      <StreetMap lines={[{ points: line, tone: "plan" }]} markers={markers} fitTo={centre ?? WORLD} streets={streets} onTap={tap} label={t("Route builder map")} height={420} />
      <div className="route-bar" aria-live="polite"><strong>{distanceText(distance)}</strong><span>{t("{n} points", { n: points.length })}</span><span>{t("About {time} at a typical {sport} pace", { time: clock(distance / 1000 * TYPICAL[sport]), sport: sportTitle(sport).toLowerCase() })}</span></div>
      <div className="account-actions route-tools">
        <button type="button" disabled={!points.length} onClick={() => setPoints(p => p.slice(0, -1))}>{t("Undo")}</button>
        <button type="button" disabled={!points.length} onClick={() => setPoints([])}>{t("Clear")}</button>
        <label className="camera-voice"><input type="checkbox" checked={loop} onChange={e => setLoop(e.target.checked)} /> {t("Back to the start (loop)")}</label>
        <button type="button" onClick={() => findMe()}>{t("Find me")}</button>
      </div>
    </section>
    <section className="account-card gps-review">
      <div className="camera-equipment" role="group" aria-label={t("Sport")}>{SPORTS.map(s => <button key={s.id} type="button" aria-pressed={sport === s.id} onClick={() => setSport(s.id)}>{s.title}</button>)}</div>
      <label>{t("Name")}{" "}<input value={name} maxLength={80} placeholder={t("For example: Park loop")} onChange={e => setName(e.target.value)} /></label>
      <div className="account-actions"><button className="account-primary" disabled={points.length < 2 || busy} onClick={() => void save()}>{busy ? t("Saving…") : t("Save route")}</button><button onClick={() => onDone(false)}>{t("Cancel")}</button></div>
      {points.length < 2 && <p className="rep-replay-note">{t("Add at least two points to save.")}</p>}
      {note && <p role="status" className="rep-replay-note">{note}</p>}
    </section>
  </main>;
}
