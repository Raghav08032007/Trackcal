// Calm mind (Phase 22): a 10-second mood check-in and its trend, multi-day meditation courses, sleep stories and sounds, focus
// sounds with a timer, and a kind AI companion. Check-ins are sealed on the server; the companion's chat is never stored.
// Crisis words in the companion or in a note bring up helplines, and the companion is never a therapist or a diagnosis.
import { date, locale, number, t, msg } from "@/lib/i18n";
import { useCallback, useEffect, useMemo, useRef, useState, type CSSProperties, type FormEvent } from "react";
import Link, { useRouter, useSearch } from "@/lib/navigation";
import { useAccount } from "@/components/account-session";
import { Brain, CalendarCheck, Headphones, Lock, MessageCircleHeart, Moon, Pause, Play, Send, Sparkles, Square, Timer, Trash2, TrendingDown, TrendingUp, Minus, Volume2, Wind } from "lucide-react";
import { Helplines, MoodCheckin, MoodFace } from "@/components/mood-checkin";
import { FEELING_TEXT, SUGGESTION, lastDays, mindApi, moodLabel, rolling, type Overview, type Reply, type Turn } from "@/lib/mind";
import { COURSES, FOCUS_SOUNDS, SOUNDS, SOUND_NAME, STORIES, lineTimes, type Course, type SoundId, type Story } from "@/lib/mind-content";
import { MAX_SOUNDS, Soundscape, soundAvailable } from "@/lib/soundscape";
import { bell } from "@/lib/yoga/session";
import { chosenVoice, say } from "@/lib/workout-coach";
import { localeOf } from "@/lib/i18n/locales";

export const metadata = { title: msg("TrackCal — Calm mind") };

type Tab = "today" | "courses" | "sleep" | "focus" | "talk";
const TABS: [Tab, string, typeof Brain][] = [["today", msg("Today"), CalendarCheck], ["courses", msg("Courses"), Sparkles], ["sleep", msg("Sleep"), Moon], ["focus", msg("Focus"), Headphones], ["talk", msg("Talk"), MessageCircleHeart]];
const error = (e: unknown) => e instanceof Error ? e.message : t("Something went wrong.");
const weekday = (wd: number) => date(new Date(Date.UTC(2026, 10, 30 + wd, 12)), { weekday: "long" });   // 30 Nov 2026 is a Monday (the server's weekday 0)
const shortDay = (day: string) => date(day + "T12:00:00Z", { day: "numeric", month: "short" });
const clock = (ms: number) => { const s = Math.max(0, Math.ceil(ms / 1000)); return `${Math.floor(s / 60)}:${String(s % 60).padStart(2, "0")}`; };

export default function Page() {
  const { ready, user } = useAccount();
  if (!ready) return <main className="account-loading">{t("Loading…")}</main>;
  if (!user) return <main className="account-page"><section className="account-card"><h1>{t("Calm mind")}</h1><p>{t("Sign in to check in your mood, follow courses and keep your progress. Your check-ins are sealed on our server and only you can read them.")}</p><Link className="account-primary" href="/login?next=/mind">{t("Sign in")}</Link></section></main>;
  return <Mind />;
}

