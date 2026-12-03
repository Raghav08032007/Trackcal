// The steps of a planned run. Repeats read as "6 × 400 m with 1:30 recover between" rather than a dozen rows; the current step
// is marked while a guided run is going.
import { t } from "@/lib/i18n";
import { STEP_TITLES, clock, distanceText, paceText, type Step } from "@/lib/outdoors";

type Row = { step: Step; rest?: Step; times: number; first: number };
const same = (a: Step, b: Step) => a.kind === b.kind && a.distance_m === b.distance_m && a.duration_s === b.duration_s && a.zone === b.zone;
const amountOf = (s: Step) => s.distance_m ? distanceText(s.distance_m) : clock(s.duration_s ?? 0);

export function groupSteps(steps: Step[]): Row[] {
  const rows: Row[] = [];
  for (let i = 0; i < steps.length;) {
    const s = steps[i], rest = steps[i + 1];
    if (s.kind === "run" && rest && (rest.kind === "recover" || rest.kind === "walk")) {
      let times = 1, j = i + 2;
      while (j < steps.length && same(steps[j], s)) {
        times++;
        if (steps[j + 1] && same(steps[j + 1], rest)) j += 2; else { j += 1; break; }
      }
      if (times > 1) { rows.push({ step: s, rest, times, first: i }); i = j; continue; }
    }
    rows.push({ step: s, times: 1, first: i }); i++;
  }
  return rows;
}

export function PlanSteps({ steps, current = -1 }: { steps: Step[]; current?: number }) {
  const rows = groupSteps(steps);
  return <ol className="plan-steps">{rows.map((g, i) => {
    const active = current >= g.first && (i === rows.length - 1 || current < rows[i + 1].first);
    return <li key={i} data-kind={g.step.kind} aria-current={active ? "step" : undefined}>
      <strong>{g.times > 1 ? `${g.times} × ${amountOf(g.step)}` : amountOf(g.step)}</strong> <span>{t(STEP_TITLES[g.step.kind])}</span>
      {g.step.pace_s && <small>{t("at {pace} /km", { pace: paceText(g.step.pace_s) })}</small>}
      {g.rest && <small>{t("with {time} {kind} between", { time: amountOf(g.rest), kind: t(STEP_TITLES[g.rest.kind]).toLowerCase() })}</small>}
    </li>;
  })}</ol>;
}
