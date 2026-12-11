// Glucose and meals (Phase 19): readings from Health Connect, a LibreView or Dexcom export, or typed in, next to the meals in the
// diary: how much each meal raised glucose, the foods that go with bigger rises for this person, time in range, and lows.
// It describes what happened after meals; it never diagnoses or advises on medicine.
import { date, t, msg } from "@/lib/i18n";
import { useCallback, useEffect, useMemo, useState } from "react";
import Link from "@/lib/navigation";
import { useAccount } from "@/components/account-session";
import { Activity, AlertTriangle, ChevronLeft, ChevronRight, Clock, Footprints, Keyboard, Leaf, Salad, Smartphone, Trash2, TrendingUp, Upload, Utensils, Wheat } from "lucide-react";
import { DayChart, LEVEL_TEXT, MealCurve } from "@/components/glucose-chart";
import { SOURCE_KEYS, SOURCE_NAMES, dayView, daysWithReadings, duration, glucose, inUnit, riseIn, type FoodRow, type ImportResult, type MealResponse, type RangeKind, type Summary, type Unit } from "@/lib/glucose";

export const metadata = { title: msg("TrackCal — Glucose and meals") };

export default function Page() {
  const { ready, user } = useAccount();
  if (!ready) return <main className="account-loading">{t("Loading…")}</main>;
  if (!user) return <main className="account-page"><section className="account-card"><h1>{t("Glucose and meals")}</h1><p>{t("Sign in to see how your meals move your glucose.")}</p><Link className="account-primary" href="/login?next=/glucose">{t("Sign in")}</Link></section></main>;
  return <Glucose />;
}

function useStored<T extends string>(key: string, allowed: readonly T[], fallback: T): [T, (v: T) => void] {
  const [value, set] = useState<T>(() => { try { const v = localStorage.getItem(key) as T | null; return v && allowed.includes(v) ? v : fallback; } catch { return fallback; } });
  return [value, (v: T) => { set(v); try { localStorage.setItem(key, v); } catch { /* storage off */ } }];
}

const longDay = (day: string) => date(day + "T12:00:00", { weekday: "long", day: "numeric", month: "long" });
const time = (at: string) => at.slice(11, 16);