function Mind() {
  const [data, setData] = useState<Overview | null>(null), [problem, setProblem] = useState("");
  const search = useSearch(), router = useRouter();
  const tab = (TABS.find(([id]) => new URLSearchParams(search).get("tab") === id)?.[0] ?? "today") as Tab;
  const load = useCallback(() => mindApi<Overview>("").then(o => { setData(o); setProblem(""); }).catch(e => setProblem(error(e))), []);
  useEffect(() => { void load(); }, [load]);
  const sound = useRef<Soundscape | null>(null);
  const mixer = useCallback(() => (sound.current ??= new Soundscape()), []);   // stable, so the mixer's state isn't reset on every render
  useEffect(() => () => sound.current?.close(), []);
  const saveSession = useCallback(async (kind: string, item: string, minutes: number) => {
    try { await mindApi("sessions", "POST", { kind, item, minutes: Math.max(1, Math.min(240, Math.round(minutes))) }); void load(); return true; } catch { return false; }
  }, [load]);
  if (problem && !data) return <main className="ds-page mind-page"><p role="alert" className="camera-alert">{problem}</p></main>;
  if (!data) return <main className="ds-page mind-page"><div className="ds-skeleton mind-skeleton" aria-hidden="true" /></main>;
  const pick = (next: Tab) => router.replace(next === "today" ? "/mind" : `/mind?tab=${next}`);
  return <main className="ds-page mind-page">
    <section className="ds-hero mind-hero"><span className="ds-hero-orbit" aria-hidden="true" /><span className="mind-hero-glow" aria-hidden="true" />
      <span className="eyebrow">{t("CALM MIND")}</span><h1>{t("How are you, really?")}</h1>
      <p>{t("Check in in ten seconds, follow a short course, drift off to a story, or talk it through.")}</p>
      <dl className="mind-hero-stats">
        <div><dt>{t("Days in a row")}</dt><dd>{number(data.trend.streak)}</dd></div>
        <div><dt>{t("Calm minutes this week")}</dt><dd>{number(Object.values(data.minutes_week).reduce((a, b) => a + b, 0))}</dd></div>
      </dl></section>
    <div className="mind-tabs" role="tablist" aria-label={t("Calm mind sections")}>
      {TABS.map(([id, label, Icon]) => <button key={id} type="button" role="tab" aria-selected={tab === id} onClick={() => pick(id)}><Icon size={17} aria-hidden="true" />{t(label)}</button>)}
    </div>
    <div role="tabpanel" className="mind-panel" key={tab}>
      {tab === "today" && <TodayTab data={data} onChange={() => void load()} onOpen={pick} />}
      {tab === "courses" && <CoursesTab data={data} save={saveSession} />}
      {tab === "sleep" && <SleepTab mixer={mixer} save={saveSession} />}
      {tab === "focus" && <FocusTab mixer={mixer} save={saveSession} />}
      {tab === "talk" && <TalkTab minor={data.minor} mood={data.checkin?.mood ?? null} />}
    </div>
  </main>;
}

// ── Today: the check-in, the trend, today's pick ────────────────────────────────────────────────────────────────────

function nextCourse(data: Overview): { course: Course; day: number } | null {
  for (const course of COURSES) { const done = data.courses[course.id] ?? []; if (done.length < course.days.length) return { course, day: done.length + 1 }; }
  return null;
}

function TodayTab({ data, onChange, onOpen }: { data: Overview; onChange: () => void; onOpen: (tab: Tab) => void }) {
  const next = nextCourse(data), tr = data.trend;
  const [erasing, setErasing] = useState(false), [note, setNote] = useState("");
  async function erase() {
    if (!window.confirm(t("Erase every mood check-in and session? This can't be undone."))) return;
    setErasing(true);
    try { await mindApi("erase", "POST", { confirm: "DELETE" }); setNote(t("Erased.")); onChange(); } catch (e) { setNote(error(e)); } finally { setErasing(false); }
  }
  return <>
    <section className="ds-card mind-card" aria-labelledby="h-checkin"><h2 id="h-checkin">{data.checkin ? t("Today's check-in") : t("How are you feeling?")}</h2>
      <p className="ds-sub">{t("One tap is enough. It takes ten seconds.")}</p>
      <MoodCheckin initial={data.checkin} onSaved={onChange} /></section>
    {data.low_notice && <section className="ds-card mind-card mind-low"><p>{data.low_notice}</p><Helplines /></section>}
    <TrendCard data={data} />
    {next && <section className="ds-card mind-card mind-pick" aria-labelledby="h-pick"><span className={`mind-pick-icon is-${next.course.tone}`} aria-hidden="true"><Sparkles size={22} /></span>
      <div><h2 id="h-pick">{t("Today's pick")}</h2><p><strong>{t(next.course.title)}</strong> · {t("Day {n}: {title}", { n: next.day, title: t(next.course.days[next.day - 1].title) })} · {t("{n} min", { n: next.course.days[next.day - 1].minutes })}</p></div>
      <button type="button" className="ds-btn ds-btn-primary" onClick={() => onOpen("courses")}><Play size={16} aria-hidden="true" />{t("Start")}</button></section>}
    {tr.count_7 === 0 && !data.days.length ? null : <section className="mind-week" aria-label={t("Calm minutes this week")}>
      {(["course", "story", "sleep", "focus"] as const).map(k => <div key={k} className="mind-week-stat"><strong>{number(data.minutes_week[k] ?? 0)}</strong><span>{t({ course: msg("min of courses"), story: msg("min of stories"), sleep: msg("min of sleep sounds"), focus: msg("min of focus") }[k])}</span></div>)}
    </section>}
    <section className="mind-privacy"><p><Lock size={15} aria-hidden="true" /> {t("Your check-ins are encrypted before they are saved, and only you can read them. The companion's chats are never stored.")}</p>
      {data.days.length > 0 && <button type="button" className="ds-btn ds-btn-quiet mind-erase" disabled={erasing} onClick={() => void erase()}><Trash2 size={16} aria-hidden="true" />{t("Erase my mood data")}</button>}
      {note && <p role="status">{note}</p>}</section>
  </>;
}

