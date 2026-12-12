// A sponsored challenge (Phase 24): the word "Sponsored" and the sponsor's name are always shown together, with the prize
// and any bonus points. Sponsors are set by TrackCal's administrators; they never see who takes part.
import { number, t } from "@/lib/i18n";
import { Megaphone } from "lucide-react";
import type { Sponsor } from "@/lib/partners";

export function SponsorNote({ sponsor, compact = false }: { sponsor: Sponsor | null | undefined; compact?: boolean }) {
  if (!sponsor) return null;
  return <p className={`pw-sponsor${compact ? " pw-sponsor-compact" : ""}`}>
    <span className="pw-label"><Megaphone size={14} aria-hidden="true" /> {t("Sponsored")}</span>
    {sponsor.url ? <a href={sponsor.url} target="_blank" rel="sponsored noopener noreferrer">{sponsor.name}</a> : <strong>{sponsor.name}</strong>}
    {!compact && sponsor.prize && <span>{t("Prize: {prize}", { prize: sponsor.prize })}</span>}
    {sponsor.bonus_points > 0 && <span>{t("+{n} rewards points for finishing", { n: number(sponsor.bonus_points) })}</span>}
  </p>;
}