function Glucose() {
  const [unit, setUnit] = useStored<Unit>("trackcal:glucose:unit", ["mg/dL", "mmol/L"], "mg/dL");
  const [kind, setKind] = useStored<RangeKind>("trackcal:glucose:range", ["standard", "diabetes"], "standard");
  const [span, setSpan] = useStored<"7" | "14" | "30">("trackcal:glucose:days", ["7", "14", "30"], "14");
  const [data, setData] = useState<Summary | null>(null), [error, setError] = useState(""), [note, setNote] = useState(""), [busy, setBusy] = useState("");
  const [day, setDay] = useState(""), [filter, setFilter] = useState<"all" | "spike" | "steady">("all");
  const load = useCallback(() => glucose<Summary>(`summary?days=${span}&range=${kind}`).then(s => { setData(s); setError(""); }).catch(e => setError(e instanceof Error ? e.message : t("Could not load your glucose."))), [span, kind]);
  useEffect(() => { void load(); }, [load]);
  const days = useMemo(() => data ? daysWithReadings(data) : [], [data]);
  // Open on the newest day with a real trace (a sensor day, or a few meter readings), not a day with one typed reading.
  const fullest = useMemo(() => days.find(d => (data?.readings.filter(r => r[0].startsWith(d)).length ?? 0) >= 6) ?? days[0] ?? "", [days, data]);
  const shown = day && days.includes(day) ? day : fullest;

  async function run(label: string, task: () => Promise<void>) {
    setBusy(label); setError(""); setNote("");
    try { await task(); await load(); } catch (e) { setError(e instanceof Error ? e.message : t("Something went wrong.")); } finally { setBusy(""); }
  }
  const importFile = (file: File) => run(t("Reading your file…"), async () => {
    if (file.size > 5_000_000) throw new Error(t("Upload a file under 5 MB."));
    const r = await glucose<ImportResult>("import", "POST", { name: file.name.slice(0, 200), text: await file.text() });
    setNote(t("From {source}, {from} to {to}: {added} new readings, {already} already here.", { added: r.added, already: r.already, source: SOURCE_NAMES[r.source === "libreview" ? "LibreView" : r.source === "dexcom" ? "Dexcom Clarity" : "CSV file"] ?? r.source, from: r.from.replace("T", " "), to: r.to.replace("T", " ") }));
  });
  const setTime = (meal: MealResponse, value: string) => run(t("Saving…"), async () => { await glucose(`meals/${meal.meal_id}/time`, "POST", { time: value }); setNote(t("{name} now starts at {time}.", { name: meal.name, time: value })); });

  const hasReadings = !!data && data.total > 0;
  const meals = (data?.meals ?? []).filter(m => m.level !== "unknown" || m.peak !== null).slice().reverse();
  const listed = meals.filter(m => filter === "all" || (filter === "spike" ? m.level === "spike" : m.level === "steady"));

  return <main className="ds-page glu-page">
    <section className="ds-hero glu-hero"><span className="ds-hero-orbit" aria-hidden="true" /><span className="eyebrow">{t("GLUCOSE AND MEALS · OPTIONAL")}</span>
      <h1>{t("See which foods spike you.")}</h1>
      <p>{t("Bring in readings from your sensor or meter. Each meal in your diary then shows how much your glucose rose, how high it went and how soon it settled, and the foods that go with your biggest rises.")}</p></section>
    {error && <p role="alert" className="camera-alert">{error}</p>}
    {busy && <p role="status" className="health-busy">{busy}</p>}
    {note && <p role="status" className="glu-note">{note}</p>}
    {data && data.safety !== "ok" && <Safety level={data.safety} />}

    {!data && !error && <div className="ds-skeleton glu-skeleton" aria-hidden="true" />}
    {data && !hasReadings && <AddData onFile={importFile} onAdded={() => void load()} busy={!!busy} first />}

    {data && hasReadings && <>
      <section className="ds-section glu-controls" aria-label={t("Settings")}>
        <Choice label={t("My target range")} value={kind} onChange={setKind} options={[["standard", t("Without diabetes · {low}–{high}", { low: inUnit(70, unit), high: inUnit(140, unit) })], ["diabetes", t("With diabetes · {low}–{high}", { low: inUnit(70, unit), high: inUnit(180, unit) })]]} />
        <Choice label={t("Unit")} value={unit} onChange={setUnit} options={[["mg/dL", "mg/dL"], ["mmol/L", "mmol/L"]]} />
        <Choice label={t("Period")} value={span} onChange={setSpan} options={[["7", t("7 days")], ["14", t("14 days")], ["30", t("30 days")]]} />
      </section>
      <Tiles data={data} unit={unit} />
      {shown && <DaySection data={data} day={shown} days={days} unit={unit} onDay={setDay} />}
      {data.unlogged.length > 0 && <section className="ds-section" aria-labelledby="h-unlogged"><h2 id="h-unlogged">{t("Rises with no meal logged")}</h2>
        <p className="ds-sub">{t("Something eaten or drunk may be missing from your diary. Add it on the Food page to see what it does.")}</p>
        <ul className="glu-unlogged">{data.unlogged.slice(-6).reverse().map(u => <li key={u.at} className="ds-card"><Clock size={18} aria-hidden="true" />
          <span>{t("{day}, around {time}: up {rise} {unit}", { day: longDay(u.at.slice(0, 10)), time: time(u.at), rise: riseIn(u.rise, unit), unit })}</span>
          <Link className="ds-btn ds-btn-quiet" href="/food">{t("Log a meal")}</Link></li>)}</ul></section>}

      <section className="ds-section" aria-labelledby="h-meals">
        <div className="glu-head"><h2 id="h-meals">{t("Your meals")}</h2>
          <div className="glu-filter" role="group" aria-label={t("Show")}>{([["all", t("All")], ["spike", t("Spikes")], ["steady", t("Steady")]] as const).map(([k, label]) =>
            <button key={k} type="button" className="ds-chip" aria-pressed={filter === k} onClick={() => setFilter(k)}>{label}</button>)}</div></div>
        {!meals.length && <p className="ds-card glu-empty">{t("No meals logged in this period yet. Log your meals on the Food page, at the time you eat them, and they appear here with what they did to your glucose.")}</p>}
        <div className="glu-meals">{listed.slice(0, 40).map((m, i) => <MealCard key={m.meal_id} meal={m} unit={unit} index={i} busy={!!busy} onTime={v => setTime(m, v)} />)}</div>
      </section>
      <Foods data={data} unit={unit} />
      <Tips />
      <AddData onFile={importFile} onAdded={() => void load()} busy={!!busy} />
      <Sources data={data} onRemove={source => run(t("Removing…"), async () => { await glucose(`sources/${source}`, "DELETE"); })}
        onDelete={id => run(t("Removing…"), async () => { await glucose(`readings/${id}`, "DELETE"); })} unit={unit} />
    </>}
    <p className="health-disclaimer">{t("TrackCal shows what your glucose did after meals. It does not diagnose diabetes or any other condition, and it never tells you how much insulin or medicine to take: ask your doctor.")}</p>
  </main>;
}

