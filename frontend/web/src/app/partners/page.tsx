// Partner desk (Phase 24, administrators only): add partner offers (a reward that costs points, or a link to the partner's
// page), switch them off, load the partner's codes, and sponsor a public challenge with a prize and bonus points.
import { useCallback, useEffect, useState } from "react";
import { number, t, msg } from "@/lib/i18n";
import Link from "@/lib/navigation";
import { useAccount } from "@/components/account-session";
import { Gift, Megaphone, Plus, Upload } from "lucide-react";
import { CATEGORY, rewardsApi, type Offer } from "@/lib/partners";

export const metadata = { title: msg("TrackCal — Partner desk") };

type Desk = { offers: Offer[]; sponsored: { id: string; title: string; sponsor: string; prize: string | null; bonus_points: number; starts_on: string; ends_on: string }[] };
const EMPTY = { partner: "", title: "", body: "", category: "gear" as Offer["category"], kind: "reward" as Offer["kind"], cost: 200, url: "", regions: "", sample: true, ends_on: "" };

export default function Page() {
  const { ready, user } = useAccount();
  if (!ready) return <main className="account-loading">{t("Loading…")}</main>;
  if (!user) return <main className="account-page"><section className="account-card"><h1>{t("Partner desk")}</h1><Link href="/login?next=/partners" className="account-primary">{t("Sign in")}</Link></section></main>;
  return <DeskPage />;
}

function DeskPage() {
  const [data, setData] = useState<Desk | null>(null), [error, setError] = useState(""), [note, setNote] = useState(""), [busy, setBusy] = useState(false);
  const load = useCallback(() => rewardsApi<Desk>("admin").then(setData).catch(e => setError(e instanceof Error ? e.message : String(e))), []);
  useEffect(() => { void load(); }, [load]);
  const act = async (path: string, method: string, body: unknown, done: string) => {
    setBusy(true); setError(""); setNote("");
    try { await rewardsApi(path, method, body); setNote(done); await load(); return true; } catch (e) { setError(e instanceof Error ? e.message : String(e)); return false; } finally { setBusy(false); }
  };
  if (error && !data) return <main className="ds-page pw-page"><section className="ds-card"><h1>{t("Partner desk")}</h1><p role="alert">{error}</p></section></main>;
  if (!data) return <main className="ds-page pw-page"><div className="ds-skeleton pw-skeleton" aria-hidden="true" /></main>;
  return <main className="ds-page pw-page">
    <section className="ds-card"><h1><Megaphone size={22} aria-hidden="true" /> {t("Partner desk")}</h1>
      <p className="ds-sub">{t("Offers show only on the Rewards page, labelled \"Partner offer\", the same for everyone. Mark an offer as a sample until the partner has signed.")}</p></section>
    {error && <p role="alert" className="camera-alert">{error}</p>}
    {note && <p role="status" className="pw-done">{note}</p>}
    <NewOffer act={act} busy={busy} />
    <section className="pw-offers" aria-labelledby="h-desk-offers">
      <h2 id="h-desk-offers"><Gift size={20} aria-hidden="true" /> {t("Offers")}</h2>
      {data.offers.length === 0 ? <p className="ds-card ds-sub">{t("No offers yet.")}</p>
        : <ul className="pw-grid">{data.offers.map(o => <DeskOffer key={o.id} o={o} act={act} busy={busy} />)}</ul>}
    </section>
    <Sponsor act={act} busy={busy} sponsored={data.sponsored} />
  </main>;
}

type Act = (path: string, method: string, body: unknown, done: string) => Promise<boolean>;

function NewOffer({ act, busy }: { act: Act; busy: boolean }) {
  const [f, setF] = useState(EMPTY);
  const set = <K extends keyof typeof EMPTY>(k: K, v: (typeof EMPTY)[K]) => setF(x => ({ ...x, [k]: v }));
  const body = () => ({ partner: f.partner, title: f.title, body: f.body, category: f.category, kind: f.kind, cost: f.kind === "reward" ? f.cost : null,
    url: f.url || null, regions: f.regions, sample: f.sample, ends_on: f.ends_on || null });
  return <form className="ds-card pw-form" onSubmit={async e => { e.preventDefault(); if (await act("admin/offers", "POST", body(), t("Offer added."))) setF(EMPTY); }}>
    <h2>{t("Add an offer")}</h2>
    <label className="pw-field">{t("Partner")}<input value={f.partner} onChange={e => set("partner", e.target.value)} required minLength={2} maxLength={60} /></label>
    <label className="pw-field">{t("Title")}<input value={f.title} onChange={e => set("title", e.target.value)} required minLength={3} maxLength={120} /></label>
    <label className="pw-field pw-wide">{t("Details")}<input value={f.body} onChange={e => set("body", e.target.value)} maxLength={500} /></label>
    <label className="pw-field">{t("Kind")}<select value={f.kind} onChange={e => set("kind", e.target.value as Offer["kind"])}><option value="reward">{t("Reward for points")}</option><option value="link">{t("Link to the partner's page")}</option></select></label>
    <label className="pw-field">{t("Category")}<select value={f.category} onChange={e => set("category", e.target.value as Offer["category"])}>{(Object.keys(CATEGORY) as Offer["category"][]).map(k => <option key={k} value={k}>{t(CATEGORY[k])}</option>)}</select></label>
    {f.kind === "reward" && <label className="pw-field">{t("Cost in points")}<input type="number" min={10} max={100000} value={f.cost} onChange={e => set("cost", Number(e.target.value))} /></label>}
    <label className="pw-field">{t("Partner's page (https://)")}<input type="url" value={f.url} onChange={e => set("url", e.target.value)} required={f.kind === "link"} placeholder="https://" /></label>
    <label className="pw-field">{t("Where it works")}<input value={f.regions} onChange={e => set("regions", e.target.value)} maxLength={120} /></label>
    <label className="pw-field">{t("Last day")}<input type="date" value={f.ends_on} onChange={e => set("ends_on", e.target.value)} /></label>
    <label className="pw-check"><input type="checkbox" checked={f.sample} onChange={e => set("sample", e.target.checked)} />{t("Sample (no signed partner yet)")}</label>
    <button className="ds-btn ds-btn-primary" disabled={busy}><Plus size={16} aria-hidden="true" /> {t("Add the offer")}</button>
  </form>;
}