function TrendCard({ data }: { data: Overview }) {
  const tr = data.trend, points = useMemo(() => lastDays(data.days, data.today, 30), [data]), avg = useMemo(() => rolling(points), [points]);
  const [hover, setHover] = useState<number | null>(null);
  const headline = tr.direction === "up" ? t("Your mood is rising over the last two weeks.") : tr.direction === "down" ? t("Your mood has dipped over the last two weeks.")
    : tr.direction === "steady" ? t("Your mood has been steady over the last two weeks.") : t("Check in on 4 different days to see your trend.");
  const Icon = tr.direction === "up" ? TrendingUp : tr.direction === "down" ? TrendingDown : Minus;
  const W = 300, H = 120, bw = W / points.length, y = (m: number) => H - 8 - (m / 5) * (H - 20);
  const line: string[][] = [];   // the average line, broken where there are too few check-ins
  let run: string[] = [];
  avg.forEach((v, i) => { if (v === null) { if (run.length > 1) line.push(run); run = []; } else run.push(`${(i * bw + bw / 2).toFixed(1)},${y(v).toFixed(1)}`); });
  if (run.length > 1) line.push(run);
  const shown = hover !== null ? points[hover] : null;
  return <section className="ds-card mind-card mind-trend" aria-labelledby="h-trend">
    <h2 id="h-trend">{t("Your mood, last 30 days")}</h2>
    <p className={`mind-trend-head is-${tr.direction ?? "none"}`}>{tr.direction && <Icon size={18} aria-hidden="true" />} {headline}</p>
    {tr.average_7 !== null && <p className="ds-sub">{t("This week: {a} ({label})", { a: number(tr.average_7, { maximumFractionDigits: 1 }), label: t(moodLabel(tr.average_7)) })}
      {tr.average_prev_7 !== null ? " · " + t("the week before: {b}", { b: number(tr.average_prev_7, { maximumFractionDigits: 1 }) }) : ""}</p>}
    <div className="mind-chart-wrap">
      <div className="mind-tip" role="status" aria-live="polite" style={{ "--x": hover === null ? 0 : (hover + 0.5) / points.length } as CSSProperties} data-on={shown ? "" : undefined}>
        {shown && <>{shortDay(shown.day)} · {shown.mood ? t(moodLabel(shown.mood)) : t("No check-in")}</>}</div>
      <svg className="mind-chart" viewBox={`0 0 ${W} ${H}`} preserveAspectRatio="none" role="img" aria-label={t("Daily mood bars with a 7-day average line")} onMouseLeave={() => setHover(null)}>
        {[1, 3, 5].map(v => <line key={v} x1="0" x2={W} y1={y(v)} y2={y(v)} className="mind-grid" />)}
        {points.map((p, i) => <g key={p.day} onMouseEnter={() => setHover(i)}>
          <rect x={i * bw} y="0" width={bw} height={H} fill="transparent" />
          {p.mood !== null && <rect className="mind-bar" x={i * bw + 1} y={y(p.mood)} width={Math.max(1, bw - 2)} height={H - 8 - y(p.mood)} rx="2" style={{ animationDelay: `${i * 12}ms` }} data-on={hover === i ? "" : undefined} />}
        </g>)}
        {line.map((run, i) => <polyline key={i} className="mind-avg" points={run.join(" ")} />)}
      </svg>
      <div className="mind-legend"><span><i className="mind-key-bar" />{t("Each day's check-in")}</span><span><i className="mind-key-line" />{t("7-day average")}</span></div>
    </div>
    <ul className="mind-insights">
      {tr.streak > 1 && <li>{t("{n} days in a row. Lovely consistency.", { n: tr.streak })}</li>}
      {tr.best_weekday !== null && <li>{t("{day}s tend to be your best days.", { day: weekday(tr.best_weekday) })}</li>}
      {tr.sleep && tr.sleep.difference >= 0.4 && <li>{t("After 7 hours of sleep or more your mood averages {a}; after less than 6 hours, {b}.", { a: number(tr.sleep.rested, { maximumFractionDigits: 1 }), b: number(tr.sleep.short, { maximumFractionDigits: 1 }) })} <Link href="/sleep">{t("Sleep")}</Link></li>}
      {tr.feelings.length > 0 && <li>{t("Felt most often this month: {list}", { list: tr.feelings.map(f => t(FEELING_TEXT[f])).join(", ") })}</li>}
    </ul>
    <details className="mind-table"><summary>{t("Show as a table")}</summary><table><thead><tr><th scope="col">{t("Day")}</th><th scope="col">{t("Mood")}</th></tr></thead>
      <tbody>{points.filter(p => p.mood !== null).reverse().map(p => <tr key={p.day}><td>{shortDay(p.day)}</td><td>{p.mood} · {t(moodLabel(p.mood!))}</td></tr>)}</tbody></table></details>
  </section>;
}