function Choice<T extends string>({ label, value, onChange, options }: { label: string; value: T; onChange: (v: T) => void; options: [T, string][] }) {
  return <div className="glu-choice" role="group" aria-label={label}><span>{label}</span>
    <div>{options.map(([k, text]) => <button key={k} type="button" className="ds-chip" aria-pressed={value === k} onClick={() => onChange(k)}>{text}</button>)}</div></div>;
}

function Safety({ level }: { level: "low" | "urgent" | "high" }) {
  const text = level === "urgent" ? t("A reading under 54 mg/dL (3.0 mmol/L) in the last day is a serious low. If you feel shaky, sweaty or confused, take 15 g of fast sugar now (juice, glucose tablets) and check again in 15 minutes. If you use insulin or diabetes tablets, tell your doctor about this low.")
    : level === "high" ? t("Two or more readings of 250 mg/dL (13.9 mmol/L) or higher in the last day. If this is new for you, or you feel unwell, contact your doctor today.")
    : t("Some readings were under 70 mg/dL (3.9 mmol/L). If lows keep happening, talk to your doctor, especially if you take medicine for diabetes.");
  return <section className={`glu-safety is-${level}`} role="alert"><AlertTriangle size={22} aria-hidden="true" /><p>{text}</p></section>;
}

function Tiles({ data, unit }: { data: Summary; unit: Unit }) {
  const s = data.stats, measured = data.meals.filter(m => m.rise !== null), spikes = measured.filter(m => m.level === "spike").length;
  const tiles: [string, string, string, string][] = [
    s.sensor && s.in_range !== undefined ? ["is-range", `${s.in_range}%`, t("Time in range"), t("{low}–{high} {unit} · {below}% below, {above}% above", { low: inUnit(data.range.low, unit), high: inUnit(data.range.high, unit), unit, below: s.below ?? 0, above: s.above ?? 0 })]
      : ["is-range", String(s.readings), t("Readings"), t("From a meter: time in range needs a sensor")],
    ["is-avg", s.average !== undefined ? inUnit(s.average, unit) : "–", t("Average ({unit})", { unit }), s.lowest !== undefined ? t("Lowest {low}, highest {high}", { low: inUnit(s.lowest, unit), high: inUnit(s.highest!, unit) }) : ""],
    ["is-meals", `${spikes}/${measured.length}`, t("Meals that spiked"), measured.length ? t("Out of the meals with readings around them") : t("Log meals to see this")],
    ["is-low", String(s.lows ?? 0), t("Readings under {low} {unit}", { low: inUnit(70, unit), unit }), s.sensor && s.variability ? t("Variability {cv}% (36% or less is stable)", { cv: s.variability }) : t("Below the target range is low")],
  ];
  return <section className="ds-section glu-tiles" aria-label={t("Summary")}>{tiles.map(([cls, value, label, sub]) =>
    <div key={label} className={`ds-card glu-tile ${cls}`}><span className="glu-tile-value t-num">{value}</span><span className="glu-tile-label">{label}</span>{sub && <span className="glu-tile-sub">{sub}</span>}</div>)}</section>;
}

