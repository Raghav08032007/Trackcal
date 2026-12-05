// Family (Phase 17): up to five people with Premium on one plan, a shared shopping list, a week of meals, and child
// profiles that a parent makes and looks after. Tabs: people, meals, shopping (?tab=meals|list).
import { t, msg } from "@/lib/i18n";
import { useEffect, useState } from "react";
import { CalendarDays, Gem, HeartHandshake, Pencil, ShoppingCart, Sparkles, Users } from "lucide-react";
import Link, { useRouter, useSearch } from "@/lib/navigation";
import { useAccount } from "@/components/account-session";
import { FamilyPeople } from "@/components/family-people";
import { FamilyMeals } from "@/components/family-meals";
import { FamilyList } from "@/components/family-list";
import { PENDING_INVITE, familyRequest, inFamily, type InFamily, type Overview } from "@/lib/family";

export const metadata = { title: msg("TrackCal — Family") };
type Tab = "people" | "meals" | "list";
const errorText = (e: unknown) => e instanceof Error ? e.message : t("That didn't work. Please try again.");

function Start({ data, onMade }: { data: Extract<Overview, { family: null }>; onMade: (next: InFamily) => void }) {
  const [name, setName] = useState(""), [busy, setBusy] = useState(false), [error, setError] = useState("");
  const start = async () => {
    setBusy(true); setError("");
    try { onMade(await familyRequest<InFamily>("", { name: name.trim() })); } catch (e) { setError(errorText(e)); } finally { setBusy(false); }
  };
  const promises: [typeof Users, string, string][] = [
    [Gem, msg("Premium for everyone"), msg("One Family plan covers up to 5 people.")],
    [ShoppingCart, msg("One shopping list"), msg("Anyone adds, anyone ticks, in the shop or at home.")],
    [CalendarDays, msg("The week's meals"), msg("Who cooks what, and what it needs.")],
    [HeartHandshake, msg("Safe for children"), msg("Child profiles hide calorie numbers and close the adult areas.")]];
  return <>
    <ul className="family-promises">{promises.map(([Icon, title, text], i) => <li key={title} style={{ animationDelay: `${i * 70}ms` }}>
      <span className={`family-promise-icon family-tone-${i}`}><Icon size={20} aria-hidden="true" /></span><div><strong>{t(title)}</strong><p>{t(text)}</p></div></li>)}</ul>
    {data.can_create ? <form className="account-card family-start" onSubmit={e => { e.preventDefault(); void start(); }}>
      <h2>{t("Start your family")}</h2>
      <label>{t("Family name")}<input value={name} maxLength={60} placeholder={t("e.g. The Sharmas")} onChange={e => setName(e.target.value)} required /></label>
      {error && <p className="account-error" role="alert">{error}</p>}
      <button className="account-primary" disabled={busy || !name.trim()}><Sparkles size={16} aria-hidden="true" />{t("Start the family")}</button>
      <p className="account-fine">{t("Someone already started one? Ask them for an invite link and open it.")}</p>
    </form> : <section className="account-card"><p>{t("Ask a parent to add you to their family.")}</p></section>}
  </>;
}

