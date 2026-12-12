// Cycle tracking (Phase 21): periods, symptoms and mood; the next period, the fertile window and today's phase; training
// and food ideas for each phase; pregnancy, after-birth and perimenopause modes; partner sharing; and a privacy mode
// (records sealed on the server, an optional PIN for this screen, and hiding it from Today and search).
// Predictions are estimates from what is logged: never birth control, never a diagnosis.
import { date, number, t, msg } from "@/lib/i18n";
import { useCallback, useEffect, useMemo, useState, type CSSProperties } from "react";
import Link from "@/lib/navigation";
import { useAccount } from "@/components/account-session";
import { AlertTriangle, Baby, CalendarHeart, ChevronLeft, ChevronRight, Droplet, Dumbbell, EyeOff, Flower2, HeartHandshake, LockKeyhole, Salad, ShieldCheck, Sparkles, Trash2, X } from "lucide-react";
import { CONTRACEPTION_TEXT, EMPTY, FLOW_TEXT, GOAL_TEXT, MODE_TEXT, MODE_TIPS, MOOD_TEXT, NOTICE_TEXT, PHASE_TEXT, PHASE_TIPS, SHOW_TEXT, SYMPTOM_TEXT, URGENT_NOTICES,
  addDays, countdown, cycleApi, keepToken, monthCells, parseDay, remember, type Entry, type Flow, type Mode, type Overview, type Ready, type Settings, type Share } from "@/lib/cycle";

export const metadata = { title: msg("TrackCal — Cycle") };

export default function Page() {
  const { ready, user } = useAccount();
  if (!ready) return <main className="account-loading">{t("Loading…")}</main>;
  if (!user) return <main className="account-page"><section className="account-card"><h1>{t("Cycle")}</h1><p>{t("Sign in to track your cycle. Your records are sealed on our server and only you can read them.")}</p><Link className="account-primary" href="/login?next=/cycle">{t("Sign in")}</Link></section></main>;
  return <Cycle />;
}

const longDay = (day: string) => date(parseDay(day), { weekday: "long", day: "numeric", month: "long" });
const shortDay = (day: string) => date(parseDay(day), { day: "numeric", month: "short" });
const error = (e: unknown) => e instanceof Error ? e.message : t("Something went wrong.");

function Cycle() {
  const [data, setData] = useState<Overview | null>(null), [problem, setProblem] = useState(""), [note, setNote] = useState("");
  const [open, setOpen] = useState<string | null>(null);
  const load = useCallback(() => cycleApi<Overview>("").then(o => { setData(o); remember(o); setProblem(""); }).catch(e => setProblem(error(e))), []);
  useEffect(() => { void load(); }, [load]);
  const done = (text: string) => { setNote(text); void load(); };

  if (problem && !data) return <main className="ds-page cyc-page"><p role="alert" className="camera-alert">{problem}</p></main>;
  if (!data) return <main className="ds-page cyc-page"><div className="ds-skeleton cyc-skeleton" aria-hidden="true" /></main>;
  if (data.locked) return <main className="ds-page cyc-page"><PinLock data={data} onOpen={() => void load()} /></main>;
  return <main className="ds-page cyc-page">
    {!data.set_up ? <Setup adult={data.adult} onDone={() => done(t("Cycle tracking is set up."))} /> : <>
      <Hero o={data} onLog={() => setOpen(data.today)} />
      {problem && <p role="alert" className="camera-alert">{problem}</p>}
      {note && <p role="status" className="cyc-note">{note}</p>}
      {data.notices.length > 0 && <Notices codes={data.notices} />}
      {data.settings.goal === "avoid" && data.settings.mode === "cycle" && <p className="cyc-warn"><ShieldCheck size={18} aria-hidden="true" />{t("Predictions can't prevent pregnancy, even with regular cycles. Ask a doctor or nurse about contraception that suits you.")}</p>}
      <Calendar o={data} onPick={setOpen} />
      {data.settings.mode === "cycle" || data.settings.mode === "perimenopause" ? <Tips o={data} /> : <ModeTips mode={data.settings.mode} />}
      {data.settings.mode !== "pregnancy" && <Insights o={data} />}
      <SettingsPanel o={data} onSaved={done} onError={setProblem} />
      <Privacy o={data} onSaved={done} onError={setProblem} />
      {data.adult && <Sharing onError={setProblem} />}
      {open && <LogSheet o={data} day={open} onClose={() => setOpen(null)} onSaved={() => { setOpen(null); done(t("Saved.")); }} />}
    </>}
    <p className="health-disclaimer">{t("TrackCal's predictions are estimates from what you log. They are not birth control or a fertility treatment: don't rely on them to avoid or plan a pregnancy. For anything that worries you, see a doctor.")}</p>
  </main>;
}

// ── Locked ──────────────────────────────────────────────────────────────────────────────────────────────────────────