function DaySection({ data, day, days, unit, onDay }: { data: Summary; day: string; days: string[]; unit: Unit; onDay: (d: string) => void }) {
  const view = dayView(data, day), i = days.indexOf(day);
  return <section className="ds-section" aria-labelledby="h-day"><div className="ds-card glu-day">
    <div className="glu-day-head"><h2 id="h-day">{longDay(day)}</h2>
      <div className="glu-day-nav"><button type="button" className="ds-btn ds-btn-quiet" disabled={i >= days.length - 1} onClick={() => onDay(days[i + 1])} aria-label={t("Earlier day")}><ChevronLeft size={18} aria-hidden="true" /></button>
        <button type="button" className="ds-btn ds-btn-quiet" disabled={i <= 0} onClick={() => onDay(days[i - 1])} aria-label={t("Later day")}><ChevronRight size={18} aria-hidden="true" /></button></div></div>
    <DayChart points={view.points} meals={view.meals} low={data.range.low} high={data.range.high} unit={unit} label={t("Glucose on {day}, with your target range and meals", { day: longDay(day) })} />
    <ul className="glu-legend"><li><span className="glu-key is-line" />{t("Glucose")}</li><li><span className="glu-key is-band" />{t("Target range")}</li>
      {(["steady", "moderate", "spike"] as const).map(l => <li key={l}><span className={`glu-key is-dot is-${l}`} />{t("Meal: {result}", { result: t(LEVEL_TEXT[l]) })}</li>)}</ul>
    <details className="glu-table"><summary>{t("Show as a table")}</summary>
      <table><thead><tr><th>{t("Time")}</th><th>{t("Glucose ({unit})", { unit })}</th><th>{t("Meal")}</th></tr></thead>
        <tbody>{view.points.map(p => { const meal = view.meals.find(m => Math.abs(m.minute - p.minute) < 8); return <tr key={p.at}><td>{time(p.at)}</td><td>{inUnit(p.value, unit)}</td><td>{meal ? `${meal.name} · ${t(LEVEL_TEXT[meal.level])}` : ""}</td></tr>; })}</tbody></table></details>
  </div></section>;
}

function MealCard({ meal, unit, index, busy, onTime }: { meal: MealResponse; unit: Unit; index: number; busy: boolean; onTime: (v: string) => void }) {
  const [editing, setEditing] = useState(false), [value, setValue] = useState(time(meal.at));
  const back = meal.back_minutes !== null ? duration(meal.back_minutes) : null;
  return <article className={`ds-card glu-meal-card is-${meal.level}`} style={{ animationDelay: `${Math.min(index, 8) * 45}ms` }}>
    <header><div><h3>{meal.name}</h3><p className="ds-sub glu-when"><span>{longDay(meal.at.slice(0, 10))}</span> · <span className="t-num">{time(meal.at)}</span>{meal.carbs !== null && <> · <span>{t("{carbs} g carbs", { carbs: Math.round(meal.carbs) })}</span></>}</p></div>
      <span className={`glu-badge is-${meal.level}`}>{meal.level === "spike" ? <TrendingUp size={14} aria-hidden="true" /> : meal.level === "steady" ? <Leaf size={14} aria-hidden="true" /> : <Activity size={14} aria-hidden="true" />}{t(LEVEL_TEXT[meal.level])}</span></header>
    <MealCurve meal={meal} unit={unit} />
    <dl className="glu-facts">
      {meal.rise !== null && <div><dt>{t("Rise")}</dt><dd className="t-num">+{riseIn(meal.rise, unit)} <small>{unit}</small></dd></div>}
      {meal.peak !== null && <div><dt>{t("Highest")}</dt><dd className="t-num">{inUnit(meal.peak, unit)} <small>{t("after {n} min", { n: meal.peak_minutes ?? 0 })}</small></dd></div>}
      <div><dt>{t("Back to start")}</dt><dd className="t-num">{back ? (back.h ? t("{h} h {m} min", back) : t("{m} min", back)) : "–"}</dd></div>
    </dl>
    {meal.rise === null && <p className="glu-why">{t("No reading just before this meal, so the rise can't be measured. A reading up to an hour before eating is enough.")}</p>}
    {meal.overlap && <p className="glu-why">{t("Another meal came soon after, so this one is measured only up to then.")}</p>}
    {meal.rise !== null && !meal.sure && <p className="glu-why">{t("Few readings after this meal: the highest point may have been missed.")}</p>}
    {meal.suggest && <div className="glu-suggest"><Clock size={16} aria-hidden="true" /><span>{t("Your glucose began rising as if you ate at {time}. Logged later?", { time: meal.suggest })}</span>
      <button type="button" className="ds-btn ds-btn-primary" disabled={busy} onClick={() => onTime(meal.suggest!)}>{t("Set to {time}", { time: meal.suggest })}</button></div>}
    {!editing ? <button type="button" className="glu-link" onClick={() => setEditing(true)}>{t("Change the time I ate")}</button>
      : <form className="glu-time" onSubmit={e => { e.preventDefault(); onTime(value); setEditing(false); }}>
        <label>{t("I ate at")} <input type="time" required value={value} onChange={e => setValue(e.target.value)} /></label>
        <button type="submit" className="ds-btn ds-btn-primary" disabled={busy}>{t("Save")}</button><button type="button" className="ds-btn ds-btn-quiet" onClick={() => setEditing(false)}>{t("Cancel")}</button></form>}
  </article>;
}

