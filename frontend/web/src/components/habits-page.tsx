// Habits and water (Phase 7): today's water against a goal from your weight, with one-tap glasses, and "Small habits,
// week 1", seven five-minute lessons that quote your own last 7 days (lib/habit-course.ts, services/habits.py).
import { t, number } from "@/lib/i18n";
import { useCallback, useEffect, useState } from "react";
import { Check, ChevronLeft, Droplets, GlassWater, Undo2 } from "lucide-react";
import Link from "@/lib/navigation";
import { useAccount } from "./account-session";
import { useDay } from "@/lib/days";
import { localDate, useLocalState } from "@/lib/use-local-state";
import { COURSE_KEY, LESSONS, courseScore, doneToday, habitData, nextLesson, yourData, type CourseProgress, type Insights } from "@/lib/habit-course";

export function HabitsPage() {
  const { ready, user } = useAccount();
  if (!ready) return <main className="account-loading">{t("Loading…")}</main>;
  if (!user) return <main className="account-page"><section className="account-card"><h1>{t("Habits and water")}</h1>
    <p>{t("Sign in for short daily lessons that use your own food and sleep, and a water goal that fits your body.")}</p>
    <div className="gate-actions"><Link className="gate-primary" href="/login">{t("Sign in")}</Link></div></section></main>;
  return <Habits key={user.id} />;
}

function Habits() {
  const [data, setData] = useState<Insights | null>(null), [error, setError] = useState("");
  const load = useCallback(() => habitData().then(v => { setData(v); setError(""); }).catch(e => setError(e.message)), []);
  useEffect(() => { void load(); }, [load]);
  return <main className="account-page habits-page">
    <section className="camera-intro"><span className="eyebrow">{t("SMALL HABITS")}</span><h1>{t("Habits and water")}</h1>
      <p>{t("Five minutes a day to understand hunger, sleep and portions, using your own diary, plus a water goal that fits your body.")}</p></section>
    {error && <p role="alert" className="camera-alert">{error}</p>}
    <WaterCard data={data} onChange={load} />
    <Course data={data} />
  </main>;
}

const GLASSES = [250, 500] as const;

/** Today's water from the same day record the Today card uses (lib/days.ts), so both always show one number and one goal. */
function WaterCard({ data, onChange }: { data: Insights | null; onChange: () => void }) {
  const { day, update } = useDay(data?.today ?? ""), [last, setLast] = useState<number | null>(null), [note, setNote] = useState("");
  if (!data || !day) return <section className="account-card water-card" aria-busy="true"><h2>{t("Water today")}</h2><p>{t("Loading…")}</p></section>;
  const share = Math.min(1, day.water_ml / day.water_goal_ml), behind = expectedBy(day.water_goal_ml) - day.water_ml;
  const add = (ml: number) => { update({ add: { water_ml: ml } }); setLast(ml); setNote(t("Added {ml} ml.", { ml })); window.setTimeout(onChange, 1500); };
  const undo = () => { if (last === null) return; update({ add: { water_ml: -last } }); setLast(null); setNote(t("Removed.")); window.setTimeout(onChange, 1500); };
  return <section className="account-card water-card"><h2><Droplets size={20} aria-hidden="true" /> {t("Water today")}</h2>
    <div className="water-meter" role="progressbar" aria-valuemin={0} aria-valuemax={day.water_goal_ml} aria-valuenow={day.water_ml} aria-label={t("Water today")}>
      <span style={{ width: `${share * 100}%` }} /></div>
    <p className="water-total"><strong>{t("{today} of {goal} ml", { today: number(day.water_ml), goal: number(day.water_goal_ml) })}</strong>
      {" · "}{share >= 1 ? t("Goal reached. Well done!") : behind >= 300 ? t("About {ml} ml behind the day's pace.", { ml: number(Math.round(behind / 50) * 50) }) : t("On pace for today.")}</p>
    <div className="account-actions">{GLASSES.map(ml => <button key={ml} type="button" className="account-primary" onClick={() => add(ml)}>
      <GlassWater size={16} aria-hidden="true" /> {ml === 250 ? t("+ Glass (250 ml)") : t("+ Bottle (500 ml)")}</button>)}
      {last !== null && <button type="button" className="account-secondary" onClick={undo}><Undo2 size={16} aria-hidden="true" /> {t("Undo")}</button>}</div>
    {note && <p role="status">{note}</p>}
    <p className="account-fine">{day.water_goal_basis === "yours" ? t("This is the water goal you set on the Today card.")
      : day.water_goal_basis === "weight" ? t("Your goal is about 35 ml for each kg you weigh, between 1.5 and 4 litres. Drink more in hot weather or when you exercise.")
      : t("Add your weight on the Me page for a goal that fits you. Until then, 2 litres is a common starting point.")}{" "}
      {t("If you have kidney or heart problems, ask your doctor how much to drink.")}{" "}
      <Link href="/routine">{t("Water reminders")}</Link></p>
  </section>;
}

/** Water a steady drinker would have had by now, spread from 8 am to 10 pm (services/habits.expected_by). */
function expectedBy(goal: number) {
  const d = new Date(), now = Math.min(22 * 60, Math.max(8 * 60, d.getHours() * 60 + d.getMinutes()));
  return Math.round(goal * (now - 8 * 60) / (14 * 60));
}