function PinLock({ data, onOpen }: { data: Overview; onOpen: () => void }) {
  const [pin, setPin] = useState(""), [problem, setProblem] = useState(""), [busy, setBusy] = useState(false), [password, setPassword] = useState("");
  const unlock = async () => {
    setBusy(true); setProblem("");
    try { const r = await cycleApi<{ token: string }>("unlock", "POST", { pin }); keepToken(r.token); onOpen(); }
    catch (e) { setProblem(error(e)); setPin(""); } finally { setBusy(false); }
  };
  const remove = async () => {
    setBusy(true); setProblem("");
    try { await cycleApi("pin/remove", "POST", { password }); keepToken(null); onOpen(); } catch (e) { setProblem(error(e)); } finally { setBusy(false); }
  };
  const erase = async () => {
    if (!window.confirm(t("Erase every cycle record, your PIN and your shares? This can't be undone."))) return;
    setBusy(true);
    try { await cycleApi("erase", "POST", { confirm: "DELETE" }); keepToken(null); onOpen(); } catch (e) { setProblem(error(e)); } finally { setBusy(false); }
  };
  return <section className="ds-card cyc-lock" aria-labelledby="h-lock">
    <span className="cyc-lock-icon" aria-hidden="true"><LockKeyhole size={30} /></span>
    <h1 id="h-lock">{t("Your cycle is locked")}</h1>
    <p className="ds-sub">{t("Enter your cycle PIN. It stays open in this tab for 15 minutes.")}</p>
    {!data.pin_locked ? <form onSubmit={e => { e.preventDefault(); void unlock(); }} className="cyc-lock-form">
      <label className="onb-field">{t("PIN")}<input type="password" inputMode="numeric" autoComplete="off" pattern="\d{4,8}" minLength={4} maxLength={8} required autoFocus value={pin} onChange={e => setPin(e.target.value.replace(/\D/g, ""))} /></label>
      <button type="submit" className="ds-btn ds-btn-primary" disabled={busy || pin.length < 4}>{t("Open")}</button></form>
      : <p role="alert" className="cyc-warn">{t("Too many wrong PINs. Remove the PIN with your account password, or erase your cycle data.")}</p>}
    {problem && <p role="alert" className="form-error">{problem}</p>}
    <details className="cyc-forgot"><summary>{t("Forgot your PIN?")}</summary>
      {data.has_password ? <form onSubmit={e => { e.preventDefault(); void remove(); }}>
        <label className="onb-field">{t("Account password")}<input type="password" autoComplete="current-password" required value={password} onChange={e => setPassword(e.target.value)} /></label>
        <button type="submit" className="ds-btn" disabled={busy || !password}>{t("Remove the PIN and keep my data")}</button></form>
        : <p className="ds-sub">{t("Your account signs in without a password, so the PIN can only be reset by erasing your cycle data.")}</p>}
      <button type="button" className="ds-btn cyc-danger" disabled={busy} onClick={() => void erase()}><Trash2 size={16} aria-hidden="true" />{t("Erase my cycle data")}</button>
    </details>
  </section>;
}

// ── Setting up ──────────────────────────────────────────────────────────────────────────────────────────────────────

