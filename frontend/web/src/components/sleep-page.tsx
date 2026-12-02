// Sleep and readiness (Phase 8): this morning's sleep report, today's readiness to train, logging last night in a few taps,
// the last 14 nights, and a smart alarm that wakes you in lighter sleep (lib/sleep.ts, routers/readiness.py).
import { t, msg, number, date } from "@/lib/i18n";
import { useCallback, useEffect, useRef, useState } from "react";
import { AlarmClock, BedDouble, HeartPulse, Minus, Plus, Sunrise } from "lucide-react";
import Link from "@/lib/navigation";
import { useAccount } from "./account-session";
import { wellnessRequest, type TrainingData } from "@/lib/wellness";
import { dosesOf, readiness as muscleReadiness, recovery } from "@/lib/muscle-recovery";
import { ALARM_NOTE, PART_NAME, alarmPlan, hoursBetween, readinessData, restless, saveNight, scoreColour, shouldRing, type Night, type Readiness } from "@/lib/sleep";

function Ring({ score, label }: { score: number; label: string }) {
  const r = 40;
  return <svg className="sleep-ring" viewBox="0 0 100 100" width="104" height="104" role="img" aria-label={t("{label}: {score} out of 100", { label, score })}>
    <circle cx="50" cy="50" r={r} fill="none" stroke="currentColor" strokeOpacity=".12" strokeWidth="10" />
    <circle cx="50" cy="50" r={r} fill="none" stroke={scoreColour(score)} strokeWidth="10" className="ring-fill" pathLength={100} strokeLinecap="round" strokeDasharray={`${score} 100`} transform="rotate(-90 50 50)" />
    <text x="50" y="57" textAnchor="middle" fontSize="24" fontWeight="800" fill="currentColor">{score}</text></svg>;
}
const Bar = ({ name, value }: { name: string; value: number }) => <div className="sleep-part"><span>{t(PART_NAME[name])}</span>
  <span className="sleep-part-bar" aria-hidden="true"><span style={{ width: `${value}%`, background: scoreColour(value) }} /></span><strong>{value}</strong></div>;
const QUALITY: ["poor" | "ok" | "good", string][] = [["poor", msg("Restless")], ["ok", msg("Okay")], ["good", msg("Rested")]];

export function SleepPage() {
  const { ready, user } = useAccount();
  if (!ready) return <main className="account-loading">{t("Loading…")}</main>;
  if (!user) return <main className="account-page"><section className="account-card"><h1>{t("Sleep and readiness")}</h1>
    <p>{t("Sign in to score your sleep, see how ready you are to train, and use the smart alarm.")}</p>
    <div className="gate-actions"><Link className="gate-primary" href="/login">{t("Sign in")}</Link></div></section></main>;
  return <Sleep key={user.id} />;
}

function Sleep() {
  const [data, setData] = useState<Readiness | null>(null), [error, setError] = useState(""), [muscles, setMuscles] = useState<number | null | undefined>(undefined);
  useEffect(() => {   // the recovery map's average for recently trained muscles, from saved training
    let live = true;
    wellnessRequest<TrainingData>("training").then(d => { if (live) setMuscles(muscleReadiness(recovery((d.sessions ?? []).flatMap(dosesOf), Date.now()), Date.now())); })
      .catch(() => { if (live) setMuscles(null); });
    return () => { live = false; };
  }, []);
  const load = useCallback(() => { if (muscles !== undefined) readinessData(muscles).then(v => { setData(v); setError(""); }).catch(e => setError(e.message)); }, [muscles]);
  useEffect(() => { load(); }, [load]);
  if (!data) return <main className="account-page sleep-page">{error ? <p role="alert" className="camera-alert">{error}</p> : <p className="account-loading">{t("Loading…")}</p>}</main>;
  const logged = !!data.sleep;
  return <main className="account-page sleep-page">
    <section className="camera-intro"><span className="eyebrow">{t("SLEEP AND READINESS")}</span><h1>{t("How did you sleep?")}</h1>
      <p>{t("Log last night in a few taps to get your sleep score and today's readiness to train.")}</p></section>
    {error && <p role="alert" className="camera-alert">{error}</p>}
    {logged ? <MorningReport data={data} /> : <LogNight data={data} onSaved={load} open />}
    <ReadinessCard data={data} />
    {logged && <LogNight data={data} onSaved={load} />}
    <Nights data={data} />
    <SmartAlarm defaultWake={data.night.wake_time ?? "07:00"} />
  </main>;
}

