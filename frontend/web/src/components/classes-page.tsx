// Classes (Phase 9): follow-along classes the 3D coach leads and the camera counts, with this week's leaderboard; plus
// "repeat my last workout" in one tap and your personal records (lib/classes.ts, lib/records.ts, routers/classes.py).
import { t } from "@/lib/i18n";
import { useEffect, useState } from "react";
import { Clock3, Dumbbell, Medal, Play, Repeat2, Trophy } from "lucide-react";
import Link, { useRouter } from "@/lib/navigation";
import { useAccount } from "./account-session";
import { MoveThumb } from "./exercise-demo";
import { ClassBoardCard } from "./class-board";
import { MOVES } from "@/lib/pose/exercise-motions";
import { EXERCISES } from "@/lib/pose/types";
import { wellnessRequest, type Session, type TrainingData } from "@/lib/wellness";
import { CATEGORY, CLASSES, LEVEL, classBoard, classMinutes, type Board, type ClassCategory, type FitnessClass } from "@/lib/classes";
import { exerciseTitle, lastWorkout, personalRecords } from "@/lib/records";

const FILTERS: ("all" | ClassCategory)[] = ["all", "strength", "hiit", "mobility", "yoga"];

export function ClassesPage() {
  const { user } = useAccount(), [filter, setFilter] = useState<"all" | ClassCategory>("all"), [sessions, setSessions] = useState<Session[] | null>(null);
  useEffect(() => { if (!user) return; let live = true; wellnessRequest<TrainingData>("training").then(d => { if (live) setSessions(d.sessions ?? []); }).catch(() => { if (live) setSessions([]); }); return () => { live = false; }; }, [user]);
  const shown = CLASSES.filter(c => filter === "all" || c.category === filter);
  return <main className="wellness-page classes-page">
    <section className="camera-intro"><span className="eyebrow">{t("FOLLOW ALONG")}</span><h1>{t("Classes")}</h1>
      <p>{t("Your 3D coach shows every move, your camera counts every rep and coaches your form, and the rests run themselves.")}</p></section>
    {user && sessions && <Shortcuts sessions={sessions} />}
    <nav className="class-filters" aria-label={t("Kind of class")}>{FILTERS.map(f => <button key={f} type="button" aria-pressed={filter === f} onClick={() => setFilter(f)}>{f === "all" ? t("All") : t(CATEGORY[f])}</button>)}</nav>
    <div className="class-grid">{shown.map(c => <ClassCard key={c.id} c={c} signedIn={!!user} />)}</div>
  </main>;
}

function ClassCard({ c, signedIn }: { c: FitnessClass; signedIn: boolean }) {
  const [board, setBoard] = useState<Board | null>(null), [open, setOpen] = useState(false);
  const href = c.href ?? `/workouts/camera?class=${c.id}`;
  return <section className={`account-card class-card class-${c.category}`}>
    <span className="class-tag">{t(CATEGORY[c.category])} · {t(LEVEL[c.level])}</span>
    <h2>{t(c.name)}</h2>
    <p className="class-meta"><Clock3 size={15} aria-hidden="true" /> {t("{minutes} min", { minutes: classMinutes(c) })}
      {c.steps.length > 0 && <> · {t("{moves} moves × {rounds} rounds", { moves: c.steps.length, rounds: c.rounds })}</>}
      {c.gear === "dumbbells" && <> · <Dumbbell size={15} aria-hidden="true" /> {t("Dumbbells")}</>}</p>
    <p>{t(c.intro)}</p>
    {c.steps.length > 0 && <ul className="class-moves" aria-label={t("Moves")}>{c.steps.map(([kind, reps]) => <li key={kind}>
      <MoveThumb move={MOVES[kind]} weights={c.gear === "dumbbells"} title={EXERCISES[kind].title} /><small>{t(EXERCISES[kind].title)} × {reps}</small></li>)}</ul>}
    <div className="account-actions"><Link className="destination-button class-start" href={href}><Play size={16} aria-hidden="true" /> {c.href ? t("Open in the Yoga studio") : t("Start class")}</Link></div>
    {signedIn && !c.href && <details className="class-board-details" onToggle={e => { const o = (e.target as HTMLDetailsElement).open; setOpen(o); if (o && !board) void classBoard(c.id).then(setBoard).catch(() => {}); }}>
      <summary><Trophy size={16} aria-hidden="true" /> {t("Leaderboard")}</summary>
      {open && (board ? (board.top.length || board.you ? <ClassBoardCard board={board} /> : <p>{t("No one has finished this class this week. Be the first.")}</p>) : <p>{t("Loading…")}</p>)}
    </details>}
  </section>;
}

function Shortcuts({ sessions }: { sessions: Session[] }) {
  const router = useRouter(), last = lastWorkout(sessions), records = personalRecords(sessions).slice(0, 6), [busy, setBusy] = useState(false), [error, setError] = useState("");
  if (!last && !records.length) return null;
  const repeat = async () => {
    if (!last) return;
    if (last.camera) { router.push(`/workouts/camera?steps=${encodeURIComponent(last.camera)}`); return; }
    setBusy(true);
    try { await wellnessRequest("sessions", { id: crypto.randomUUID(), name: last.name, exercises: last.exercises }); router.push("/workouts#active-session"); }
    catch (e) { setError((e as Error).message); } finally { setBusy(false); }
  };
  return <section className="account-card class-shortcuts">
    {last && <div className="class-repeat"><div><strong>{t("Your last workout")}</strong><p>{last.name}</p></div>
      <button type="button" className="account-primary" disabled={busy} onClick={() => void repeat()}><Repeat2 size={16} aria-hidden="true" /> {t("Do it again")}</button></div>}
    {error && <p role="alert" className="camera-alert">{error}</p>}
    {records.length > 0 && <><h2><Medal size={20} aria-hidden="true" /> {t("Personal records")}</h2>
      <ul className="class-records">{records.map(r => <li key={r.exercise}><span>{t(exerciseTitle(r))}</span>
        <strong>{r.best1rm ? t("{kg} kg estimated one-rep max", { kg: r.best1rm }) : r.bestLoad > 0 ? t("{kg} kg", { kg: r.bestLoad }) : t("{reps} reps in a set", { reps: r.bestReps })}</strong></li>)}</ul>
      <Link href="/progress" className="account-fine">{t("All your progress")}</Link></>}
  </section>;
}
