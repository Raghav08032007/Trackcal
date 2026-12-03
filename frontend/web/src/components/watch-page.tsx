// Me → Watch (Phase 13): link a Wear OS watch with the code it shows, see linked watches, and the workouts recorded on the
// watch with their heart rate, reps and calories.
import { msg, t, locale } from "@/lib/i18n";
import { useEffect, useMemo, useState, type FormEvent, type PointerEvent as ReactPointerEvent } from "react";
import { Activity, HeartPulse, LayoutGrid, Repeat, Watch } from "lucide-react";
import Link from "@/lib/navigation";
import { useAccount } from "./account-session";
import { KCAL_SOURCE, approveWatch, codeComplete, formatCode, unlinkWatch, watchStatus, type WatchStatus, type WatchWorkout } from "@/lib/watch";

const FEATURES = [
  { icon: LayoutGrid, title: msg("A tile with today's calories"), text: msg("Eaten, left and burned, one swipe from the watch face.") },
  { icon: Activity, title: msg("Start a workout from your wrist"), text: msg("Run, walk, ride, strength, HIIT or yoga. It saves to TrackCal when you finish.") },
  { icon: HeartPulse, title: msg("Heart rate and reps as you go"), text: msg("Live heart rate with its zone, and a rep counter you can tap or let the watch count.") },
];

const clock = (s: number) => { const h = Math.floor(s / 3600), m = Math.floor(s % 3600 / 60), r = s % 60; return h ? `${h}:${String(m).padStart(2, "0")}:${String(r).padStart(2, "0")}` : `${m}:${String(r).padStart(2, "0")}`; };

export function WatchPage() {
  const { user } = useAccount();
  const [status, setStatus] = useState<WatchStatus | null>(null), [error, setError] = useState(""), [busy, setBusy] = useState(false);
  const [code, setCode] = useState(() => formatCode(new URLSearchParams(typeof location === "undefined" ? "" : location.search).get("code") ?? ""));
  const [done, setDone] = useState("");
  const load = () => watchStatus().then(setStatus).catch(e => setError(e instanceof Error ? e.message : String(e)));
  useEffect(() => { if (user) void load(); }, [user]);   // once per account
  // After approving, the watch collects its key within a few seconds; look again so it shows up in the list.
  useEffect(() => { if (!done) return; const id = window.setTimeout(() => void load(), 6000); return () => window.clearTimeout(id); }, [done]);
  const when = (iso: string | null) => iso ? new Date(iso).toLocaleString(locale(), { dateStyle: "medium", timeStyle: "short" }) : t("not yet");

  async function approve(e: FormEvent) {
    e.preventDefault(); if (!codeComplete(code) || busy) return;
    setBusy(true); setError(""); setDone("");
    try { const r = await approveWatch(code); setDone(r.label || t("Your watch")); setCode(""); }
    catch (f) { setError(f instanceof Error ? f.message : String(f)); }
    finally { setBusy(false); }
  }
  async function unlink(id: string) {
    setBusy(true); setError("");
    try { await unlinkWatch(id); await load(); } catch (f) { setError(f instanceof Error ? f.message : String(f)); } finally { setBusy(false); }
  }

  return <main className="wellness-page watch-page">
    <section className="camera-intro watch-hero"><span className="eyebrow">{t("WEAR OS")}</span><h1>{t("TrackCal on your watch")}</h1>
      <p>{t("Glance at today's calories, start a workout from your wrist, and see your heart rate and reps as you go.")}</p></section>

    <section className="watch-features">{FEATURES.map(f => <article key={f.title} className="account-card"><f.icon size={22} aria-hidden="true" /><h2>{t(f.title)}</h2><p>{t(f.text)}</p></article>)}</section>

    {!user ? <section className="account-card"><p>{t("Sign in to link your watch.")}</p><Link className="account-primary" href="/login">{t("Sign in")}</Link></section> : <>
      <section className="account-card watch-link">
        <h2><Watch size={20} aria-hidden="true" /> {t("Link a watch")}</h2>
        <ol className="watch-steps"><li>{t("Install TrackCal on your Wear OS watch from the Play Store on the watch.")}</li>
          <li>{t("Open it: it shows a code, and a QR code you can scan with this phone.")}</li><li>{t("Type the code here.")}</li></ol>
        <form onSubmit={e => void approve(e)}>
          <label htmlFor="watch-code">{t("Code on your watch")}</label>
          <div className="watch-code-row">
            <input id="watch-code" value={code} onChange={e => setCode(formatCode(e.target.value))} placeholder="BCDF-GHJK" autoComplete="one-time-code"
              autoCapitalize="characters" spellCheck={false} inputMode="text" maxLength={9} aria-describedby="watch-code-help" />
            <button type="submit" className="account-primary" disabled={busy || !codeComplete(code)}>{busy ? t("Linking…") : t("Link watch")}</button>
          </div>
          <p id="watch-code-help" className="account-fine">{t("8 letters and numbers. The code lasts 10 minutes.")}</p>
        </form>
        {done && <p role="status" className="watch-done">{t("{name} is linked. It finishes setting up by itself in a few seconds.", { name: done })}</p>}
        {error && <p role="alert" className="account-error">{error}</p>}
      </section>

      <section className="account-card">
        <h2>{t("Your watches")}</h2>
        {status === null && !error && <p className="account-loading">{t("Loading…")}</p>}
        {status && status.watches.length === 0 && <p>{t("No watch is linked yet.")}</p>}
        {status?.watches.map(w => <div className="wellness-entry hc-device" key={w.id}>
          <div><strong>{w.label || t("Wear OS watch")}</strong><p>{t("Linked {when}", { when: when(w.linked_at) })} · {t("Last seen {when}", { when: when(w.last_seen_at) })}</p></div>
          <button type="button" className="account-secondary" disabled={busy} onClick={() => void unlink(w.id)}>{t("Unlink")}</button>
        </div>)}
        <p className="account-fine">{t("A watch can only read today's summary and save workouts. Unlinking stops it at once; its workouts stay in your journal.")}</p>
      </section>

      {status && status.workouts.length > 0 && <section className="account-card">
        <h2>{t("From your watch")}</h2>
        <ul className="watch-workouts">{status.workouts.map(w => <WorkoutRow key={w.id} w={w} />)}</ul>
      </section>}
    </>}
  </main>;
}

