// Family, shopping (Phase 17): one list for the whole family. Anyone adds and ticks; it refreshes while open, so what
// someone ticks in the shop shows up at home. Open items can be searched in a store or sent on WhatsApp.
import { t } from "@/lib/i18n";
import { useEffect, useRef, useState } from "react";
import { Check, ExternalLink, Plus, Share2, Trash2 } from "lucide-react";
import { useLocalState } from "@/lib/use-local-state";
import { STORES, STORE_NOTE } from "@/lib/grocery";
import { familyListText, familyRequest, type InFamily, type Item } from "@/lib/family";

const REFRESH_MS = 20000;
const errorText = (e: unknown) => e instanceof Error ? e.message : t("That didn't work. Please try again.");

export function FamilyList({ data, version, onCount }: { data: InFamily; version: number; onCount: (open: number) => void }) {
  const adult = !data.me.child, me = data.members.find(m => m.you)?.name ?? "";
  const [items, setItems] = useState<Item[] | null>(null), [name, setName] = useState(""), [amount, setAmount] = useState("");
  const [busy, setBusy] = useState(false), [error, setError] = useState(""), [shared, setShared] = useState("");
  const [storeId, setStore] = useLocalState("trackcal:grocery-store", "blinkit");
  const store = STORES.find(s => s.id === storeId) ?? STORES[0];
  const input = useRef<HTMLInputElement>(null);
  const show = (list: Item[]) => { setItems(list); onCount(list.filter(i => !i.checked).length); };

  useEffect(() => {
    let live = true;
    const load = () => { if (document.visibilityState === "visible") familyRequest<{ items: Item[] }>("list").then(r => { if (live) show(r.items); }).catch(e => { if (live) setError(errorText(e)); }); };
    load();
    const timer = window.setInterval(load, REFRESH_MS);
    document.addEventListener("visibilitychange", load);
    return () => { live = false; window.clearInterval(timer); document.removeEventListener("visibilitychange", load); };
  }, [version]);   // eslint-disable-line react-hooks/exhaustive-deps

  async function act(work: () => Promise<{ items: Item[] }>, after?: () => void) {
    if (busy) return; setBusy(true); setError("");
    try { show((await work()).items); after?.(); } catch (e) { setError(errorText(e)); } finally { setBusy(false); }
  }
  // Ticking feels instant: the box changes at once and goes back only if the server says no.
  const tick = (item: Item) => {
    setItems(list => list && list.map(i => i.id === item.id ? { ...i, checked: !i.checked, checked_by: !i.checked ? me : null } : i));
    familyRequest<{ items: Item[] }>(`list/${item.id}`, { checked: !item.checked }, "PUT").then(r => show(r.items))
      .catch(e => { setError(errorText(e)); setItems(list => list && list.map(i => i.id === item.id ? item : i)); });
  };
  const add = () => act(() => familyRequest<{ items: Item[] }>("list", { name: name.trim(), amount: amount.trim() }), () => { setName(""); setAmount(""); input.current?.focus(); });
  const share = async () => {
    const text = familyListText(items ?? [], t("{family}: shopping list", { family: data.family.name }));
    try {
      if (navigator.share) { await navigator.share({ text }); return; }
      await navigator.clipboard.writeText(text); setShared(t("List copied. Paste it into WhatsApp or a message."));
    } catch { setShared(""); }
  };

  const open = (items ?? []).filter(i => !i.checked), done = (items ?? []).filter(i => i.checked);
  const row = (item: Item) => <li key={item.id} className={`family-item${item.checked ? " family-item-done" : ""}`}>
    <label className="family-tick"><input type="checkbox" checked={item.checked} onChange={() => tick(item)} />
      <span className="family-tick-box" aria-hidden="true"><Check size={16} strokeWidth={3} /></span>
      <span className="family-item-text"><strong>{item.name}</strong>{item.amount && <span className="family-amount">{item.amount}</span>}
        <small>{item.checked && item.checked_by ? t("Got by {name}", { name: item.checked_by }) : item.added_by ? t("Added by {name}", { name: item.added_by }) : ""}</small></span></label>
    {!item.checked && <a className="family-icon-button" href={store.search(item.name)} target="_blank" rel="noopener noreferrer" aria-label={t("Find {item} on {store}", { item: item.name, store: store.name })}><ExternalLink size={16} aria-hidden="true" /></a>}
    {(adult || item.added_by === me) && <button className="family-icon-button" disabled={busy} aria-label={t("Remove {item}", { item: item.name })}
      onClick={() => void act(() => familyRequest<{ items: Item[] }>(`list/${item.id}`, undefined, "DELETE"))}><Trash2 size={16} aria-hidden="true" /></button>}
  </li>;

  return <div className="family-list">
    <form className="account-card family-add" onSubmit={e => { e.preventDefault(); if (name.trim()) void add(); }}>
      <label className="family-add-name">{t("Add to the list")}<input ref={input} value={name} maxLength={80} placeholder={t("e.g. Milk")} onChange={e => setName(e.target.value)} enterKeyHint="done" /></label>
      <label className="family-add-amount">{t("How much")}<input value={amount} maxLength={30} placeholder={t("e.g. 2 L")} onChange={e => setAmount(e.target.value)} /></label>
      <button className="account-primary" disabled={busy || !name.trim()} aria-label={t("Add")}><Plus size={18} aria-hidden="true" /><span>{t("Add")}</span></button>
    </form>
    {error && <p className="account-error" role="alert">{error}</p>}
    {items === null ? <div className="family-skeleton" aria-busy="true" aria-label={t("Loading…")}><span /><span /><span /></div>
      : <section className="account-card family-items">
        <h2>{open.length ? t("{count} things to buy", { count: open.length }) : t("All done. Nothing left to buy.")}</h2>
        {open.length > 0 && <ul>{open.map(row)}</ul>}
        {done.length > 0 && <details className="family-done" open={open.length === 0}><summary>{t("Got ({n})", { n: done.length })}</summary><ul>{done.map(row)}</ul>
          {adult && <button className="family-text-button" disabled={busy} onClick={() => void act(() => familyRequest<{ items: Item[] }>("list/clear", {}))}>{t("Clear ticked items")}</button>}</details>}
        {open.length > 0 && <div className="family-list-tools">
          <label>{t("Store")}<select value={store.id} onChange={e => setStore(e.target.value)}>
            <optgroup label={t("India")}>{STORES.filter(s => s.region === "in").map(s => <option key={s.id} value={s.id}>{s.name}</option>)}</optgroup>
            <optgroup label={t("Other countries")}>{STORES.filter(s => s.region === "world").map(s => <option key={s.id} value={s.id}>{s.name}</option>)}</optgroup></select></label>
          <button type="button" className="account-secondary" onClick={() => void share()}><Share2 size={16} aria-hidden="true" />{t("Share list")}</button>
        </div>}
        {shared && <p role="status">{shared}</p>}
        <p className="account-fine">{t("Everyone in {family} sees this list. It refreshes by itself while it's open.", { family: data.family.name })} {t(STORE_NOTE)}</p>
      </section>}
  </div>;
}
