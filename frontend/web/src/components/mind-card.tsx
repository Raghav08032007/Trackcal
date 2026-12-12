// The Today card for Calm mind (Phase 22): the 10-second mood check-in right on Today, then a line about the trend and a way
// into the Calm mind page. Signed in only; if the server can't be reached the card stays away.
import { useEffect, useState } from "react";
import { t } from "@/lib/i18n";
import Link from "@/lib/navigation";
import { ChevronRight, Sparkles } from "lucide-react";
import { useAccount } from "./account-session";
import { MoodCheckin, MoodFace } from "./mood-checkin";
import { mindApi, moodLabel, type Checkin, type Overview } from "@/lib/mind";

export function MindCard() {
  const { user } = useAccount(), id = user?.id;
  const [data, setData] = useState<Overview | null>(null), [mine, setMine] = useState<Checkin | null>(null);
  useEffect(() => {
    if (!id) return;
    let live = true;
    mindApi<Overview>("").then(o => { if (live) { setData(o); setMine(o.checkin); } }).catch(() => { /* the card is optional */ });
    return () => { live = false; };
  }, [id]);
  if (!user || !data) return null;
  const trend = data.trend.direction === "up" ? t("Your mood is rising.") : data.trend.direction === "down" ? t("Your mood has dipped lately.") : data.trend.direction === "steady" ? t("Your mood has been steady.") : t("Check in daily to see your trend.");
  return <section className="mind-today" aria-labelledby="h-mind-today">
    <div className="mind-today-head"><h2 id="h-mind-today"><Sparkles size={18} aria-hidden="true" /> {mine ? t("Today's mood") : t("How are you feeling?")}</h2>
      <Link href="/mind" className="mind-today-link">{t("Calm mind")}<ChevronRight size={16} aria-hidden="true" /></Link></div>
    {mine ? <p className="mind-today-done"><MoodFace mood={mine.mood} size={34} /><span><strong>{t(moodLabel(mine.mood))}</strong><span>{trend}</span></span></p>
      : <MoodCheckin initial={null} compact onSaved={setMine} />}
  </section>;
}