function MorningReport({ data }: { data: Readiness }) {
  const r = data.report!, s = data.sleep!;
  return <section className="account-card sleep-report"><h2><Sunrise size={20} aria-hidden="true" /> {t("Your morning report")}</h2>
    <div className="sleep-headline"><Ring score={r.score} label={t("Sleep score")} /><div><strong className="sleep-label">{r.label}</strong>
      <p>{t("{hours} hours asleep", { hours: number(r.hours) })}{r.vs_week_min !== null && Math.abs(r.vs_week_min) >= 10 ? " · " + (r.vs_week_min > 0
        ? t("{minutes} min more than your week's average", { minutes: r.vs_week_min }) : t("{minutes} min less than your week's average", { minutes: -r.vs_week_min })) : ""}</p></div></div>
    {Object.entries(s.parts).map(([k, p]) => p && <Bar key={k} name={k} value={p.percent} />)}
    <p className="habit-action">{r.tip}</p>
    {r.score >= data.good_night && <p className="sleep-xp">{t("A good night: +10 XP for your character.")}</p>}
  </section>;
}

function ReadinessCard({ data }: { data: Readiness }) {
  const r = data.readiness;
  return <section className="account-card sleep-readiness"><h2><HeartPulse size={20} aria-hidden="true" /> {t("Readiness today")}</h2>
    {!r ? <p>{t("Log last night's sleep or this morning's resting heart rate to see how ready you are.")}</p> : <>
      <div className="sleep-headline"><Ring score={r.score} label={t("Readiness")} /><div><strong className="sleep-label">{r.label}</strong><p>{r.advice}</p></div></div>
      {Object.entries(r.parts).map(([k, v]) => <Bar key={k} name={k} value={v!} />)}
      {data.notes.map(n => <p key={n} className="sleep-note" role="note">{n}</p>)}
      {r.missing.length > 0 && <p className="account-fine">{t("Not counted yet: {parts}.", { parts: r.missing.map(m => t(PART_NAME[m])).join(", ") })}{" "}
        {r.missing.includes("heart") ? t("Add your resting heart rate on a few mornings to include it.") : ""}</p>}
      <p className="account-fine">{t("An estimate to guide your day, not a medical reading.")} <Link href="/recovery">{t("Recovery map")}</Link></p></>}
  </section>;
}

function LogNight({ data, onSaved, open = false }: { data: Readiness; onSaved: () => void; open?: boolean }) {
  const n = data.night;
  const [night, setNight] = useState<Night>({ bed_time: n.bed_time ?? "23:00", wake_time: n.wake_time ?? "07:00", awakenings: n.awakenings ?? 0, sleep_quality: n.sleep_quality, resting_hr: n.resting_hr });
  const [busy, setBusy] = useState(false), [note, setNote] = useState("");
  const save = async () => {
    setBusy(true);
    try { const r = await saveNight(data.today, night); setNote(r.awarded_xp ? t("Saved. A good night: +{xp} XP.", { xp: r.awarded_xp }) : t("Saved.")); onSaved(); }
    catch (e) { setNote((e as Error).message); } finally { setBusy(false); }
  };
  const form = <div className="sleep-form">
    <div className="sleep-times"><label>{t("Went to sleep")}<input type="time" value={night.bed_time} onChange={e => setNight({ ...night, bed_time: e.target.value })} /></label>
      <label>{t("Woke up")}<input type="time" value={night.wake_time} onChange={e => setNight({ ...night, wake_time: e.target.value })} /></label></div>
    <p className="water-total"><strong>{t("{hours} hours", { hours: number(hoursBetween(night.bed_time, night.wake_time)) })}</strong></p>
    <div className="sleep-stepper" role="group" aria-label={t("Times you woke in the night")}><span>{t("Times you woke in the night")}</span>
      <button type="button" aria-label={t("One less")} disabled={night.awakenings <= 0} onClick={() => setNight({ ...night, awakenings: night.awakenings - 1 })}><Minus size={18} /></button>
      <strong aria-live="polite">{night.awakenings}</strong>
      <button type="button" aria-label={t("One more")} disabled={night.awakenings >= 20} onClick={() => setNight({ ...night, awakenings: night.awakenings + 1 })}><Plus size={18} /></button></div>
    <div className="day-choice" role="group" aria-label={t("How well you slept")}>{QUALITY.map(([k, label]) => <button key={k} type="button" aria-pressed={night.sleep_quality === k}
      onClick={() => setNight({ ...night, sleep_quality: night.sleep_quality === k ? null : k })}>{t(label)}</button>)}</div>
    <label>{t("Resting heart rate on waking (optional)")}<input type="number" inputMode="numeric" min={25} max={220} value={night.resting_hr ?? ""}
      onChange={e => setNight({ ...night, resting_hr: e.target.value ? Math.round(Number(e.target.value)) : null })} placeholder={t("beats a minute")} /></label>
    <p className="account-fine">{t("Before getting up, count your pulse at the wrist for 30 seconds and double it. Same time each morning.")}</p>
    <div className="account-actions"><button type="button" className="account-primary" disabled={busy} onClick={() => void save()}>{t("Save last night")}</button></div>
    {note && <p role="status">{note}</p>}
  </div>;
  return open ? <section className="account-card"><h2><BedDouble size={20} aria-hidden="true" /> {t("Last night")}</h2>{form}</section>
    : <details className="account-card sleep-edit"><summary>{t("Change last night")}</summary>{form}</details>;
}