// ── Courses ─────────────────────────────────────────────────────────────────────────────────────────────────────────

function CoursesTab({ data, save }: { data: Overview; save: (kind: string, item: string, minutes: number) => Promise<boolean> }) {
  const [playing, setPlaying] = useState<{ course: Course; day: number } | null>(null);
  if (playing) return <CoursePlayer course={playing.course} day={playing.day} onClose={() => setPlaying(null)} save={save} />;
  return <section className="mind-courses" aria-label={t("Courses")}>
    <p className="ds-lead">{t("Short guided sessions, one a day. Each day builds on the one before.")}</p>
    {COURSES.map(course => {
      const done = data.courses[course.id] ?? [], next = done.length + 1;
      return <article key={course.id} className={`ds-card mind-course is-${course.tone}`}>
        <header><h3>{t(course.title)}</h3><p className="ds-sub">{t(course.about)}</p>
          <p className="mind-course-count">{t("{done} of {total} days", { done: done.length, total: course.days.length })}</p></header>
        <ol className="mind-days">{course.days.map((d, i) => {
          const n = i + 1, finished = done.includes(n), open = n <= next;
          return <li key={n} data-done={finished || undefined}>
            <button type="button" disabled={!open} onClick={() => setPlaying({ course, day: n })} aria-label={open ? t("Day {n}: {title}", { n, title: t(d.title) }) : t("Day {n} opens after day {m}", { n, m: n - 1 })}>
              <span className="mind-day-n">{finished ? "✓" : open ? n : <Lock size={13} aria-hidden="true" />}</span>
              <span className="mind-day-title">{t(d.title)}</span><span className="mind-day-min">{t("{n} min", { n: d.minutes })}</span></button></li>;
        })}</ol>
      </article>;
    })}
  </section>;
}