function FoodList({ rows, unit, kind }: { rows: FoodRow[]; unit: Unit; kind: "spike" | "steady" }) {
  if (!rows.length) return <p className="ds-sub">{kind === "spike" ? t("None yet. A food shows here once meals with it rose clearly more than meals without it, at least twice.") : t("None yet. Foods show here once meals with them stayed under a 30 mg/dL rise, at least twice.")}</p>;
  return <ol className="glu-foods">{rows.map(r => <li key={r.food}><Link className="glu-food-name" href={`/food-library?q=${encodeURIComponent(r.food)}`}>{r.food}</Link>
    <span className="t-num glu-food-rise">+{riseIn(r.rise, unit)}</span>
    <span className="glu-food-sub">{r.without !== null ? t("{meals} meals; others +{without}", { meals: r.meals, without: riseIn(r.without, unit) }) : t("{meals} meals", { meals: r.meals })}{r.sure ? "" : ` · ${t("early pattern")}`}</span></li>)}</ol>;
}

function Foods({ data, unit }: { data: Summary; unit: Unit }) {
  return <section className="ds-section" aria-labelledby="h-foods"><h2 id="h-foods">{t("Your foods")}</h2>
    <p className="ds-sub">{t("A meal's rise counts for every food in it, so a food is named only when meals with it rose clearly more than meals without it. Your body, not a table: the same food can do something different for someone else.")}</p>
    <div className="ds-grid">
      <div className="ds-card glu-food-card is-spike"><h3><TrendingUp size={18} aria-hidden="true" />{t("Foods that spike you")}</h3><FoodList rows={data.foods.spike} unit={unit} kind="spike" /></div>
      <div className="ds-card glu-food-card is-steady"><h3><Leaf size={18} aria-hidden="true" />{t("Foods that keep you steady")}</h3><FoodList rows={data.foods.steady} unit={unit} kind="steady" /></div>
    </div></section>;
}

function Tips() {
  const tips: [typeof Footprints, string][] = [[Footprints, t("Walk for 10 to 15 minutes after eating: working muscles take up sugar.")], [Salad, t("Eat the vegetables, dal or protein first and the rice or roti last.")],
    [Wheat, t("Swap part of the white rice or bread for millets, whole grains or more dal.")], [Utensils, t("Pair fruit and sweets with nuts, curd or a meal rather than eating them alone.")]];
  return <section className="ds-section" aria-labelledby="h-tips"><h2 id="h-tips">{t("Ways to soften a spike")}</h2>
    <ul className="glu-tips">{tips.map(([Icon, text]) => <li key={text} className="ds-card"><span className="glu-tip-icon" aria-hidden="true"><Icon size={20} /></span>{text}</li>)}</ul>
    <p className="ds-sub">{t("Try one at a time on a meal that spikes you, then compare the rise.")}</p></section>;
}

function AddData({ onFile, onAdded, busy, first = false }: { onFile: (f: File) => void; onAdded: () => void; busy: boolean; first?: boolean }) {
  return <section className="ds-section" aria-labelledby="h-add"><h2 id="h-add">{first ? t("Add your glucose") : t("Add more readings")}</h2>
    <div className="ds-grid">
      <Link href="/health-connect" className="ds-card ds-lift glu-option"><span className="glu-icon is-phone" aria-hidden="true"><Smartphone size={22} /></span><h3>{t("Health Connect")}</h3>
        <p className="ds-sub">{t("On Android: readings from your sensor or meter app arrive automatically every few hours.")}</p></Link>
      <label className="ds-card ds-lift glu-option"><span className="glu-icon is-file" aria-hidden="true"><Upload size={22} /></span><h3>{t("Import a sensor export")}</h3>
        <p className="ds-sub">{t("A CSV from LibreView (FreeStyle Libre) or Dexcom Clarity, in mg/dL or mmol/L. Readings already here are skipped.")}</p>
        <input type="file" accept=".csv,text/csv,text/plain" disabled={busy} onChange={e => { const f = e.target.files?.[0]; e.target.value = ""; if (f) onFile(f); }} /></label>
      <TypeReading onAdded={onAdded} />
    </div></section>;
}

