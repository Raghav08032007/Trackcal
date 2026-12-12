// A club's weekly league (Phase 23): members who choose to join compare ring points, Monday to Sunday. Each ring gives up to
// 100 points a day, so closing it is the most it can earn and overdoing it never wins. Only points and rings closed show.
import { useCallback, useEffect, useState } from "react";
import { number, t } from "@/lib/i18n";
import Link from "@/lib/navigation";
import { Crown, Medal, Trophy } from "lucide-react";
import { leagueApi, RingsError, type League } from "@/lib/rings";

// Anything that isn't a real league (an old server, a feature switched off) hides the panel instead of breaking the club page.
const isLeague = (d: League | null | undefined): d is League => !!d && !!d.week && Array.isArray(d.table);

export function ClubLeague({ slug, member }: { slug: string; member: boolean }) {
  const [data, setData] = useState<League | null>(null), [busy, setBusy] = useState(false), [note, setNote] = useState(""), [off, setOff] = useState(false);
  const take = useCallback((d: League) => { if (isLeague(d)) setData(d); else setOff(true); }, []);
  const load = useCallback(() => leagueApi(slug).then(take).catch(e => { if (e instanceof RingsError && (e.status === 403 || e.status === 404)) setOff(true); else setNote(e instanceof Error ? e.message : String(e)); }), [slug, take]);
  useEffect(() => { void load(); }, [load, member]);
  if (off || (!data && !note)) return null;
  const toggle = async () => { if (!data) return; setBusy(true); setNote(""); try { take(await leagueApi(slug, !data.joined)); } catch (e) { setNote(e instanceof Error ? e.message : String(e)); } finally { setBusy(false); } };
  return <section className="account-card club-league" id="league" aria-labelledby="h-league">
    <div className="club-league-head">
      <h2 id="h-league"><Trophy size={20} aria-hidden="true" /> {t("Weekly league")}</h2>
      {data && <span className="ds-sub">{data.week.days_left ? t("Days left this week: {n}", { n: data.week.days_left }) : t("Last day of the week")}</span>}
    </div>
    {data && <p className="ds-sub">{data.rule}</p>}
    {data?.last_week.length ? <ol className="club-podium" aria-label={t("Last week's top three")}>{data.last_week.map((row, i) => <li key={row.handle} data-place={i + 1}>
      {i === 0 ? <Crown size={18} aria-hidden="true" /> : <Medal size={18} aria-hidden="true" />}<span>{row.display_name}</span><strong>{number(row.points)}</strong></li>)}</ol> : null}
    {data && (data.table.length ? <table className="club-table">
      <caption className="sr-only">{t("This week's points")}</caption>
      <thead><tr><th scope="col">#</th><th scope="col">{t("Member")}</th><th scope="col">{t("Points")}</th><th scope="col">{t("Rings closed")}</th></tr></thead>
      <tbody>{data.table.map(row => <tr key={row.handle} data-me={row.me || undefined}>
        <td>{number(row.rank)}</td>
        <td><Link href={`/u/${row.handle}`} className="club-person"><span className="club-avatar" aria-hidden="true">{row.display_name.slice(0, 1).toUpperCase()}</span>{row.display_name}{row.me && <span className="club-you">{t("you")}</span>}</Link></td>
        <td className="club-num">{number(row.points)}</td><td className="club-num">{number(row.closed)}</td>
      </tr>)}</tbody></table>
      : <p>{t("No one has joined this week's league yet.")}</p>)}
    {data && (data.can_join || data.joined) && <div className="account-actions">
      <button type="button" className={data.joined ? "account-secondary" : "account-primary"} disabled={busy} onClick={() => void toggle()}>{data.joined ? t("Leave the league") : t("Join the league")}</button>
      {!data.joined && <small className="ds-sub">{t("Others in this club will see your ring points and rings closed, nothing else.")}</small>}
    </div>}
    {note && <p role="alert">{note}</p>}
  </section>;
}