function DeskOffer({ o, act, busy }: { o: Offer; act: Act; busy: boolean }) {
  const [codes, setCodes] = useState("");
  const same = { partner: o.partner, title: o.title, body: o.body, category: o.category, kind: o.kind, cost: o.cost, url: o.url, regions: o.regions, sample: o.sample, ends_on: o.ends_on };
  return <li className={`ds-card pw-offer${o.active ? "" : " pw-offer-off"}`}>
    <div className="pw-tags"><span className="pw-label">{o.kind === "reward" ? t("Reward for points") : t("Link to the partner's page")}</span>{o.sample && <span className="pw-sample">{t("Sample")}</span>}{!o.active && <span className="pw-cat">{t("Off")}</span>}</div>
    <h3>{o.title}</h3><p className="pw-partner">{o.partner}</p>
    <p className="pw-small">{o.kind === "reward" ? t("{n} points", { n: number(o.cost ?? 0) }) : o.url}{" · "}{t("Codes given: {n}", { n: number(o.used ?? 0) })}{o.left !== null ? " · " + t("Codes left: {n}", { n: number(o.left) }) : ""}</p>
    <button className="ds-btn ds-btn-quiet" disabled={busy} onClick={() => act(`admin/offers/${o.id}`, "PUT", { ...same, active: !o.active }, o.active ? t("Offer switched off.") : t("Offer switched on."))}>
      {o.active ? t("Switch off") : t("Switch on")}</button>
    {o.kind === "reward" && !o.sample && <form className="pw-inline" onSubmit={async e => { e.preventDefault(); if (await act(`admin/offers/${o.id}/codes`, "POST", { codes: codes.split(/\s+/).filter(Boolean) }, t("Codes added."))) setCodes(""); }}>
      <label className="pw-field">{t("Partner's codes, one per line")}<textarea rows={3} value={codes} onChange={e => setCodes(e.target.value)} /></label>
      <button className="ds-btn ds-btn-quiet" disabled={busy || !codes.trim()}><Upload size={16} aria-hidden="true" /> {t("Add codes")}</button></form>}
  </li>;
}

function Sponsor({ act, busy, sponsored }: { act: Act; busy: boolean; sponsored: Desk["sponsored"] }) {
  const [id, setId] = useState(""), [name, setName] = useState(""), [url, setUrl] = useState(""), [prize, setPrize] = useState(""), [bonus, setBonus] = useState(100);
  return <section className="ds-card pw-form" aria-labelledby="h-sponsor">
    <h2 id="h-sponsor"><Megaphone size={20} aria-hidden="true" /> {t("Sponsor a challenge")}</h2>
    <p className="ds-sub">{t("Public challenges only. Everyone sees the word \"Sponsored\" and the sponsor's name. Bonus points go to people with rewards on who finish it.")}</p>
    <form className="pw-form-grid" onSubmit={async e => { e.preventDefault(); await act(`admin/challenges/${id.trim()}`, "PUT", { name, url: url || null, prize: prize || null, bonus_points: bonus }, t("Challenge sponsored.")); }}>
      <label className="pw-field">{t("Challenge ID")}<input value={id} onChange={e => setId(e.target.value)} required pattern="[0-9a-fA-F-]{36}" /></label>
      <label className="pw-field">{t("Sponsor")}<input value={name} onChange={e => setName(e.target.value)} required minLength={2} maxLength={60} /></label>
      <label className="pw-field">{t("Sponsor's page (https://)")}<input type="url" value={url} onChange={e => setUrl(e.target.value)} placeholder="https://" /></label>
      <label className="pw-field">{t("Prize")}<input value={prize} onChange={e => setPrize(e.target.value)} maxLength={160} /></label>
      <label className="pw-field">{t("Bonus points")}<input type="number" min={0} max={500} value={bonus} onChange={e => setBonus(Number(e.target.value))} /></label>
      <button className="ds-btn ds-btn-primary" disabled={busy}>{t("Save the sponsor")}</button>
    </form>
    {sponsored.length > 0 && <ul className="pw-sponsored">{sponsored.map(c => <li key={c.id}><strong>{c.title}</strong> · {c.sponsor}{c.prize ? ` · ${c.prize}` : ""} · {t("{n} points", { n: number(c.bonus_points) })}
      <button className="ds-btn ds-btn-quiet" disabled={busy} onClick={() => act(`admin/challenges/${c.id}`, "PUT", { name: null }, t("Sponsor removed."))}>{t("Remove the sponsor")}</button></li>)}</ul>}
  </section>;
}