function Nights({ data }: { data: Readiness }) {
  if (data.nights.length < 2) return null;
  const avg = Math.round(data.nights.reduce((n, x) => n + x.score, 0) / data.nights.length);
  return <section className="account-card"><h2>{t("Your last 14 nights")}</h2><p>{t("Average sleep score {avg}.", { avg })}</p>
    <ol className="sleep-nights" aria-label={t("Sleep score by night")}>{data.nights.map(n => <li key={n.day}
      title={`${date(n.day + "T12:00:00", { weekday: "short", day: "numeric", month: "short" })}: ${n.score} · ${number(n.hours)} h`}>
      <span className="sleep-night-bar" style={{ height: `${Math.max(6, n.score)}%`, background: scoreColour(n.score) }} />
      <span className="sr-only">{t("{day}: score {score}, {hours} hours", { day: date(n.day + "T12:00:00", { weekday: "long", day: "numeric", month: "short" }), score: n.score, hours: number(n.hours) })}</span>
      <small aria-hidden="true">{date(n.day + "T12:00:00", { weekday: "narrow" })}</small></li>)}</ol>
  </section>;
}

const nextAt = (clock: string) => { const [h, m] = clock.split(":").map(Number), d = new Date(); d.setHours(h, m, 0, 0); if (d.getTime() <= Date.now()) d.setDate(d.getDate() + 1); return d.getTime(); };
const clockOf = (ms: number) => date(new Date(ms), { hour: "numeric", minute: "2-digit" });