function WorkoutRow({ w }: { w: WatchWorkout }) {
  const day = new Date(w.started_at).toLocaleString(locale(), { weekday: "short", day: "numeric", month: "short", hour: "numeric", minute: "2-digit" });
  return <li className="watch-workout">
    <div className="watch-workout-head"><strong>{w.name}</strong><span>{day}</span></div>
    <dl className="watch-stats">
      <div><dt>{t("Time")}</dt><dd>{clock(w.seconds)}</dd></div>
      {w.reps > 0 && <div><dt><Repeat size={14} aria-hidden="true" /> {t("Reps")}</dt><dd>{w.reps}</dd></div>}
      {w.avg_hr && <div><dt><HeartPulse size={14} aria-hidden="true" /> {t("Avg heart rate")}</dt><dd>{w.avg_hr} <small>{t("bpm")}</small></dd></div>}
      {w.max_hr && <div><dt>{t("Max")}</dt><dd>{w.max_hr} <small>{t("bpm")}</small></dd></div>}
      <div><dt>{t("Calories")}</dt><dd>{Math.round(w.kcal)} <small>{t("kcal")}</small></dd></div>
    </dl>
    {w.hr.length > 2 && <HeartChart hr={w.hr} />}
    <p className="account-fine">{t("Calories {how}.", { how: t(KCAL_SOURCE[w.kcal_source]) })}</p>
  </li>;
}

/** One series (heart rate over the workout): a 2 px line, the title names it, no legend; hover or drag shows the value. */
function HeartChart({ hr }: { hr: [number, number][] }) {
  const W = 320, H = 88, pad = 6;
  const { path, lo, hi, end, x, y } = useMemo(() => {
    const lo = Math.min(...hr.map(p => p[1])) - 5, hi = Math.max(...hr.map(p => p[1])) + 5, end = Math.max(1, hr[hr.length - 1][0]);
    const x = (s: number) => pad + (s / end) * (W - pad * 2), y = (b: number) => H - pad - ((b - lo) / Math.max(1, hi - lo)) * (H - pad * 2);
    return { path: hr.map((p, i) => `${i ? "L" : "M"}${x(p[0]).toFixed(1)},${y(p[1]).toFixed(1)}`).join(""), lo, hi, end, x, y };
  }, [hr]);
  const [at, setAt] = useState<[number, number] | null>(null);
  const move = (e: ReactPointerEvent<SVGSVGElement>) => {
    const r = e.currentTarget.getBoundingClientRect(), s = ((e.clientX - r.left) / r.width * W - pad) / (W - pad * 2) * end;
    setAt(hr.reduce((best, p) => Math.abs(p[0] - s) < Math.abs(best[0] - s) ? p : best, hr[0]));
  };
  const avg = Math.round(hr.reduce((a, p) => a + p[1], 0) / hr.length);
  return <figure className="watch-hr">
    <figcaption>{t("Heart rate")}{at && <span className="watch-hr-tip">{clock(at[0])} · {at[1]} {t("bpm")}</span>}</figcaption>
    <svg viewBox={`0 0 ${W} ${H}`} role="img" aria-label={t("Heart rate from {low} to {high} bpm, {avg} on average", { low: lo + 5, high: hi - 5, avg })}
      onPointerMove={move} onPointerLeave={() => setAt(null)}>
      <line x1={pad} x2={W - pad} y1={y(avg)} y2={y(avg)} className="watch-hr-avg" />
      <path d={path} className="watch-hr-line" />
      {at && <><line x1={x(at[0])} x2={x(at[0])} y1={pad} y2={H - pad} className="watch-hr-cross" /><circle cx={x(at[0])} cy={y(at[1])} r={4} className="watch-hr-dot" /></>}
    </svg>
  </figure>;
}