function Setup({ adult, onDone }: { adult: boolean; onDone: () => void }) {
  const today = new Date(); today.setMinutes(today.getMinutes() - today.getTimezoneOffset());
  const max = today.toISOString().slice(0, 10);
  const [mode, setMode] = useState<Mode>("cycle"), [last, setLast] = useState(""), [cycle, setCycle] = useState(28), [period, setPeriod] = useState(5);
  const [contraception, setContraception] = useState("none"), [goal, setGoal] = useState("track"), [due, setDue] = useState(""), [born, setBorn] = useState("");
  const [busy, setBusy] = useState(false), [problem, setProblem] = useState("");
  const save = async () => {
    setBusy(true); setProblem("");
    try {
      await cycleApi("settings", "POST", { mode, cycle_length: cycle, period_length: period, contraception, goal: adult ? goal : "track",
        ...(mode === "pregnancy" && due ? { due_date: due } : {}), ...(mode === "postpartum" && born ? { birth_date: born } : {}) });
      if (last && (mode === "cycle" || mode === "perimenopause"))
        for (let k = 0; k < period && addDays(last, k) <= max; k++) await cycleApi(`days/${addDays(last, k)}`, "POST", { flow: k === 1 ? "heavy" : k < 3 ? "medium" : "light" });
      onDone();
    } catch (e) { setProblem(error(e)); } finally { setBusy(false); }
  };
  const modes: Mode[] = adult ? ["cycle", "pregnancy", "postpartum", "perimenopause"] : ["cycle"];
  return <>
    <section className="ds-hero cyc-hero"><span className="ds-hero-orbit" aria-hidden="true" /><span className="eyebrow">{t("CYCLE · PRIVATE")}</span>
      <h1>{t("Know your cycle, and plan around it.")}</h1>
      <p>{t("Log periods, symptoms and mood. TrackCal learns your cycle, shows when your next period is likely, and suggests training and food for each phase. Your records are sealed: only you can read them.")}</p></section>
    <form className="ds-card cyc-setup" onSubmit={e => { e.preventDefault(); void save(); }}>
      <h2>{t("Set up in a minute")}</h2>
      {modes.length > 1 && <fieldset className="cyc-field"><legend>{t("What would you like to track?")}</legend>
        <div className="cyc-chips">{modes.map(m => <button key={m} type="button" className="ds-chip" aria-pressed={mode === m} onClick={() => setMode(m)}>{t(MODE_TEXT[m])}</button>)}</div></fieldset>}
      {(mode === "cycle" || mode === "perimenopause") && <>
        <label className="onb-field">{t("When did your last period start?")}<input type="date" max={max} value={last} onChange={e => setLast(e.target.value)} /><small>{t("Leave empty if you don't remember: log your next period when it comes.")}</small></label>
        <div className="cyc-two">
          <label className="onb-field">{t("Usual cycle length (days)")}<input type="number" min={15} max={90} required value={cycle} onChange={e => setCycle(Number(e.target.value))} /></label>
          <label className="onb-field">{t("Usual period length (days)")}<input type="number" min={1} max={14} required value={period} onChange={e => setPeriod(Number(e.target.value))} /></label></div>
        <label className="onb-field">{t("Contraception")}<select value={contraception} onChange={e => setContraception(e.target.value)}>{Object.entries(CONTRACEPTION_TEXT).map(([k, v]) => <option key={k} value={k}>{t(v)}</option>)}</select></label>
        {adult && <label className="onb-field">{t("Your goal")}<select value={goal} onChange={e => setGoal(e.target.value)}>{Object.entries(GOAL_TEXT).map(([k, v]) => <option key={k} value={k}>{t(v)}</option>)}</select></label>}
      </>}
      {mode === "pregnancy" && <label className="onb-field">{t("Due date")}<input type="date" value={due} onChange={e => setDue(e.target.value)} /><small>{t("Or leave empty and log the first day of your last period instead.")}</small></label>}
      {mode === "postpartum" && <label className="onb-field">{t("Your baby's birth date")}<input type="date" max={max} value={born} onChange={e => setBorn(e.target.value)} /></label>}
      {problem && <p role="alert" className="form-error">{problem}</p>}
      <button type="submit" className="ds-btn ds-btn-primary" disabled={busy}>{busy ? t("Saving…") : t("Start tracking")}</button>
      {adult && <p className="ds-sub"><Link href="/cycle/partner">{t("Got a code from your partner?")}</Link></p>}
    </form>
  </>;
}

// ── The top of the page ─────────────────────────────────────────────────────────────────────────────────────────────

function Ring({ o }: { o: Ready }) {
  const length = Math.max(o.forecast.length || o.settings.cycle_length, o.cycle_day ?? 0, 1), day = o.cycle_day ?? 0;
  const r = 52, c = 2 * Math.PI * r, arc = (from: number, to: number) => ({ strokeDasharray: `${Math.max(0, (to - from) / length) * c} ${c}`, strokeDashoffset: -(from / length) * c });
  const period = Math.round(o.averages.period ?? o.settings.period_length), ov = length - o.forecast.luteal;
  return <svg className="cyc-ring" viewBox="0 0 128 128" role="img" aria-label={day ? t("Day {day} of about {length}", { day, length: Math.round(length) }) : t("No period logged yet")}>
    <circle cx="64" cy="64" r={r} className="cyc-ring-track" />
    <circle cx="64" cy="64" r={r} className="cyc-ring-arc is-period" style={arc(0, period)} />
    {o.forecast.fertile && <circle cx="64" cy="64" r={r} className="cyc-ring-arc is-fertile" style={arc(ov - 6, ov + 1)} />}
    {day > 0 && <circle cx={64 + r * Math.cos(2 * Math.PI * (day - .5) / length - Math.PI / 2)} cy={64 + r * Math.sin(2 * Math.PI * (day - .5) / length - Math.PI / 2)} r="8" className="cyc-ring-dot" />}
    <text x="64" y="58" textAnchor="middle" className="cyc-ring-label">{day ? t("Day") : ""}</text>
    <text x="64" y="82" textAnchor="middle" className="cyc-ring-day">{day ? number(day) : "–"}</text>
  </svg>;
}