function SmartAlarm({ defaultWake }: { defaultWake: string }) {
  const [wake, setWake] = useState(defaultWake), [windowMin, setWindow] = useState(30), [motion, setMotion] = useState(false);
  const [plan, setPlan] = useState<ReturnType<typeof alarmPlan> | null>(null), [ringing, setRinging] = useState(false), [note, setNote] = useState("");
  const samples = useRef<{ at: number; strength: number }[]>([]), audio = useRef<AudioContext | null>(null), lock = useRef<{ release: () => Promise<void> } | null>(null), tone = useRef<ReturnType<typeof setInterval> | null>(null);
  const onMotion = useCallback((e: DeviceMotionEvent) => {
    const a = e.acceleration; if (!a) return;
    const strength = Math.hypot(a.x ?? 0, a.y ?? 0, a.z ?? 0); samples.current = [...samples.current.filter(s => Date.now() - s.at < 120000), { at: Date.now(), strength }];
  }, []);
  const stopAll = useCallback(() => {
    window.removeEventListener("devicemotion", onMotion); if (tone.current) clearInterval(tone.current); tone.current = null;
    void lock.current?.release().catch(() => {}); lock.current = null; setRinging(false); setPlan(null);
  }, [onMotion]);
  useEffect(() => () => stopAll(), [stopAll]);
  const beep = () => {   // a soft rising chime, louder each time
    const ctx = audio.current; if (!ctx) return; const o = ctx.createOscillator(), g = ctx.createGain(); o.type = "sine";
    o.frequency.setValueAtTime(440, ctx.currentTime); o.frequency.linearRampToValueAtTime(660, ctx.currentTime + 1.2);
    g.gain.setValueAtTime(0.0001, ctx.currentTime); g.gain.exponentialRampToValueAtTime(0.4, ctx.currentTime + 0.6); g.gain.exponentialRampToValueAtTime(0.0001, ctx.currentTime + 1.6);
    o.connect(g).connect(ctx.destination); o.start(); o.stop(ctx.currentTime + 1.7); navigator.vibrate?.([300, 200, 300]);
  };
  useEffect(() => {
    if (!plan || ringing) return;
    const id = setInterval(() => { if (shouldRing(plan, Date.now(), motion && restless(samples.current, Date.now()))) { setRinging(true); beep(); tone.current = setInterval(beep, 4000); } }, 15000);
    return () => clearInterval(id);
  }, [plan, ringing, motion]);
  const start = async () => {
    setNote(""); audio.current = audio.current ?? new AudioContext(); void audio.current.resume();
    try { lock.current = await (navigator as Navigator & { wakeLock?: { request: (k: "screen") => Promise<{ release: () => Promise<void> }> } }).wakeLock?.request("screen") ?? null; } catch { lock.current = null; }
    if (motion) {
      const ask = (DeviceMotionEvent as unknown as { requestPermission?: () => Promise<string> }).requestPermission;
      const allowed = ask ? await ask().then(r => r === "granted").catch(() => false) : typeof DeviceMotionEvent !== "undefined";
      if (allowed) window.addEventListener("devicemotion", onMotion); else { setMotion(false); setNote(t("Movement isn't available here, so the alarm uses sleep cycles only.")); }
    }
    setPlan(alarmPlan(Date.now(), nextAt(wake), windowMin));
  };
  const snooze = () => { if (tone.current) clearInterval(tone.current); tone.current = null; setRinging(false); const at = Date.now() + 9 * 60000; setPlan({ opens: at, wakeBy: at, target: at, cycleEnd: null }); };
  return <section className="account-card sleep-alarm"><h2><AlarmClock size={20} aria-hidden="true" /> {t("Smart alarm")}</h2>
    {ringing ? <div className="sleep-ringing" role="alert"><strong>{t("Good morning!")}</strong>
      <div className="account-actions"><button type="button" className="account-primary" onClick={stopAll}>{t("I'm up")}</button>
        <button type="button" className="account-secondary" onClick={snooze}>{t("Snooze 9 minutes")}</button></div></div>
    : plan ? <><p className="water-total"><strong>{t("Waking you between {from} and {to}", { from: clockOf(plan.opens), to: clockOf(plan.wakeBy) })}</strong></p>
        <p>{plan.cycleEnd ? t("Aiming for {time}, the end of a sleep cycle.", { time: clockOf(plan.target) }) : t("No sleep cycle ends in the window, so it rings at {time}.", { time: clockOf(plan.wakeBy) })}</p>
        <div className="account-actions"><button type="button" className="account-secondary" onClick={stopAll}>{t("Cancel alarm")}</button></div></>
    : <><p>{t("Wakes you in lighter sleep, up to {minutes} minutes before your time, so mornings feel easier.", { minutes: windowMin })}</p>
        <div className="sleep-times"><label>{t("Wake me by")}<input type="time" value={wake} onChange={e => setWake(e.target.value)} /></label>
          <label>{t("Wake-up window")}<select value={windowMin} onChange={e => setWindow(Number(e.target.value))}>{[15, 30, 45].map(m => <option key={m} value={m}>{t("{minutes} minutes", { minutes: m })}</option>)}</select></label></div>
        <label className="sleep-check"><input type="checkbox" checked={motion} onChange={e => setMotion(e.target.checked)} /> {t("Use my movement (phone on the mattress)")}</label>
        <div className="account-actions"><button type="button" className="account-primary" onClick={() => void start()}>{t("Start for tonight")}</button></div></>}
    {note && <p role="status">{note}</p>}
    <p className="account-fine">{t(ALARM_NOTE)}</p>
  </section>;
}
