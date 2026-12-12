// The Today card for cycle tracking (Phase 21). It asks the server only on devices where cycle tracking was set up, and
// stays away when it is hidden or locked with a PIN (a locked card would say there is something to hide).
import { useEffect, useState } from "react";
import { t } from "@/lib/i18n";
import Link from "@/lib/navigation";
import { CalendarHeart, ChevronRight } from "lucide-react";
import { ON, PHASE_TEXT, countdown, cycleApi, hiddenHere, remember, type Overview, type Ready } from "@/lib/cycle";

export function CycleCard() {
  const [data, setData] = useState<Ready | null>(null);
  useEffect(() => {
    let on = false;
    try { on = localStorage.getItem(ON) === "1"; } catch { /* storage off */ }
    if (!on || hiddenHere()) return;
    let live = true;
    cycleApi<Overview>("").then(o => { remember(o); if (live && !o.locked && o.set_up && !o.hidden) setData(o as Ready); }).catch(() => { /* the card is optional */ });
    return () => { live = false; };
  }, []);
  if (!data) return null;
  const left = countdown(data), mode = data.settings.mode;
  const line = mode === "pregnancy" && data.pregnancy ? t("Week {week} of pregnancy", { week: data.pregnancy.week })
    : mode === "postpartum" && data.postpartum ? t("{weeks} weeks after birth", { weeks: data.postpartum.weeks })
    : left.kind === "late" ? t("Period {n} days late", { n: left.days }) : left.kind === "due" ? t("Period due about now")
    : left.kind === "soon" ? t("Period in about {n} days", { n: left.days }) : t("Log your period");
  return <Link href="/cycle" className="cyc-today-card">
    <span className="cyc-today-icon" aria-hidden="true"><CalendarHeart size={22} /></span>
    <span><strong>{data.phase ? t(PHASE_TEXT[data.phase]) : t("Cycle")}{data.cycle_day ? ` · ${t("day {n}", { n: data.cycle_day })}` : ""}</strong><span>{line}</span></span>
    <ChevronRight size={18} aria-hidden="true" />
  </Link>;
}