function Hero({ o, onLog }: { o: Ready; onLog: () => void }) {
  const mode = o.settings.mode, left = countdown(o), f = o.forecast;
  let title: string, line: string;
  if (mode === "pregnancy" && o.pregnancy) {
    title = t("Week {week}, day {day}", { week: o.pregnancy.week, day: o.pregnancy.day });
    line = t("Trimester {n} · due {date} · {days} days to go", { n: o.pregnancy.trimester, date: longDay(o.pregnancy.due_date), days: Math.max(0, o.pregnancy.days_left) });
  } else if (mode === "pregnancy") { title = t(MODE_TEXT.pregnancy); line = t("Add your due date in Settings to see your week."); }
  else if (mode === "postpartum") {
    title = o.postpartum ? t("{weeks} weeks after birth", { weeks: o.postpartum.weeks }) : t(MODE_TEXT.postpartum);
    line = o.postpartum ? t("Periods can take weeks or months to return, later while breastfeeding. Log any bleeding here.") : t("Add your baby's birth date in Settings.");
  } else {
    title = o.phase ? t(PHASE_TEXT[o.phase]) : t("Log your period to begin");
    line = left.kind === "late" ? t("Your period is {n} days later than expected.", { n: left.days })
      : left.kind === "due" ? t("Your period could start any day now.")
      : left.kind === "soon" ? t("Next period in about {n} days: {from} to {to}", { n: left.days, from: shortDay(addDays(f.next_start!, -f.spread)), to: shortDay(addDays(f.next_start!, f.spread)) })
      : t("Log the first day of your next period and predictions begin.");
  }
  const Icon = mode === "pregnancy" || mode === "postpartum" ? Baby : mode === "perimenopause" ? Flower2 : CalendarHeart;
  return <section className={`ds-hero cyc-hero is-${o.phase ?? mode}`}><span className="ds-hero-orbit" aria-hidden="true" />
    <div className="cyc-hero-grid">
      <div><span className="eyebrow"><Icon size={14} aria-hidden="true" /> {mode === "cycle" ? t("CYCLE · PRIVATE") : t("CYCLE · {mode}", { mode: t(MODE_TEXT[mode]).toUpperCase() })}</span>
        <h1>{title}</h1><p>{line}</p>
        {(mode === "cycle" || mode === "perimenopause") && f.regular !== null && <p className="cyc-hero-sub">{f.regular ? t("Regular cycles: predicted within ±{n} days.", { n: f.spread }) : t("Your cycles vary, so the range is wider: ±{n} days.", { n: f.spread })}</p>}
        {o.settings.mode === "cycle" && f.fertile && o.adult && <p className="cyc-hero-sub">{t("Fertile window {from} to {to} (estimate)", { from: shortDay(f.fertile[0]), to: shortDay(f.fertile[1]) })}</p>}
        <button type="button" className="ds-btn cyc-log-btn" onClick={onLog}><Droplet size={18} aria-hidden="true" />{t("Log today")}</button></div>
      {(mode === "cycle" || mode === "perimenopause") && <Ring o={o} />}
    </div></section>;
}

function Notices({ codes }: { codes: string[] }) {
  return <section className="cyc-notices" aria-label={t("Things to check")}>{codes.map(code =>
    <p key={code} role={URGENT_NOTICES.has(code) ? "alert" : undefined} className={`cyc-notice ${URGENT_NOTICES.has(code) ? "is-urgent" : ""}`}><AlertTriangle size={18} aria-hidden="true" />{t(NOTICE_TEXT[code] ?? code)}</p>)}</section>;
}

// ── Calendar ────────────────────────────────────────────────────────────────────────────────────────────────────────

function Calendar({ o, onPick }: { o: Ready; onPick: (day: string) => void }) {
  const [month, setMonth] = useState(o.today.slice(0, 7));
  const cells = useMemo(() => monthCells(month, o), [month, o]);
  const shift = (n: number) => { const d = parseDay(month + "-15"); d.setMonth(d.getMonth() + n); setMonth(`${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}`); };
  const weekdays = cells.slice(0, 7).map(c => date(parseDay(c.day), { weekday: "narrow" }));
  const describe = (c: typeof cells[number]) => [longDay(c.day), c.flow ? t(FLOW_TEXT[c.flow]) : "", c.predicted ? t("Period expected") : "", c.ovulation ? t("Likely ovulation") : c.fertile ? t("Fertile window") : "", c.logged && !c.flow ? t("Logged") : ""].filter(Boolean).join(", ");
  return <section className="ds-section" aria-labelledby="h-cal"><div className="ds-card cyc-cal">
    <div className="cyc-cal-head"><h2 id="h-cal">{date(parseDay(month + "-15"), { month: "long", year: "numeric" })}</h2>
      <div className="cyc-cal-nav"><button type="button" className="ds-btn ds-btn-quiet" aria-label={t("Earlier month")} onClick={() => shift(-1)}><ChevronLeft size={18} aria-hidden="true" /></button>
        <button type="button" className="ds-btn ds-btn-quiet" aria-label={t("Later month")} onClick={() => shift(1)}><ChevronRight size={18} aria-hidden="true" /></button></div></div>
    <div className="cyc-grid" role="grid" aria-labelledby="h-cal">
      {weekdays.map((w, i) => <span key={i} className="cyc-wd" aria-hidden="true">{w}</span>)}
      {cells.map(c => <button key={c.day} type="button" className={["cyc-day", c.inMonth ? "" : "is-out", c.flow ? `is-flow is-${c.flow}` : "", c.predicted ? "is-predicted" : "", c.fertile ? "is-fertile" : "", c.ovulation ? "is-ovulation" : "", c.today ? "is-today" : "", c.logged ? "is-logged" : ""].filter(Boolean).join(" ")}
        disabled={c.future} aria-label={describe(c)} aria-current={c.today ? "date" : undefined} onClick={() => onPick(c.day)}><span className="t-num">{number(parseDay(c.day).getDate())}</span></button>)}
    </div>
    <ul className="cyc-legend"><li><span className="cyc-key is-flow" />{t("Period")}</li><li><span className="cyc-key is-predicted" />{t("Period expected")}</li>
      {o.forecast.fertile && <><li><span className="cyc-key is-fertile" />{t("Fertile window")}</li><li><span className="cyc-key is-ovulation" />{t("Likely ovulation")}</li></>}
      <li><span className="cyc-key is-logged" />{t("Symptoms or mood logged")}</li></ul>
    <p className="ds-sub">{t("Tap a day to log it or change it.")}</p>
  </div></section>;
}