function CoursePlayer({ course, day, onClose, save }: { course: Course; day: number; onClose: () => void; save: (kind: string, item: string, minutes: number) => Promise<boolean> }) {
  const d = course.days[day - 1], total = d.minutes * 60000, times = useMemo(() => lineTimes(d), [d]);
  const [running, setRunning] = useState(false), [paused, setPaused] = useState(false), [elapsed, setElapsed] = useState(0), [line, setLine] = useState(-1), [voice, setVoice] = useState(true), [done, setDone] = useState("");
  const base = useRef(0), from = useRef(0), spoken = useRef(-1);
  useEffect(() => {
    if (!running || paused) return;
    const id = setInterval(() => {
      const ms = base.current + performance.now() - from.current;
      const due = times.filter(s => s * 1000 <= ms).length - 1;
      if (due > spoken.current) { spoken.current = due; setLine(due); if (voice) say(d.lines[due]); }
      setElapsed(ms);
      if (ms >= total) { setRunning(false); bell(); void save("course", `course:${course.id}:${day}`, d.minutes).then(ok => setDone(ok ? t("Day {n} done. See you tomorrow.", { n: day }) : t("Finished, but it couldn't be saved. Check your connection."))); }
    }, 250);
    return () => clearInterval(id);
  }, [running, paused, times, voice, d, total, save, course.id, day]);
  useEffect(() => () => { try { window.speechSynthesis?.cancel(); } catch { /* no speech */ } }, []);
  const start = () => { base.current = 0; from.current = performance.now(); spoken.current = -1; setLine(-1); setElapsed(0); setDone(""); setPaused(false); setRunning(true); bell(0.18); };
  const pause = () => { if (paused) { from.current = performance.now(); setPaused(false); } else { base.current = elapsed; setPaused(true); try { window.speechSynthesis?.cancel(); } catch { /* no speech */ } } };
  return <section className={`ds-card mind-player is-${course.tone}`} aria-labelledby="h-player">
    <button type="button" className="ds-btn ds-btn-quiet mind-back" onClick={onClose}>{t("All courses")}</button>
    <p className="eyebrow">{t(course.title)} · {t("Day {n}", { n: day })}</p><h2 id="h-player">{t(d.title)}</h2>
    <div className="mind-orb" data-running={running && !paused || undefined} style={{ "--done": elapsed / total } as CSSProperties}>
      <div className="mind-orb-ring" role="timer" aria-label={t("{time} left", { time: clock(total - elapsed) })}><strong>{clock(total - elapsed)}</strong></div></div>
    <p className="mind-line" aria-live="polite">{line >= 0 ? t(d.lines[line]) : t("Find a quiet place and sit or lie comfortably.")}</p>
    {done && <p className="mind-saved" role="status">{done}</p>}
    <div className="ds-buttons">
      {!running ? <button type="button" className="ds-btn ds-btn-primary" onClick={start}><Play size={16} aria-hidden="true" />{done ? t("Again") : t("Begin")}</button>
        : <><button type="button" className="ds-btn ds-btn-primary" onClick={pause}>{paused ? <><Play size={16} aria-hidden="true" />{t("Resume")}</> : <><Pause size={16} aria-hidden="true" />{t("Pause")}</>}</button>
          <button type="button" className="ds-btn ds-btn-quiet" onClick={() => { setRunning(false); try { window.speechSynthesis?.cancel(); } catch { /* no speech */ } }}><Square size={14} aria-hidden="true" />{t("End")}</button></>}
      <label className="mind-toggle"><input type="checkbox" checked={voice} onChange={e => setVoice(e.target.checked)} /> {t("Spoken guidance")}</label>
    </div>
  </section>;
}

// ── Sleep: stories and sounds ───────────────────────────────────────────────────────────────────────────────────────

type MixerProps = { mixer: () => Soundscape; save: (kind: string, item: string, minutes: number) => Promise<boolean> };

function SleepTab({ mixer, save }: MixerProps) {
  const [story, setStory] = useState<Story | null>(null);
  return <>
    {story ? <StoryPlayer story={story} mixer={mixer} save={save} onClose={() => setStory(null)} />
      : <section aria-labelledby="h-stories"><h2 id="h-stories" className="mind-h2">{t("Sleep stories")}</h2>
        <p className="ds-lead">{t("A short story read slowly in your language, with a sound that carries on after it ends.")}</p>
        <div className="mind-stories">{STORIES.map(s => <button key={s.id} type="button" className={`mind-story is-${s.tone}`} onClick={() => setStory(s)}>
          <span className="mind-story-moon" aria-hidden="true"><Moon size={22} /></span><strong>{t(s.title)}</strong><span>{t(s.about)}</span>
          <span className="mind-story-sound"><Volume2 size={14} aria-hidden="true" /> {t(SOUND_NAME[s.sound])}</span></button>)}</div></section>}
    <Mixer mixer={mixer} save={save} />
  </>;
}

function speak(text: string, onEnd: () => void): boolean {
  try {
    if (!window.speechSynthesis || typeof SpeechSynthesisUtterance === "undefined") return false;
    const u = new SpeechSynthesisUtterance(t(text)); u.lang = localeOf(locale()).format; const v = chosenVoice(); if (v) u.voice = v;
    u.rate = 0.82; u.pitch = 0.95; u.onend = onEnd; u.onerror = onEnd; window.speechSynthesis.speak(u); return true;
  } catch { return false; }
}