export default function Page() {
  const { ready, user } = useAccount();
  const router = useRouter(), search = useSearch();
  const [data, setData] = useState<Overview | null>(null), [error, setError] = useState(""), [listVersion, setListVersion] = useState(0);
  const [renaming, setRenaming] = useState(false), [name, setName] = useState("");
  const tab: Tab = (["meals", "list"] as const).find(x => new URLSearchParams(search).get("tab") === x) ?? "people";

  const load = () => familyRequest<Overview>("").then(next => {
    if (!inFamily(next)) { const code = localStorage.getItem(PENDING_INVITE); if (code && !next.me.child) { router.replace("/family/join?code=" + encodeURIComponent(code)); return; } }
    setData(next);
  }).catch(e => setError(errorText(e)));
  useEffect(() => { if (user) void load(); }, [user]);   // eslint-disable-line react-hooks/exhaustive-deps

  if (ready && !user) return <main className="account-page family-page"><section className="account-card"><h1>{t("Family")}</h1><p>{t("Sign in to see your family.")}</p>
    <div className="account-actions"><Link className="account-primary" href="/login">{t("Sign in")}</Link><Link className="account-secondary" href="/family/code">{t("Sign in with a code from my parent")}</Link></div></section></main>;

  const family = inFamily(data) ? data : null;
  const setTab = (next: Tab) => router.replace(next === "people" ? "/family" : "/family?tab=" + next);
  const rename = async () => {
    try { setData(await familyRequest<InFamily>("", { name: name.trim() }, "PUT")); setRenaming(false); } catch (e) { setError(errorText(e)); }
  };
  const TABS: [Tab, string, typeof Users, number | null][] = [["people", msg("People"), Users, null], ["meals", msg("Meals"), CalendarDays, null],
    ["list", msg("Shopping"), ShoppingCart, family ? family.list_open : null]];

  return <main className="account-page family-page">
    <header className="account-title family-hero">
      <span className="family-hero-mark" aria-hidden="true"><Users size={26} /></span>
      {family && renaming ? <form className="family-inline-form" onSubmit={e => { e.preventDefault(); void rename(); }}>
        <label>{t("Family name")}<input value={name} maxLength={60} onChange={e => setName(e.target.value)} required autoFocus /></label>
        <button className="account-primary">{t("Save")}</button><button type="button" className="account-secondary" onClick={() => setRenaming(false)}>{t("Cancel")}</button></form>
        : <div className="family-title-row"><h1>{family ? family.family.name : t("Family")}</h1>{family?.family.owner && <button className="family-icon-button" aria-label={t("Rename the family")} onClick={() => { setName(family.family.name); setRenaming(true); }}><Pencil size={16} aria-hidden="true" /></button>}</div>}
      <p>{family ? (family.me.child ? t("Your family's meals and shopping list.") : t("Premium, meals and shopping for up to 5 people, with child profiles that stay safe."))
        : t("Up to 5 people on one plan, with a shared shopping list, the week's meals, and safe profiles for children.")}</p>
      {family && !family.me.child && <div className={`family-plan${family.plan.covered ? " family-plan-on" : ""}`}>
        <Gem size={16} aria-hidden="true" />
        <span>{family.plan.covered ? (family.plan.you_pay ? t("Your Family plan gives everyone here Premium.") : t("Everyone here has Premium, from {name}'s Family plan.", { name: family.plan.paid_by ?? "" }))
          : t("With the Family plan, everyone here gets Premium.")}</span>
        {!family.plan.covered && <Link href="/premium#family">{t("See the plan")}</Link>}
      </div>}
    </header>

    {error && <p className="account-error" role="alert">{error}</p>}
    {!data && !error && <div className="family-skeleton" aria-busy="true" aria-label={t("Loading…")}><span /><span /><span /></div>}
    {data && !family && <Start data={data as Extract<Overview, { family: null }>} onMade={next => { setData(next); setError(""); }} />}
    {family && <>
      <div className="social-tabs family-tabs" role="tablist" aria-label={t("Family")}>{TABS.map(([key, label, Icon, count]) =>
        <button key={key} role="tab" id={`family-tab-${key}`} aria-controls="family-panel" aria-selected={tab === key} onClick={() => setTab(key)}>
          <Icon size={17} aria-hidden="true" />{t(label)}{count ? <span className="family-count">{count}</span> : null}</button>)}</div>
      <section id="family-panel" role="tabpanel" aria-labelledby={`family-tab-${tab}`} className="family-panel" key={tab}>
        {tab === "people" && <FamilyPeople data={family} onChange={next => { setData(next); setError(""); }} onLeft={() => { setData(null); void load(); }} />}
        {tab === "meals" && <FamilyMeals data={family} onListChanged={() => setListVersion(v => v + 1)} />}
        {tab === "list" && <FamilyList data={family} version={listVersion} onCount={open => setData(d => inFamily(d) && d.list_open !== open ? { ...d, list_open: open } : d)} />}
      </section>
    </>}
  </main>;
}