// ── Logging a day ───────────────────────────────────────────────────────────────────────────────────────────────────

function Chips({ label, options, picked, onToggle }: { label: string; options: Record<string, string>; picked: string[]; onToggle: (k: string) => void }) {
  return <fieldset className="cyc-field"><legend>{label}</legend><div className="cyc-chips">{Object.entries(options).map(([k, v]) =>
    <button key={k} type="button" className="ds-chip" aria-pressed={picked.includes(k)} onClick={() => onToggle(k)}>{t(v)}</button>)}</div></fieldset>;
}

function LogSheet({ o, day, onClose, onSaved }: { o: Ready; day: string; onClose: () => void; onSaved: () => void }) {
  const [entry, setEntry] = useState<Entry>({ ...EMPTY, ...o.days[day] }), [busy, setBusy] = useState(false), [problem, setProblem] = useState("");
  useEffect(() => { const esc = (e: KeyboardEvent) => { if (e.key === "Escape") onClose(); }; window.addEventListener("keydown", esc); return () => window.removeEventListener("keydown", esc); }, [onClose]);
  const toggle = (key: "symptoms" | "moods") => (k: string) => setEntry(e => ({ ...e, [key]: e[key].includes(k) ? e[key].filter(x => x !== k) : [...e[key], k] }));
  const save = async (value: Entry) => {
    setBusy(true); setProblem("");
    try { await cycleApi(`days/${day}`, "POST", value); onSaved(); } catch (e) { setProblem(error(e)); } finally { setBusy(false); }
  };
  const symptoms = Object.fromEntries(Object.entries(SYMPTOM_TEXT).filter(([k]) => o.settings.mode === "perimenopause" || !["hot_flush", "night_sweats"].includes(k)));
  return <div className="cyc-sheet-back" onClick={e => { if (e.target === e.currentTarget) onClose(); }}>
    <form className="cyc-sheet" role="dialog" aria-modal="true" aria-labelledby="h-sheet" onSubmit={e => { e.preventDefault(); void save(entry); }}>
      <header><h2 id="h-sheet">{day === o.today ? t("Today") : longDay(day)}</h2><button type="button" className="ds-btn ds-btn-quiet" aria-label={t("Close")} onClick={onClose}><X size={20} aria-hidden="true" /></button></header>
      <fieldset className="cyc-field"><legend>{t("Bleeding")}</legend><div className="cyc-chips cyc-flow">{(Object.keys(FLOW_TEXT) as Flow[]).map(f =>
        <button key={f} type="button" className={`ds-chip is-${f}`} aria-pressed={entry.flow === f} onClick={() => setEntry(e => ({ ...e, flow: f }))}>{f !== "none" && <Droplet size={14} aria-hidden="true" />}{t(FLOW_TEXT[f])}</button>)}</div></fieldset>
      <Chips label={t("Symptoms")} options={symptoms} picked={entry.symptoms} onToggle={toggle("symptoms")} />
      <Chips label={t("Mood")} options={MOOD_TEXT} picked={entry.moods} onToggle={toggle("moods")} />
      {o.adult && <div className="cyc-two">
        <label className="onb-field">{t("Ovulation (LH) test")}<select value={entry.lh ?? ""} onChange={e => setEntry(x => ({ ...x, lh: (e.target.value || null) as Entry["lh"] }))}><option value="">{t("Not taken")}</option><option value="positive">{t("Positive")}</option><option value="negative">{t("Negative")}</option></select></label>
        <label className="onb-field">{t("Pregnancy test")}<select value={entry.pregnancy_test ?? ""} onChange={e => setEntry(x => ({ ...x, pregnancy_test: (e.target.value || null) as Entry["pregnancy_test"] }))}><option value="">{t("Not taken")}</option><option value="positive">{t("Positive")}</option><option value="negative">{t("Negative")}</option></select></label></div>}
      <label className="onb-field">{t("Waking temperature (°C)")}<input type="number" inputMode="decimal" step="0.01" min={35} max={38.5} value={entry.temperature ?? ""} onChange={e => setEntry(x => ({ ...x, temperature: e.target.value === "" ? null : Number(e.target.value) }))} /></label>
      <label className="onb-field">{t("Note")}<textarea maxLength={500} rows={2} value={entry.note ?? ""} onChange={e => setEntry(x => ({ ...x, note: e.target.value || null }))} /></label>
      {problem && <p role="alert" className="form-error">{problem}</p>}
      <div className="cyc-sheet-actions">
        {o.days[day] && <button type="button" className="ds-btn ds-btn-quiet" disabled={busy} onClick={() => void save(EMPTY)}><Trash2 size={16} aria-hidden="true" />{t("Clear this day")}</button>}
        <button type="submit" className="ds-btn ds-btn-primary" disabled={busy}>{busy ? t("Saving…") : t("Save")}</button></div>
    </form></div>;
}