function StoryPlayer({ story, mixer, save, onClose }: MixerProps & { story: Story; onClose: () => void }) {
  const [index, setIndex] = useState(-1), [ended, setEnded] = useState(false), [voice, setVoice] = useState(true);
  const started = useRef(0), timer = useRef<ReturnType<typeof setTimeout> | null>(null), live = useRef(true);
  const stop = useCallback(() => { live.current = false; if (timer.current) clearTimeout(timer.current); try { window.speechSynthesis?.cancel(); } catch { /* no speech */ } }, []);
  useEffect(() => () => stop(), [stop]);
  const show = useCallback((i: number) => {
    if (!live.current) return;
    if (i >= story.lines.length) { setEnded(true); setIndex(story.lines.length - 1); void save("story", `story:${story.id}`, (performance.now() - started.current) / 60000); return; }
    setIndex(i);
    const next = () => { if (live.current) timer.current = setTimeout(() => show(i + 1), 3500); };
    if (!(voice && speak(story.lines[i], next))) timer.current = setTimeout(() => show(i + 1), 9000);   // no voice: read along
  }, [story, voice, save]);
  const begin = () => {
    live.current = true; started.current = performance.now(); setEnded(false);
    const m = mixer(); if (!m.has(story.sound)) m.toggle(story.sound, 0.45);
    show(0);
  };
  return <section className={`ds-card mind-player mind-story-player is-${story.tone}`} aria-labelledby="h-story">
    <button type="button" className="ds-btn ds-btn-quiet mind-back" onClick={() => { stop(); onClose(); }}>{t("All stories")}</button>
    <p className="eyebrow">{t("SLEEP STORY")}</p><h2 id="h-story">{t(story.title)}</h2>
    <div className="mind-stars" aria-hidden="true">{Array.from({ length: 14 }, (_, i) => <i key={i} style={{ "--i": i } as CSSProperties} />)}</div>
    <p className="mind-story-line" aria-live="polite" key={index}>{index >= 0 ? t(story.lines[index]) : t(story.about)}</p>
    {index >= 0 && <div className="mind-progress" aria-hidden="true"><span style={{ width: `${((index + 1) / story.lines.length) * 100}%` }} /></div>}
    {ended && <p className="mind-saved" role="status">{t("The story has ended. The sound carries on; set a timer below.")}</p>}
    <div className="ds-buttons">
      {index < 0 || ended ? <button type="button" className="ds-btn ds-btn-primary" onClick={begin}><Play size={16} aria-hidden="true" />{ended ? t("Again") : t("Begin the story")}</button>
        : <button type="button" className="ds-btn ds-btn-quiet" onClick={() => { stop(); setIndex(-1); }}><Square size={14} aria-hidden="true" />{t("Stop")}</button>}
      <label className="mind-toggle"><input type="checkbox" checked={voice} disabled={index >= 0 && !ended} onChange={e => setVoice(e.target.checked)} /> {t("Read aloud")}</label>
    </div>
  </section>;
}

function Mixer({ mixer, save }: MixerProps) {
  const [playing, setPlaying] = useState<SoundId[]>([]), [volumes, setVolumes] = useState<Record<string, number>>({}), [minutes, setMinutes] = useState(30), [note, setNote] = useState("");
  const since = useRef<number | null>(null), available = soundAvailable();
  const record = useCallback((ids: SoundId[]) => {
    if (since.current !== null && ids.length) { const min = (performance.now() - since.current) / 60000; if (min >= 1) void save("sleep", `sleep:${ids.slice(0, 3).join("+")}`, min); }
  }, [save]);
  useEffect(() => { const m = mixer(); setPlaying(m.playing()); }, [mixer]);
  const toggle = (id: SoundId) => {
    const m = mixer(), before = m.playing();
    if (!m.toggle(id, volumes[id] ?? 0.7)) { setNote(available ? t("Up to {n} sounds at once.", { n: MAX_SOUNDS }) : t("Sound isn't available in this browser.")); return; }
    setNote(""); const now = m.playing(); setPlaying(now);
    if (!before.length && now.length) { since.current = performance.now(); m.sleepTimer(minutes, () => { record(now); since.current = null; setPlaying([]); }); }
    if (before.length && !now.length) { record(before); since.current = null; m.sleepTimer(0); }
  };
  const stopAll = () => { const m = mixer(); record(m.playing()); since.current = null; m.stopAll(); setPlaying([]); };
  const setTimer = (v: number) => { setMinutes(v); const m = mixer(); if (m.playing().length) m.sleepTimer(v, () => { record(m.playing()); since.current = null; setPlaying([]); }); };
  return <section className="ds-card mind-card mind-mixer" aria-labelledby="h-mixer">
    <h2 id="h-mixer"><Volume2 size={20} aria-hidden="true" /> {t("Sleep sounds")}</h2>
    <p className="ds-sub">{t("Mix up to 3 sounds. They are made on your phone, so they work offline.")}</p>
    <div className="mind-sounds">{SOUNDS.map(s => <button key={s.id} type="button" className={`mind-sound is-${s.id}`} aria-pressed={playing.includes(s.id)} onClick={() => toggle(s.id)}>
      <span className="mind-sound-wave" aria-hidden="true"><i /><i /><i /></span>{t(s.name)}</button>)}</div>
    {playing.length > 0 && <div className="mind-volumes">{playing.map(id => <label key={id}>{t(SOUND_NAME[id])}
      <input type="range" min="0" max="1" step="0.05" value={volumes[id] ?? 0.7} onChange={e => { const v = Number(e.target.value); setVolumes(x => ({ ...x, [id]: v })); mixer().volume(id, v); }} /></label>)}</div>}
    <div className="mind-mixer-foot">
      <label><Timer size={16} aria-hidden="true" /> {t("Fade out after")}<select value={minutes} onChange={e => setTimer(Number(e.target.value))}>
        {[15, 30, 45, 60, 90].map(m => <option key={m} value={m}>{t("{n} min", { n: m })}</option>)}<option value={0}>{t("Keep playing")}</option></select></label>
      {playing.length > 0 && <button type="button" className="ds-btn ds-btn-quiet" onClick={stopAll}><Square size={14} aria-hidden="true" />{t("Stop all")}</button>}
    </div>
    {note && <p role="status" className="ds-sub">{note}</p>}
  </section>;
}