function Course({ data }: { data: Insights | null }) {
  const [progress, setProgress] = useLocalState<CourseProgress>(COURSE_KEY, {}), [open, setOpen] = useState<number | null>(null);
  const today = data?.today ?? localDate(), next = nextLesson(progress), finished = LESSONS.filter(l => progress[l.id]).length;
  if (open !== null) return <LessonPlayer index={open} data={data} onClose={() => setOpen(null)}
    onDone={right => { const id = LESSONS[open].id; setProgress(p => p[id] ? p : { ...p, [id]: { done: today, right } }); setOpen(null); }} />;
  return <section className="account-card habit-course"><h2>{t("Small habits, week 1")}</h2>
    <p>{t("Seven five-minute lessons. Each ends with a quiz question, a look at your own data and one small habit for the day.")}</p>
    <div className="water-meter course-meter" role="progressbar" aria-valuemin={0} aria-valuemax={100} aria-valuenow={courseScore(progress)} aria-label={t("Course progress")}>
      <span style={{ width: `${courseScore(progress)}%` }} /></div>
    <p className="water-total"><strong>{t("{done} of {total} lessons", { done: finished, total: LESSONS.length })}</strong>
      {finished === LESSONS.length ? " · " + t("Week 1 complete. Keep the habit that felt easiest.") : doneToday(progress, today) ? " · " + t("Today's lesson is done. Come back tomorrow; one a day works best.") : ""}</p>
    <ol className="habit-days">{LESSONS.map((lesson, i) => {
      const done = !!progress[lesson.id], available = done || i <= next;
      return <li key={lesson.id} className={done ? "is-done" : i === next ? "is-next" : ""}>
        <button type="button" disabled={!available} onClick={() => setOpen(i)} aria-label={t("Day {day}: {title}", { day: i + 1, title: t(lesson.title) })}>
          <span className="habit-day-number" aria-hidden="true">{done ? <Check size={18} /> : i + 1}</span>
          <span><strong>{t(lesson.title)}</strong><small>{done ? t("Done") : i === next ? t("{minutes} min · up next", { minutes: lesson.minutes }) : t("Opens after day {day}", { day: i })}</small></span>
        </button></li>;
    })}</ol>
  </section>;
}

function LessonPlayer({ index, data, onClose, onDone }: { index: number; data: Insights | null; onClose: () => void; onDone: (right: boolean) => void }) {
  const lesson = LESSONS[index], [step, setStep] = useState(0), [picked, setPicked] = useState<number | null>(null), [first, setFirst] = useState<number | null>(null);
  const cards = lesson.cards.length, quiz = cards, summary = cards + 1;
  return <section className="account-card habit-lesson" aria-labelledby="lesson-title">
    <button type="button" className="account-secondary habit-back" onClick={onClose}><ChevronLeft size={16} aria-hidden="true" /> {t("All lessons")}</button>
    <span className="eyebrow">{t("DAY {day} · {minutes} MIN", { day: index + 1, minutes: lesson.minutes })}</span>
    <h2 id="lesson-title">{t(lesson.title)}</h2>
    <div className="habit-steps" aria-hidden="true">{Array.from({ length: summary + 1 }, (_, i) => <span key={i} className={i <= step ? "on" : ""} />)}</div>
    {step < quiz && <div className="habit-card" key={step}><p>{t(lesson.cards[step])}</p>
      <div className="account-actions">{step > 0 && <button type="button" className="account-secondary" onClick={() => setStep(step - 1)}>{t("Back")}</button>}
        <button type="button" className="account-primary" onClick={() => setStep(step + 1)}>{step === cards - 1 ? t("Quick question") : t("Next")}</button></div></div>}
    {step === quiz && <div className="habit-card" key="quiz"><p><strong>{t(lesson.question)}</strong></p>
      <div className="habit-options" role="group" aria-label={t(lesson.question)}>{lesson.options.map((option, i) =>
        <button key={i} type="button" aria-pressed={picked === i} className={picked === i ? (i === lesson.answer ? "is-right" : "is-wrong") : ""}
          onClick={() => { setPicked(i); if (first === null) setFirst(i); }}>{t(option)}</button>)}</div>
      {picked !== null && <p role="status" className={picked === lesson.answer ? "habit-right" : "habit-wrong"}>
        {picked === lesson.answer ? t("Right.") : t("Not quite; try again.")} {picked === lesson.answer && t(lesson.why)}</p>}
      <div className="account-actions"><button type="button" className="account-primary" disabled={picked !== lesson.answer} onClick={() => setStep(summary)}>{t("Next")}</button></div></div>}
    {step === summary && <div className="habit-card" key="summary">
      <h3>{t("Your data")}</h3><p>{yourData(lesson.id, data)}</p>
      <h3>{t("Today's small habit")}</h3><p className="habit-action">{t(lesson.action)}</p>
      <div className="account-actions"><button type="button" className="account-primary" onClick={() => onDone(first === lesson.answer)}><Check size={16} aria-hidden="true" /> {t("Done")}</button></div></div>}
  </section>;
}
