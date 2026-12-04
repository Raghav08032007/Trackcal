import { t } from "@/lib/i18n";
import { BadgeCheck, Star } from "lucide-react";
import { initials, KIND_LABELS, type Kind } from "@/lib/experts";

/** No photos of people: a coloured monogram, its colours chosen by the kind of expert. */
export function ExpertAvatar({ name, kind, size = "md" }: { name: string; kind: Kind; size?: "sm" | "md" | "lg" }) {
  return <span className={`expert-avatar expert-avatar-${kind} expert-avatar-${size}`} aria-hidden="true">{initials(name)}</span>;
}

export function Verified() {
  return <span className="expert-verified" title={t("Qualifications checked by TrackCal")}><BadgeCheck size={16} aria-hidden="true" />{t("Checked")}</span>;
}

export function KindChip({ kind }: { kind: Kind }) {
  return <span className={`expert-kind expert-kind-${kind}`}>{t(KIND_LABELS[kind])}</span>;
}

export function Rating({ rating, reviews }: { rating: number | null; reviews: number }) {
  if (!rating || !reviews) return <span className="expert-rating expert-new">{t("New")}</span>;
  return <span className="expert-rating" aria-label={t("Rated {n} out of 5 from {count} reviews", { n: rating, count: reviews })}>
    <Star size={15} aria-hidden="true" fill="currentColor" /><strong>{rating.toFixed(1)}</strong><span aria-hidden="true">({reviews})</span></span>;
}

/** Five tap targets for a rating, each at least 44 px. */
export function StarPicker({ value, onChange }: { value: number; onChange: (n: number) => void }) {
  return <div className="expert-stars" role="radiogroup" aria-label={t("Your rating")}>
    {[1, 2, 3, 4, 5].map(n => <button key={n} type="button" role="radio" aria-checked={value === n} aria-label={t("{n} out of 5", { n })}
      className={n <= value ? "on" : ""} onClick={() => onChange(n)}><Star size={26} aria-hidden="true" fill={n <= value ? "currentColor" : "none"} /></button>)}
  </div>;
}