// ── Focus ───────────────────────────────────────────────────────────────────────────────────────────────────────────

function FocusTab({ mixer, save }: MixerProps) {
  const [soundId, setSoundId] = useState<SoundId>("brown"), [length, setLength] = useState(25), [running, setRunning] = useState(false), [left, setLeft] = useState(25 * 60000), [done, setDone] = useState("");
  const end = useRef(0);
  useEffect(() => { if (!running) setLeft(length * 60000); }, [length, running]);
  useEffect(() => {
    if (!running) return;
    const id = setInterval(() => {
      const ms = end.current - Date.now(); setLeft(ms);
      if (ms <= 0) { setRunning(false); const m = mixer(); if (m.has(soundId)) m.toggle(soundId); bell(); void save("focus", `focus:${soundId}`, length); setDone(t("Well done. Take a {n}-minute break: stand up, stretch, look far away.", { n: length >= 50 ? 10 : 5 })); }
    }, 500);
    return () => clearInterval(id);
  }, [running, mixer, soundId, save, length]);
  const start = () => { const m = mixer(); m.stopAll(); m.sleepTimer(0); m.toggle(soundId, 0.6); end.current = Date.now() + length * 60000; setDone(""); setRunning(true); };
  const stop = () => { const m = mixer(); m.stopAll(); setRunning(false); const used = length - left / 60000; if (used >= 1) void save("focus", `focus:${soundId}`, used); };
  const total = length * 60000;
  return <section className="ds-card mind-card mind-focus" aria-labelledby="h-focus">
    <h2 id="h-focus"><Headphones size={20} aria-hidden="true" /> {t("Focus session")}</h2>
    <p className="ds-sub">{t("Steady sound that covers noise, and a timer that tells you when to rest.")}</p>
    <fieldset disabled={running}><legend>{t("Sound")}</legend><div className="mind-chips">{FOCUS_SOUNDS.map(id => <button key={id} type="button" className="ds-chip" aria-pressed={soundId === id} onClick={() => setSoundId(id)}>{t(SOUND_NAME[id])}</button>)}</div></fieldset>
    <fieldset disabled={running}><legend>{t("Length")}</legend><div className="mind-chips">{[25, 50].map(m => <button key={m} type="button" className="ds-chip" aria-pressed={length === m} onClick={() => setLength(m)}>{t("{n} min", { n: m })}</button>)}</div></fieldset>
    <div className="mind-orb is-focus" data-running={running || undefined} style={{ "--done": 1 - left / total } as CSSProperties}>
      <div className="mind-orb-ring" role="timer" aria-label={t("{time} left", { time: clock(left) })}><strong>{clock(left)}</strong></div></div>
    {done && <p className="mind-saved" role="status">{done}</p>}
    <div className="ds-buttons">{running ? <button type="button" className="ds-btn ds-btn-quiet" onClick={stop}><Square size={14} aria-hidden="true" />{t("Stop")}</button>
      : <button type="button" className="ds-btn ds-btn-primary" onClick={start}><Play size={16} aria-hidden="true" />{t("Start focusing")}</button>}</div>
    <p className="ds-sub"><Wind size={14} aria-hidden="true" /> <Link href="/yoga?tab=breathing">{t("Feeling scattered? Two minutes of slow breathing first.")}</Link></p>
  </section>;
}