// ── Ideas for each phase and mode ───────────────────────────────────────────────────────────────────────────────────

function Tips({ o }: { o: Ready }) {
  const phase = o.phase ?? "follicular", tip = PHASE_TIPS[phase];
  return <section className="ds-section" aria-labelledby="h-tips"><h2 id="h-tips">{t("Ideas for this phase: {phase}", { phase: t(PHASE_TEXT[phase]) })}</h2>
    <div className="ds-grid">
      <div className="ds-card cyc-tip is-train"><h3><Dumbbell size={18} aria-hidden="true" />{t("Training")}</h3><p>{t(tip.train)}</p><Link href="/workouts" className="cyc-link">{t("Choose a workout")}</Link></div>
      <div className="ds-card cyc-tip is-eat"><h3><Salad size={18} aria-hidden="true" />{t("Food")}</h3><p>{t(tip.eat)}</p><Link href="/food" className="cyc-link">{t("Log a meal")}</Link></div>
    </div>
    <p className="ds-sub">{t("Research on training and eating by cycle phase is mixed, and everyone is different. Treat these as ideas and go by how you feel.")}</p></section>;
}

function ModeTips({ mode }: { mode: Exclude<Mode, "cycle"> }) {
  return <section className="ds-section" aria-labelledby="h-tips"><h2 id="h-tips">{mode === "pregnancy" ? t("Moving and eating in pregnancy") : t("Moving and eating after birth")}</h2>
    <ul className="cyc-mode-tips">{MODE_TIPS[mode].map(text => <li key={text} className="ds-card"><Sparkles size={18} aria-hidden="true" />{t(text)}</li>)}</ul></section>;
}

function Insights({ o }: { o: Ready }) {
  const cycles = o.history.filter(h => h.length !== null).slice(-8), longest = Math.max(35, ...cycles.map(h => h.length ?? 0));
  const p = o.perimenopause;
  return <section className="ds-section" aria-labelledby="h-ins"><h2 id="h-ins">{t("Your patterns")}</h2>
    <div className="cyc-tiles">
      <div className="ds-card cyc-tile is-cycle"><span className="cyc-tile-value t-num">{o.averages.cycle !== null ? number(o.averages.cycle) : "–"}</span><span>{t("Average cycle (days)")}</span></div>
      <div className="ds-card cyc-tile is-period"><span className="cyc-tile-value t-num">{o.averages.period !== null ? number(o.averages.period) : "–"}</span><span>{t("Average period (days)")}</span></div>
      <div className="ds-card cyc-tile is-var"><span className="cyc-tile-value t-num">{o.forecast.variation !== null ? `±${number(o.forecast.variation)}` : "–"}</span><span>{t("Variation (days)")}</span></div>
      {p && <div className="ds-card cyc-tile is-flush"><span className="cyc-tile-value t-num">{number(p.hot_flushes_30d)}</span><span>{t("Hot flushes, last 30 days")}</span></div>}
    </div>
    {cycles.length > 0 && <div className="ds-card cyc-history"><h3>{t("Recent cycles")}</h3>
      <ol>{cycles.map(h => <li key={h.start}><span className="cyc-history-day">{shortDay(h.start)}</span>
        <span className="cyc-history-bar" style={{ "--w": `${(h.length! / longest) * 100}%`, "--p": `${(h.period / h.length!) * 100}%` } as CSSProperties} aria-hidden="true" />
        <span className="t-num">{t("{n} days", { n: h.length! })}</span></li>)}</ol></div>}
    {cycles.length < 3 && <p className="ds-sub">{t("Predictions get better with each period you log. After three cycles TrackCal uses your own pattern instead of the usual length.")}</p>}
    {o.top_symptoms.length > 0 && <p className="ds-sub">{t("Your most logged symptoms: {list}", { list: o.top_symptoms.map(s => t(SYMPTOM_TEXT[s] ?? s)).join(", ") })}</p>}
    {o.forecast.luteal_learned && <p className="ds-sub">{t("From your ovulation tests, your periods come about {n} days after ovulation: the fertile window uses this.", { n: o.forecast.luteal })}</p>}
  </section>;
}

// ── Settings, privacy and sharing ───────────────────────────────────────────────────────────────────────────────────

