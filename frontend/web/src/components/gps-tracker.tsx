import { locale, t } from "@/lib/i18n";
import { useEffect, useRef, useState } from "react";
import Link from "@/lib/navigation";
import { useAccount } from "./account-session";
import { Celebration } from "./celebration";
import { StreetMap, StreetsToggle, type MapLine, type MapMarker } from "./street-map";
import { PlanSteps } from "./plan-steps";
import { RouteMeter } from "@/lib/gps";
import { say, voiceAvailable } from "@/lib/workout-coach";
import { wellnessRequest, type Session } from "@/lib/wellness";
import { SPORTS, VISIBILITY, activities, dropPending, duration, keepPending, km, pace, readPending, sportTitle, type Activity, type Fix, type NewRecord, type Pending, type Sport, type Visibility } from "@/lib/activities";
import { Guide, RUN_TYPES, distanceText, nearestOnRoute, outdoors, setStreets, streetsOn, type GuideEvent, type LatLon, type Plan, type PlanChange, type PlanRun, type SavedRoute } from "@/lib/outdoors";

type Status = "ready" | "tracking" | "paused" | "review" | "saved";
type Live = { id: string; url: string };
type PlanSaved = { verdict: "fast" | "on" | "slow" | null; completed: number; changes: PlanChange[] };

export function GpsTracker() {
  const { ready, user } = useAccount();
  return !ready ? <main className="account-loading">{t("Opening GPS…")}</main> : user ? <Tracker key={user.id} /> : <main className="account-page"><section className="account-card"><h1>{t("Walk, run, hike or ride, tracked.")}</h1><p>{t("Sign in to record your route, splits and personal records.")}</p><Link className="account-primary" href="/login?next=/workouts/gps">{t("Sign in")}</Link></section></main>;
}

const OFF_ROUTE_M = 50, BACK_ON_M = 30, LIVE_EVERY_MS = 15000;

/** Records raw GPS fixes; the server measures them (distance, moving time, splits, climb, records) when the activity is saved.
 *  The live numbers here are a preview from the same fixes. The recording is kept on this device until it is saved.
 *  Optional extras: a planned run guided step by step by voice, a saved route to follow, and a live location link for someone you trust. */