function TypeReading({ onAdded }: { onAdded: () => void }) {
  const now = () => { const d = new Date(); d.setMinutes(d.getMinutes() - d.getTimezoneOffset()); return d.toISOString().slice(0, 16); };
  const [at, setAt] = useState(now), [value, setValue] = useState(""), [unit, setUnit] = useState<Unit>("mg/dL"), [relation, setRelation] = useState("general");
  const [error, setError] = useState(""), [saving, setSaving] = useState(false), [done, setDone] = useState(false);
  const save = async () => {
    setSaving(true); setError(""); setDone(false);
    // With this device's offset, so the time stays right even when the profile's time zone differs (travel, a new phone).
    const off = -new Date(at).getTimezoneOffset(), abs = Math.abs(off), two = (n: number) => String(Math.floor(n)).padStart(2, "0");
    const stamped = `${at}:00${off >= 0 ? "+" : "-"}${two(abs / 60)}:${two(abs % 60)}`;
    try { await glucose("readings", "POST", { at: stamped, relation, [unit === "mg/dL" ? "mg_dl" : "mmol_l"]: Number(value) }); setValue(""); setDone(true); onAdded(); }
    catch (e) { setError(e instanceof Error ? e.message : t("Could not save. Nothing was changed.")); } finally { setSaving(false); }
  };
  return <form className="ds-card glu-option glu-type" onSubmit={e => { e.preventDefault(); void save(); }}>
    <span className="glu-icon is-type" aria-hidden="true"><Keyboard size={22} /></span><h3>{t("Type a reading")}</h3>
    <label className="onb-field">{t("When")}<input type="datetime-local" required value={at} max={now()} onChange={e => setAt(e.target.value)} /></label>
    <div className="glu-type-row"><label className="onb-field">{t("Reading")}<input type="number" required inputMode="decimal" step="any" min={unit === "mg/dL" ? 20 : 1.1} max={unit === "mg/dL" ? 600 : 33.3} value={value} onChange={e => setValue(e.target.value)} /></label>
      <label className="onb-field">{t("Unit")}<select value={unit} onChange={e => setUnit(e.target.value as Unit)}><option>mg/dL</option><option>mmol/L</option></select></label></div>
    <label className="onb-field">{t("When was it taken?")}<select value={relation} onChange={e => setRelation(e.target.value)}>
      <option value="general">{t("Any time")}</option><option value="fasting">{t("Fasting")}</option><option value="before_meal">{t("Before a meal")}</option><option value="after_meal">{t("After a meal")}</option></select></label>
    {error && <p role="alert" className="glu-error">{error}</p>}{done && <p role="status" className="glu-ok">{t("Saved.")}</p>}
    <button type="submit" className="ds-btn ds-btn-primary" disabled={saving || !value}>{t("Add reading")}</button>
  </form>;
}

function Sources({ data, onRemove, onDelete, unit }: { data: Summary; onRemove: (source: string) => void; onDelete: (id: string) => void; unit: Unit }) {
  return <section className="ds-section" aria-labelledby="h-sources"><h2 id="h-sources">{t("Where your readings come from")}</h2>
    <div className="ds-card"><ul className="glu-sources">{data.sources.map(s => <li key={s.source}><span><strong>{SOURCE_NAMES[s.source] ?? s.source}</strong> · {t("Readings in this period: {n}", { n: s.readings })}</span>
      {SOURCE_KEYS[s.source] && <button type="button" className="ds-btn ds-btn-quiet" onClick={() => { if (window.confirm(t("Remove every reading from {source}?", { source: SOURCE_NAMES[s.source] ?? s.source }))) onRemove(SOURCE_KEYS[s.source]); }}>
        <Trash2 size={16} aria-hidden="true" />{t("Remove all")}</button>}</li>)}</ul>
      {data.typed.length > 0 && <><h3>{t("Readings you typed")}</h3><ul className="glu-sources">{data.typed.map(r => <li key={r.id}><span className="t-num">{longDay(r.at.slice(0, 10))} · {time(r.at)} · {inUnit(r.mg_dl, unit)} {unit}</span>
        <button type="button" className="ds-btn ds-btn-quiet" aria-label={t("Delete the reading of {time}", { time: time(r.at) })} onClick={() => onDelete(r.id)}><Trash2 size={16} aria-hidden="true" /></button></li>)}</ul></>}
      <p className="ds-sub">{t("Readings from Health Connect are managed in Health Connect itself. Your readings are in your data export and are deleted with your account.")}</p></div></section>;
}