function SettingsPanel({ o, onSaved, onError }: { o: Ready; onSaved: (text: string) => void; onError: (text: string) => void }) {
  const [s, setS] = useState<Settings>(o.settings), [busy, setBusy] = useState(false);
  const save = async () => {
    setBusy(true);
    try { await cycleApi("settings", "POST", { mode: s.mode, cycle_length: s.cycle_length, period_length: s.period_length, contraception: s.contraception, goal: s.goal,
      due_date: s.due_date || null, birth_date: s.birth_date || null, breastfeeding: s.breastfeeding }); onSaved(t("Settings saved.")); }
    catch (e) { onError(error(e)); } finally { setBusy(false); }
  };
  const modes: Mode[] = o.adult ? ["cycle", "pregnancy", "postpartum", "perimenopause"] : ["cycle"];
  return <section className="ds-section" aria-labelledby="h-set"><details className="ds-card cyc-panel"><summary><h2 id="h-set">{t("Settings")}</h2></summary>
    <form onSubmit={e => { e.preventDefault(); void save(); }}>
      {modes.length > 1 && <fieldset className="cyc-field"><legend>{t("Mode")}</legend><div className="cyc-chips">{modes.map(m => <button key={m} type="button" className="ds-chip" aria-pressed={s.mode === m} onClick={() => setS({ ...s, mode: m })}>{t(MODE_TEXT[m])}</button>)}</div></fieldset>}
      <div className="cyc-two">
        <label className="onb-field">{t("Usual cycle length (days)")}<input type="number" min={15} max={90} value={s.cycle_length} onChange={e => setS({ ...s, cycle_length: Number(e.target.value) })} /></label>
        <label className="onb-field">{t("Usual period length (days)")}<input type="number" min={1} max={14} value={s.period_length} onChange={e => setS({ ...s, period_length: Number(e.target.value) })} /></label></div>
      <label className="onb-field">{t("Contraception")}<select value={s.contraception} onChange={e => setS({ ...s, contraception: e.target.value })}>{Object.entries(CONTRACEPTION_TEXT).map(([k, v]) => <option key={k} value={k}>{t(v)}</option>)}</select>
        {s.contraception === "hormonal" && <small>{t("With hormonal contraception, bleeds are withdrawal bleeds, so no fertile window is shown.")}</small>}</label>
      {o.adult && <label className="onb-field">{t("Your goal")}<select value={s.goal} onChange={e => setS({ ...s, goal: e.target.value as Settings["goal"] })}>{Object.entries(GOAL_TEXT).map(([k, v]) => <option key={k} value={k}>{t(v)}</option>)}</select></label>}
      {s.mode === "pregnancy" && <label className="onb-field">{t("Due date")}<input type="date" value={s.due_date ?? ""} onChange={e => setS({ ...s, due_date: e.target.value || null })} /></label>}
      {s.mode === "postpartum" && <><label className="onb-field">{t("Your baby's birth date")}<input type="date" max={o.today} value={s.birth_date ?? ""} onChange={e => setS({ ...s, birth_date: e.target.value || null })} /></label>
        <label className="cyc-check"><input type="checkbox" checked={s.breastfeeding} onChange={e => setS({ ...s, breastfeeding: e.target.checked })} />{t("Breastfeeding")}</label></>}
      <button type="submit" className="ds-btn ds-btn-primary" disabled={busy}>{t("Save settings")}</button>
    </form></details></section>;
}

function Privacy({ o, onSaved, onError }: { o: Ready; onSaved: (text: string) => void; onError: (text: string) => void }) {
  const [pin, setPin] = useState(""), [password, setPassword] = useState(""), [busy, setBusy] = useState(false);
  const [hidden, setHidden] = useState(o.hidden);   // ticks at once; the saved value replaces it when the page reloads
  useEffect(() => { setHidden(o.hidden); }, [o.hidden]);
  const run = async (task: () => Promise<string>) => { setBusy(true); try { onSaved(await task()); setPin(""); setPassword(""); } catch (e) { onError(error(e)); } finally { setBusy(false); } };
  const setNewPin = () => run(async () => { const r = await cycleApi<{ token: string }>("pin", "POST", { pin, password }); keepToken(r.token); return t("PIN saved. Cycle tracking now asks for it."); });
  const removePin = () => run(async () => { await cycleApi("pin/remove", "POST", { password }); keepToken(null); return t("PIN removed."); });
  const hide = (on: boolean) => { setHidden(on); return run(async () => {
    try { await cycleApi("hidden", "POST", { hidden: on }); } catch (e) { setHidden(!on); throw e; }
    return on ? t("Hidden from Today, search and the Me page. Open it at /cycle.") : t("Shown again."); }); };
  const erase = () => { if (window.confirm(t("Erase every cycle record, your PIN and your shares? This can't be undone."))) void run(async () => { await cycleApi("erase", "POST", { confirm: "DELETE" }); keepToken(null); return t("Your cycle data is erased."); }); };
  return <section className="ds-section" aria-labelledby="h-priv"><details className="ds-card cyc-panel"><summary><h2 id="h-priv">{t("Privacy")}</h2></summary>
    <p className="ds-sub"><ShieldCheck size={16} aria-hidden="true" /> {t("Everything you log here is encrypted with a key for your account before it is stored. It is never used for ads, never shared without your say, and is in your data export.")}</p>
    <form className="cyc-pin" onSubmit={e => { e.preventDefault(); void setNewPin(); }}>
      <h3><LockKeyhole size={18} aria-hidden="true" />{o.pin_set ? t("Change your PIN") : t("Lock with a PIN")}</h3>
      <p className="ds-sub">{t("For a shared phone: cycle tracking asks for a 4 to 8 digit PIN, then stays open in that tab for 15 minutes.")}</p>
      <div className="cyc-two"><label className="onb-field">{t("New PIN")}<input type="password" inputMode="numeric" autoComplete="new-password" pattern="\d{4,8}" minLength={4} maxLength={8} value={pin} onChange={e => setPin(e.target.value.replace(/\D/g, ""))} /></label>
        {o.has_password && <label className="onb-field">{t("Account password")}<input type="password" autoComplete="current-password" value={password} onChange={e => setPassword(e.target.value)} /></label>}</div>
      <div className="cyc-row"><button type="submit" className="ds-btn ds-btn-primary" disabled={busy || pin.length < 4 || (o.has_password && !password)}>{t("Save PIN")}</button>
        {o.pin_set && o.has_password && <button type="button" className="ds-btn" disabled={busy || !password} onClick={() => void removePin()}>{t("Remove PIN")}</button>}</div>
    </form>
    <label className="cyc-check"><input type="checkbox" checked={hidden} disabled={busy} onChange={e => void hide(e.target.checked)} /><EyeOff size={16} aria-hidden="true" />{t("Hide cycle tracking from Today, search and the Me page")}</label>
    <button type="button" className="ds-btn cyc-danger" disabled={busy} onClick={erase}><Trash2 size={16} aria-hidden="true" />{t("Erase my cycle data")}</button>
  </details></section>;
}