// ── Talk: the companion ─────────────────────────────────────────────────────────────────────────────────────────────

function TalkTab({ minor, mood }: { minor: boolean; mood: number | null }) {
  const [turns, setTurns] = useState<Turn[]>([]), [text, setText] = useState(""), [busy, setBusy] = useState(false), [problem, setProblem] = useState(""), [help, setHelp] = useState(minor);
  const end = useRef<HTMLDivElement>(null);
  useEffect(() => { end.current?.scrollIntoView?.({ block: "nearest", behavior: "smooth" }); }, [turns, busy]);
  async function send(e: FormEvent) {
    e.preventDefault(); const message = text.trim(); if (!message || busy) return;
    setBusy(true); setProblem(""); setText("");
    const history = turns.slice(-6).map(({ role, text }) => ({ role, text }));
    setTurns(cur => [...cur, { role: "user", text: message }]);
    try {
      const r = await mindApi<Reply>("companion", "POST", { message, history, mood });
      setTurns(cur => [...cur, { role: "assistant", text: r.reply, suggest: r.suggest }]); if (r.helplines) setHelp(true);
    } catch (failure) { setProblem(error(failure)); setTurns(cur => cur.slice(0, -1)); setText(message); }
    finally { setBusy(false); }
  }
  return <section className="ds-card mind-card mind-talk" aria-labelledby="h-talk">
    <h2 id="h-talk"><MessageCircleHeart size={20} aria-hidden="true" /> {t("Talk it through")}</h2>
    <p className="ds-sub">{minor ? t("The companion is for adults. If something is worrying you, talk to a parent, a teacher or another adult you trust.")
      : t("A kind listener for a hard moment. It's an AI, not a therapist, and it can't help in an emergency. Nothing you write here is saved.")}</p>
    {!minor && <div className="mind-chat" aria-live="polite">
      {turns.length === 0 && <div className="mind-starters">{[msg("I can't switch off tonight."), msg("I'm stressed about work."), msg("I feel a bit low today.")].map(s => <button key={s} type="button" className="ds-chip" onClick={() => setText(t(s))}>{t(s)}</button>)}</div>}
      {turns.map((turn, i) => <div key={i} className={`mind-bubble is-${turn.role}`}>
        {turn.role === "assistant" && <span className="mind-bubble-face" aria-hidden="true"><MoodFace mood={4} size={26} /></span>}
        <p>{turn.text}</p>
        {turn.suggest && turn.suggest !== "none" && <Link className="ds-chip mind-suggest" href={SUGGESTION[turn.suggest].href}>{t(SUGGESTION[turn.suggest].label)}</Link>}
      </div>)}
      {busy && <div className="mind-bubble is-assistant mind-typing" aria-label={t("Writing…")}><i /><i /><i /></div>}
      <div ref={end} />
    </div>}
    {problem && <p role="alert" className="camera-alert">{problem}</p>}
    {!minor && <form className="mind-compose" onSubmit={e => void send(e)}>
      <label className="sr-only" htmlFor="mind-msg">{t("Your message")}</label>
      <textarea id="mind-msg" value={text} maxLength={500} rows={2} placeholder={t("How are you feeling?")} onChange={e => setText(e.target.value)}
        onKeyDown={e => { if (e.key === "Enter" && !e.shiftKey) { e.preventDefault(); void send(e as unknown as FormEvent); } }} />
      <button type="submit" className="ds-btn ds-btn-primary" disabled={busy || !text.trim()} aria-label={t("Send")}><Send size={18} aria-hidden="true" /></button>
    </form>}
    {help ? <Helplines /> : <button type="button" className="ds-btn ds-btn-quiet mind-help-open" onClick={() => setHelp(true)}>{t("Need to talk to a person now?")}</button>}
  </section>;
}

