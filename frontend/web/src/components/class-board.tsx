// This week's leaderboard for one class (Phase 9, routers/classes.py): your result, your place, and the top ten.
import { t, number } from "@/lib/i18n";
import { Trophy } from "lucide-react";
import type { Board } from "@/lib/classes";

export function ClassBoardCard({ board }: { board: Board }) {
  const you = board.you;
  return <div className="class-board">
    <h3><Trophy size={18} aria-hidden="true" /> {t("This week's class leaderboard")}</h3>
    {you && <p className="water-total"><strong>{t("Your best: {reps} reps in {minutes} min", { reps: you.reps, minutes: number(you.minutes) })}</strong>
      {you.place !== null && board.people > 1 ? " · " + t("place {place} of {people}", { place: you.place, people: board.people }) : ""}
      {you.beat_percent !== null && board.people > 1 ? " · " + t("more reps than {percent}% of the class", { percent: you.beat_percent }) : ""}</p>}
    {!board.public ? <p className="account-fine">{t("Leaderboards are for adults. Your own results are saved and shown here.")}</p>
      : board.top.length > 0 && <ol className="class-board-list">{board.top.map(row => <li key={row.rank} className={row.you ? "is-you" : ""}>
        <span className="class-rank">{row.rank}</span><span className="class-name">{row.name}</span><span>{t("{reps} reps", { reps: row.reps })}</span></li>)}</ol>}
    {board.public && <p className="account-fine">{t("Only people with a public profile show by name; everyone else is “A TrackCal member”.")}</p>}
  </div>;
}