function Sharing({ onError }: { onError: (text: string) => void }) {
  const [shares, setShares] = useState<{ given: Share[]; received: Share[] } | null>(null), [shows, setShows] = useState<string[]>(["period"]);
  const [code, setCode] = useState(""), [entered, setEntered] = useState(""), [busy, setBusy] = useState(false);
  const load = useCallback(() => cycleApi<{ given: Share[]; received: Share[] }>("shares").then(setShares).catch(e => onError(error(e))), [onError]);
  useEffect(() => { void load(); }, [load]);
  const run = async (task: () => Promise<void>) => { setBusy(true); try { await task(); await load(); } catch (e) { onError(error(e)); } finally { setBusy(false); } };
  return <section className="ds-section" aria-labelledby="h-share"><details className="ds-card cyc-panel"><summary><h2 id="h-share">{t("Share with a partner")}</h2></summary>
    <p className="ds-sub"><HeartHandshake size={16} aria-hidden="true" /> {t("Your partner sees only what you tick here, never your symptoms, notes or tests. Stop sharing at any time.")}</p>
    <fieldset className="cyc-field"><legend>{t("What they see")}</legend><div className="cyc-chips">{Object.entries(SHOW_TEXT).map(([k, v]) =>
      <button key={k} type="button" className="ds-chip" aria-pressed={shows.includes(k)} onClick={() => setShows(s => s.includes(k) ? s.filter(x => x !== k) : [...s, k])}>{t(v)}</button>)}</div></fieldset>
    <button type="button" className="ds-btn ds-btn-primary" disabled={busy || !shows.length} onClick={() => void run(async () => { setCode((await cycleApi<{ code: string }>("shares", "POST", { shows })).code); })}>{t("Make a code for my partner")}</button>
    {code && <p className="cyc-code" role="status">{t("Give your partner this code. They enter it in TrackCal → Cycle within 7 days:")} <strong className="t-num">{code}</strong></p>}
    {shares && shares.given.length > 0 && <ul className="cyc-shares">{shares.given.map(s => <li key={s.id}><span>{s.accepted ? t("{name} sees: {list}", { name: s.name ?? "", list: s.shows.map(k => t(SHOW_TEXT[k])).join(", ") }) : t("Code waiting to be used")}</span>
      <button type="button" className="ds-btn ds-btn-quiet" disabled={busy} onClick={() => void run(async () => { await cycleApi(`shares/${s.id}`, "DELETE"); })}>{t("Stop")}</button></li>)}</ul>}
    <form className="cyc-accept" onSubmit={e => { e.preventDefault(); void run(async () => { await cycleApi("shares/accept", "POST", { code: entered }); setEntered(""); }); }}>
      <label className="onb-field">{t("Got a code from your partner?")}<input value={entered} onChange={e => setEntered(e.target.value.toUpperCase())} placeholder="CY-XXXX-XXXX" maxLength={20} /></label>
      <button type="submit" className="ds-btn" disabled={busy || entered.length < 6}>{t("Add")}</button></form>
    {shares && shares.received.length > 0 && <p><Link className="ds-btn" href="/cycle/partner">{t("See what your partner shares ({n})", { n: shares.received.length })}</Link></p>}
  </details></section>;
}