function Tracker() {
  const meter = useRef(new RouteMeter()), fixes = useRef<Fix[]>([]), watch = useRef<number | null>(null), lock = useRef<{ release: () => Promise<void> } | null>(null);
  const started = useRef(0), elapsedBefore = useRef(0), id = useRef(crypto.randomUUID()), startedAt = useRef(""), nextKm = useRef(1), lastKept = useRef(0);
  const [status, setStatus] = useState<Status>("ready"), [sport, setSport] = useState<Sport>("run"), [metres, setMetres] = useState(0), [elapsed, setElapsed] = useState(0);
  const [accuracy, setAccuracy] = useState<number | null>(null), [error, setError] = useState(""), [busy, setBusy] = useState(false), [name, setName] = useState(""), [visibility, setVisibility] = useState<Visibility>("private");
  const [saved, setSaved] = useState<{ activity: Activity; records: NewRecord[]; xp: number; plan?: PlanSaved } | null>(null), [pending, setPending] = useState<Pending | null>(() => readPending());
  const [voice, setVoice] = useState(() => { try { return localStorage.getItem("trackcal:gps:voice") !== "off" && voiceAvailable(); } catch { return voiceAvailable(); } });
  // A planned run (?plan=&run=), a route to follow (?route=), the live link, and the map.
  const [planRun, setPlanRun] = useState<{ plan: Plan; run: PlanRun } | null>(null), guide = useRef<Guide | null>(null), [step, setStep] = useState(0), [left, setLeft] = useState<{ metres?: number; seconds?: number } | null>(null), [cue, setCue] = useState("");
  const [effort, setEffort] = useState<1 | 2 | 3 | 4 | null>(null);
  const [route, setRoute] = useState<SavedRoute | null>(null), [toGo, setToGo] = useState<number | null>(null), [offRoute, setOffRoute] = useState(false), offCount = useRef(0), offSaid = useRef(0);
  const [shareLive, setShareLive] = useState(false), [liveName, setLiveName] = useState(""), [live, setLive] = useState<Live | null>(null), liveRef = useRef<Live | null>(null), lastLive = useRef(0), [liveNote, setLiveNote] = useState("");
  const [streets, setStreetsOn] = useState(streetsOn), [trail, setTrail] = useState<LatLon[]>([]), [here, setHere] = useState<LatLon | null>(null);
  const voiceRef = useRef(voice); voiceRef.current = voice;

  useEffect(() => {
    const q = new URLSearchParams(location.search), planId = q.get("plan"), runKey = q.get("run"), routeId = q.get("route");
    if (planId && runKey) outdoors<{ plan: Plan | null }>("plan").then(r => {
      const run = r.plan?.id === planId ? r.plan.runs.find(x => x.key === runKey) : undefined;
      if (r.plan && run) { setPlanRun({ plan: r.plan, run }); setSport("run"); guide.current = new Guide(run.steps); } else setError(t("That planned run wasn't found. You can still record a normal run."));
    }).catch(() => setError(t("Could not load your plan. You can still record a normal run.")));
    if (routeId) outdoors<{ route: SavedRoute }>(`routes/${routeId}`).then(r => { setRoute(r.route); setSport(r.route.sport); }).catch(() => setError(t("Could not load the route. You can still record without it.")));
    try { setLiveName(localStorage.getItem("trackcal:live:name") ?? ""); } catch { /* not remembered */ }
  }, []);

  const elapsedNow = () => elapsedBefore.current + (started.current && watch.current !== null ? performance.now() - started.current : 0);
  const speak = (line: string) => { if (voiceRef.current) say(line); };
  function onGuide(events: GuideEvent[]) {
    for (const e of events) {
      if (e.type === "step") { setStep(e.index); navigator.vibrate?.([120, 80, 120]); }
      if (e.type === "done") { setStep(guide.current?.steps.length ?? 0); navigator.vibrate?.([200, 100, 200, 100, 200]); }
      setCue(e.line); speak(e.line);
    }
  }
  function guideTick() {
    const g = guide.current; if (!g || g.finished) return;
    const s = elapsedNow() / 1000;
    onGuide(g.update(meter.current.metres, s));
    setLeft(g.left(meter.current.metres, s));
  }

  useEffect(() => { if (status !== "tracking") return; const timer = setInterval(() => { setElapsed(elapsedNow()); guideTick(); }, 1000); return () => clearInterval(timer); }, [status]); // eslint-disable-line react-hooks/exhaustive-deps
  useEffect(() => () => { if (watch.current !== null) navigator.geolocation?.clearWatch(watch.current); void lock.current?.release().catch(() => {}); }, []);
  // Leaving mid-recording asks first; the recording is on this device either way.
  useEffect(() => { if (status !== "tracking" && status !== "paused") return; const warn = (e: BeforeUnloadEvent) => { e.preventDefault(); }; window.addEventListener("beforeunload", warn); return () => window.removeEventListener("beforeunload", warn); }, [status]);

  const keep = (force = false) => {
    if (!fixes.current.length || (!force && performance.now() - lastKept.current < 5000)) return;
    lastKept.current = performance.now();
    keepPending({ id: id.current, sport, started_at: startedAt.current, fixes: fixes.current, elapsed_ms: elapsedNow() });
  };
  function sendLive(at: LatLon, acc: number, paused = false, force = false) {
    const l = liveRef.current; if (!l || (!force && performance.now() - lastLive.current < LIVE_EVERY_MS)) return;
    lastLive.current = performance.now();
    void outdoors(`live/${l.id}/point`, "POST", { lat: at[0], lon: at[1], accuracy_m: Math.min(5000, acc), distance_m: meter.current.metres, elapsed_s: elapsedNow() / 1000, paused })
      .then(() => setLiveNote("")).catch(() => setLiveNote(t("The live link couldn't update just now. It tries again with the next position.")));
  }
  function followRoute(at: LatLon, acc: number) {
    if (!route?.points || acc > 25) return;
    const pts = route.loop && route.points.length > 2 ? [...route.points, route.points[0]] : route.points;
    const near = nearestOnRoute(pts, at);
    setToGo(Math.max(0, near.total - near.along));
    if (near.off > OFF_ROUTE_M) {
      offCount.current++;
      if (offCount.current >= 3 && !offRoute) { setOffRoute(true); if (performance.now() - offSaid.current > 60000) { offSaid.current = performance.now(); speak(t("You're off the route.")); navigator.vibrate?.([300, 100, 300]); } }
    } else if (near.off < BACK_ON_M) {
      if (offRoute) { setOffRoute(false); speak(t("Back on the route.")); }
      offCount.current = 0;
    }
  }

  async function begin() {
    if (!("geolocation" in navigator)) { setError(t("This device has no GPS in the browser.")); return; }
    setError(""); started.current = performance.now();
    const first = !startedAt.current;
    if (first) startedAt.current = new Date().toISOString();
    watch.current = navigator.geolocation.watchPosition(p => {
      const c = p.coords; setAccuracy(Math.round(c.accuracy));
      const speed = c.speed !== null && Number.isFinite(c.speed) && c.speed >= 0 ? Math.round(c.speed * 100) / 100 : null;
      fixes.current.push([+c.latitude.toFixed(7), +c.longitude.toFixed(7), p.timestamp, Math.round(c.accuracy * 10) / 10, c.altitude === null ? null : Math.round(c.altitude * 10) / 10, speed]);
      const at: LatLon = [c.latitude, c.longitude];
      if (meter.current.add({ lat: c.latitude, lon: c.longitude, accuracy: c.accuracy, t: p.timestamp, speed })) {
        setMetres(meter.current.metres);
        if (meter.current.metres >= nextKm.current * 1000) {
          const k = nextKm.current; nextKm.current++;
          if (!guide.current) speak(t("{count} kilometres. {pace}", { count: k, pace: spokenPace(sport, meter.current.metres, elapsedNow()) }));
          navigator.vibrate?.(200);
        }
      }
      if (c.accuracy <= 35 && fixes.current.length % 3 === 0) { setHere(at); setTrail(tr => [...tr, at].slice(-1500)); }
      guideTick(); followRoute(at, c.accuracy); sendLive(at, c.accuracy);
      keep();
    }, failure => { setError(failure.code === 1 ? t("Location permission is off. Allow it in your browser settings to record.") : t("Waiting for a GPS signal. Step outside for a clearer view of the sky.")); },
    { enableHighAccuracy: true, maximumAge: 0, timeout: 20000 });
    try { lock.current = await (navigator as unknown as { wakeLock?: { request: (type: "screen") => Promise<{ release: () => Promise<void> }> } }).wakeLock?.request("screen") ?? null; } catch { /* the screen may dim; recording carries on while the page is open */ }
    setStatus("tracking");
    if (first && guide.current) onGuide(guide.current.begin());
    if (first && shareLive && !liveRef.current) {
      const shown = liveName.trim() || t("Your contact");
      try { localStorage.setItem("trackcal:live:name", liveName.trim()); } catch { /* not remembered */ }
      try {
        const r = await outdoors<{ id: string; path: string }>("live", "POST", { sport, name: shown.slice(0, 40) });
        const l = { id: r.id, url: location.origin + r.path }; liveRef.current = l; setLive(l); lastLive.current = 0;
      } catch { setLiveNote(t("Couldn't start the live link. Your recording goes on.")); }
    }
  }
  function stopWatching() {
    if (watch.current !== null) navigator.geolocation.clearWatch(watch.current);
    watch.current = null; void lock.current?.release().catch(() => {}); lock.current = null;
    elapsedBefore.current += performance.now() - started.current; setElapsed(elapsedBefore.current); meter.current.pause();
  }
  const lastFix = (): LatLon | null => { const f = fixes.current[fixes.current.length - 1]; return f ? [f[0], f[1]] : null; };
  function pause() { stopWatching(); setStatus("paused"); keep(true); const at = lastFix(); if (at) sendLive(at, accuracy ?? 20, true, true); }
  function finish() {
    if (status === "tracking") stopWatching();
    setStatus("review"); keep(true);
    guide.current?.close(meter.current.metres, elapsedBefore.current / 1000);
    const l = liveRef.current; if (l) { void outdoors(`live/${l.id}/end`, "POST", {}).catch(() => {}); }
  }
  async function stopLive() {
    const l = liveRef.current; liveRef.current = null; setLive(null);
    if (l) await outdoors(`live/${l.id}`, "DELETE").catch(() => {});
  }
  async function shareLink(l: Live) {
    const text = t("Follow my {sport} live on TrackCal", { sport: sportTitle(sport).toLowerCase() });
    try { if (navigator.share) { await navigator.share({ title: text, text, url: l.url }); return; } } catch { /* cancelled: fall back to copying */ }
    try { await navigator.clipboard.writeText(l.url); setLiveNote(t("Link copied. Send it to someone you trust.")); } catch { setLiveNote(l.url); }
  }

  async function save(p: Pending, chosenName: string, chosenVisibility: Visibility) {
    if (busy) return; setBusy(true); setError("");
    try {
      const result = await activities<{ activity: Activity; new_records: NewRecord[] }>("", "POST", { id: p.id, sport: p.sport, started_at: p.started_at, fixes: p.fixes, name: chosenName.trim() || undefined, visibility: chosenVisibility });
      dropPending(); setPending(null);
      let xp = 0, plan: PlanSaved | undefined;
      // Points and the streak come from the workout journal. The activity is already safe, so a failure here only costs the points.
      try {
        const a = result.activity, minutes = Math.max(1, Math.round(a.moving_s / 6) / 10);
        const opened = await wellnessRequest<{ session: Session }>("sessions", { id: a.id, name: `${sportTitle(a.sport)} · ${km(a.distance_m)} km`, exercises: [a.sport === "run" ? "run" : "walk"] });
        const done = await wellnessRequest<{ awarded_xp: number }>("sessions/" + a.id, { revision: opened.session.revision, action: "complete", minutes, notes: `${km(a.distance_m)} km in ${duration(a.moving_s)} moving, measured by GPS.`, exercises: [{ exercise_id: a.sport === "run" ? "run" : "walk", sets: [{ reps: 0, load: 0, minutes: Math.min(60, minutes) }] }] }, "PUT");
        xp = done.awarded_xp;
      } catch { /* already in the journal, or the journal is busy: the activity itself is saved */ }
      // A planned run counts for the plan, which grades it and adapts.
      if (planRun && p.id === id.current) {
        try {
          const r = await outdoors<{ result: { verdict: PlanSaved["verdict"]; completed: number }; changes: PlanChange[] }>(`plan/${planRun.plan.id}/runs/${planRun.run.key}`, "POST",
            { activity_id: result.activity.id, effort: effort ?? undefined, steps: guide.current?.results.slice(0, 80) });
          plan = { ...r.result, changes: r.changes };
        } catch { /* the run is saved; it can still count later */ }
      }
      setSaved({ activity: result.activity, records: result.new_records, xp, plan }); setStatus("saved");
      if (result.new_records.length) speak(t("New personal record: {label}.", { label: result.new_records[0].label }));
    } catch (failure) {
      setError(failure instanceof Error ? t("{message} Your recording is kept on this device.", { message: t(failure.message) }) : t("Could not save. Your recording is kept on this device; try again."));
    } finally { setBusy(false); }
  }
  const current = (): Pending => ({ id: id.current, sport, started_at: startedAt.current, fixes: fixes.current, elapsed_ms: elapsedBefore.current });
  function reset() {
    if (liveRef.current && status !== "saved") void stopLive(); else { liveRef.current = null; setLive(null); }
    meter.current = new RouteMeter(); fixes.current = []; id.current = crypto.randomUUID(); startedAt.current = ""; nextKm.current = 1; elapsedBefore.current = 0;
    setMetres(0); setElapsed(0); setAccuracy(null); setName(""); setVisibility("private"); setSaved(null); setStatus("ready"); dropPending(); setPending(null);
    setTrail([]); setHere(null); setToGo(null); setOffRoute(false); setCue(""); setStep(0); setLeft(null); setEffort(null);
    if (planRun) guide.current = new Guide(planRun.run.steps);
  }

  const signal = accuracy === null ? null : accuracy <= 10 ? t("Strong") : accuracy <= 25 ? t("Fair") : t("Weak");
  const moving = status === "tracking" || status === "paused";
  const routeLine: LatLon[] = route?.points ? (route.loop && route.points.length > 2 ? [...route.points, route.points[0]] : route.points) : [];
  const mapLines: MapLine[] = [...(routeLine.length ? [{ points: routeLine, tone: "plan" as const }] : []), ...(trail.length > 1 ? [{ points: trail, tone: "route" as const }] : [])];
  const mapMarkers: MapMarker[] = [...(routeLine.length ? [{ at: routeLine[0], kind: "start" as const }] : []), ...(here ? [{ at: here, kind: "me" as const }] : [])];
  const gSteps = planRun?.run.steps ?? [], gStep = gSteps[step];
  return <main className="wellness-page gps-page">
    <section className="camera-intro"><span className="eyebrow">{planRun ? t("GUIDED RUN") : t("OUTDOORS")}</span>
      <h1>{planRun ? t(RUN_TYPES[planRun.run.type]) : route ? route.name : t("Record an activity")}</h1>
      <p>{planRun ? t("Week {week} of your plan. A voice tells you each step and whether to speed up or ease off. Keep this page open while you run.", { week: planRun.run.week })
        : route ? t("{distance} route. Keep this page open: it tells you how far is left and if you wander off the route.", { distance: distanceText(route.distance_m) })
        : t("Route, splits, climb and personal records from your phone's GPS. Keep this page open while you move. Activities are private until you share them.")}</p></section>
    {error && <p role="alert" className="camera-alert">{error}</p>}
    {pending && status === "ready" && <section className="account-card gps-recover"><h2>{t("An unsaved {n} is on this device", { n: sportTitle(pending.sport).toLowerCase() })}</h2><p>{t("Recorded {n} · {length} GPS points.", { n: new Date(pending.started_at).toLocaleString(locale()), length: pending.fixes.length })}</p>
      <div className="account-actions"><button className="account-primary" disabled={busy} onClick={() => void save(pending, "", "private")}>{busy ? t("Saving…") : t("Save it")}</button><button disabled={busy} onClick={() => { dropPending(); setPending(null); }}>{t("Discard")}</button></div></section>}
    <section className="account-card gps-card">
      {status === "ready" && !planRun && !route && <div className="camera-equipment" role="group" aria-label={t("Sport")}>{SPORTS.map(s => <button key={s.id} type="button" aria-pressed={sport === s.id} onClick={() => setSport(s.id)}>{s.title}</button>)}</div>}
      {planRun && status !== "saved" && <div className="guide-panel" aria-live="polite">
        {moving && gStep && <div className="guide-now" data-kind={gStep.kind}><small>{t("Step {n} of {total}", { n: step + 1, total: gSteps.length })}</small>
          <strong>{left?.metres !== undefined ? t("{distance} left", { distance: distanceText(left.metres) }) : left?.seconds !== undefined ? t("{time} left", { time: duration(left.seconds) }) : ""}</strong>
          {cue && <p>{cue}</p>}</div>}
        {moving && !gStep && <div className="guide-now" data-kind="done"><strong>{t("All steps done")}</strong><p>{t("Finish when you're ready.")}</p></div>}
        <PlanSteps steps={gSteps} current={moving ? step : -1} />
      </div>}
      {status !== "saved" && <div className="gps-stats" aria-live="polite"><div><strong>{km(metres)}</strong><small>km</small></div><div><strong>{duration(elapsed / 1000)}</strong><small>{t("time")}</small></div><div><strong>{pace(sport, metres, elapsed / 1000)}</strong><small>{sport === "ride" ? "speed" : "pace"}</small></div>{route && <div><strong>{toGo === null ? "–" : km(toGo)}</strong><small>{t("km to go")}</small></div>}</div>}
      {offRoute && moving && <p className="camera-alert off-route" role="alert">{t("You're off the route. Head back to the purple line.")}</p>}
      {signal && moving && <p className="gps-signal" data-signal={signal.toLowerCase()}><span aria-hidden="true" /> {t("GPS")}{" "}{signal.toLowerCase()} {t("· about")}{" "}{accuracy} m{accuracy! > 35 ? t(". Points this rough are left out until the signal improves.") : ""}</p>}
      {(moving || (status === "ready" && route)) && mapLines.length > 0 && streets && <StreetMap lines={mapLines} markers={mapMarkers} streets={streets} follow={here} fitTo={status === "ready" ? routeLine : undefined} label={t("Your route so far")} height={280} />}
      {(moving || (status === "ready" && route)) && <StreetsToggle on={streets} onChange={on => { setStreetsOn(on); setStreets(on); }} />}
      {status === "ready" && voiceAvailable() && <label className="camera-voice"><input type="checkbox" checked={voice} onChange={e => { setVoice(e.target.checked); try { localStorage.setItem("trackcal:gps:voice", e.target.checked ? "on" : "off"); } catch { /* remembered for this visit */ } }} /> {planRun ? t("Voice guidance") : t("Announce each kilometre")}</label>}
      {status === "ready" && <div className="live-choice"><label className="camera-voice"><input type="checkbox" checked={shareLive} onChange={e => setShareLive(e.target.checked)} /> {t("Share my live location with someone I trust")}</label>
        {shareLive && <><label>{t("Name they'll see")}{" "}<input value={liveName} maxLength={40} placeholder={t("For example: Asha")} onChange={e => setLiveName(e.target.value)} /></label>
          <p className="rep-replay-note">{t("You get a link to send when you start. It shows this activity only, and stops working an hour after you finish.")}</p></>}</div>}
      {live && moving && <div className="live-link" role="status"><span className="live-dot" aria-hidden="true" /> <strong>{t("Live location is on")}</strong>
        <div className="account-actions"><button type="button" onClick={() => void shareLink(live)}>{t("Send the link")}</button><button type="button" onClick={() => void stopLive()}>{t("Stop sharing")}</button></div></div>}
      {liveNote && <p className="rep-replay-note" role="status">{liveNote}</p>}
      {status === "review" && <div className="gps-review">
        {planRun && <fieldset className="effort-choice"><legend>{t("How did it feel?")}</legend>{([[1, t("Easy")], [2, t("Good")], [3, t("Hard")], [4, t("Too hard")]] as const).map(([v, label]) => <button key={v} type="button" aria-pressed={effort === v} onClick={() => setEffort(v)}>{label}</button>)}</fieldset>}
        <label>{t("Name")}{" "}<input value={name} maxLength={120} placeholder={t("Leave blank for \"Morning {sport}\"", { sport })} onChange={e => setName(e.target.value)} /></label>
        <fieldset className="visibility-choice"><legend>{t("Who can see it")}</legend>{VISIBILITY.map(v => <label key={v.id}><input type="radio" name="visibility" checked={visibility === v.id} onChange={() => setVisibility(v.id)} /> <span><strong>{v.title}</strong><small>{v.detail}</small></span></label>)}</fieldset>
      </div>}
      <div className="account-actions">
        {status === "ready" && <button className="account-primary" onClick={() => void begin()}>{planRun ? t("Start guided run") : t("Start {n}", { n: sportTitle(sport).toLowerCase() })}</button>}
        {status === "tracking" && <><button onClick={pause}>{t("Pause")}</button><button className="account-primary" onClick={finish}>{t("Finish")}</button></>}
        {status === "paused" && <><button className="account-primary" onClick={() => void begin()}>{t("Resume")}</button><button onClick={finish}>{t("Finish")}</button></>}
        {status === "review" && <>{elapsedBefore.current >= 30000 && fixes.current.length >= 2 ? <button className="account-primary" disabled={busy} onClick={() => void save(current(), name, visibility)}>{busy ? t("Measuring your route…") : t("Save {n}", { n: sportTitle(sport).toLowerCase() })}</button> : <p>{t("Record for at least 30 seconds outdoors to save an activity.")}</p>}<button disabled={busy} onClick={reset}>{t("Discard")}</button></>}
      </div>
      {status === "saved" && saved && <div className="gps-saved">
        <Celebration />
        <h2>{saved.activity.name}</h2>
        <div className="gps-stats"><div><strong>{km(saved.activity.distance_m)}</strong><small>km</small></div><div><strong>{duration(saved.activity.moving_s)}</strong><small>{t("moving")}</small></div><div><strong>{pace(saved.activity.sport, saved.activity.distance_m, saved.activity.moving_s)}</strong><small>{saved.activity.sport === "ride" ? t("avg speed") : t("avg pace")}</small></div></div>
        {saved.plan && <p className="plan-saved" data-verdict={saved.plan.verdict ?? "none"}>{saved.plan.verdict === "on" ? t("Counted for your plan: right on pace.") : saved.plan.verdict === "fast" ? t("Counted for your plan: faster than the target.") : saved.plan.verdict === "slow" ? t("Counted for your plan: slower than the target.") : t("Counted for your plan.")}
          {saved.plan.changes.some(c => c.why === "faster") && <> {t("Your paces just got faster.")}</>}{saved.plan.changes.some(c => c.why === "hard") && <> {t("Your plan eased off a little.")}</>}</p>}
        {saved.records.length > 0 && <ul className="new-records" aria-label={t("New personal records")}>{saved.records.map(r => <li key={r.kind + r.label}><span aria-hidden="true">🏆</span> <strong>{r.label}</strong> {recordText(r, saved.activity.sport)}</li>)}</ul>}
        {saved.xp > 0 && <p className="gps-xp">{t("+{xp} points", { xp: saved.xp })}</p>}
        <div className="account-actions"><Link className="account-primary" href={`/activities/${saved.activity.id}`}>{t("See splits and map")}</Link>{planRun ? <Link href="/run-plan">{t("Back to your plan")}</Link> : <button onClick={reset}>{t("Record another")}</button>}</div>
      </div>}
    </section>
    <p className="gps-footnote"><Link href="/activities">{t("Your activities, records and privacy zones →")}</Link> <Link href="/run-plan">{t("Running plans →")}</Link> <Link href="/routes">{t("Routes →")}</Link></p>
  </main>;
}

function spokenPace(sport: Sport, metres: number, ms: number) {
  if (metres < 50) return "";
  const s = ms / 1000;
  if (sport === "ride") return t("Average {n} kilometres an hour.", { n: Math.round((metres / s) * 3.6) });
  const per = s / (metres / 1000), m = Math.floor(per / 60), sec = Math.round(per % 60);
  return t("Average pace {m} minutes {sec} seconds per kilometre.", { m, sec });
}
function recordText(r: NewRecord, sport: Sport) {
  if (r.kind === "best_effort" && r.seconds) return r.previous_seconds ? t("in {time}, {faster} faster than before", { time: duration(r.seconds), faster: duration(r.previous_seconds - r.seconds) }) : t("in {time} (your first)", { time: duration(r.seconds) });
  if (r.kind === "longest" && r.distance_m) return sport === "ride" ? t("{km} km ridden", { km: km(r.distance_m) }) : t("{km} km covered", { km: km(r.distance_m) });
  if (r.kind === "climb" && r.elevation_gain_m) return t("{n} m climbed", { n: Math.round(r.elevation_gain_m) });
  return "";
}
