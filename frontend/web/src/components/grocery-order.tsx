// "Order what's left": each item still to buy opens the chosen store's search in one tap, or the whole list goes to
// WhatsApp or family through the phone's share sheet (Phase 6).
import { t } from "@/lib/i18n";
import { useState } from "react";
import { ExternalLink, Share2, Users } from "lucide-react";
import Link from "@/lib/navigation";
import { useAccount } from "@/components/account-session";
import { familyRequest } from "@/lib/family";
import { useLocalState } from "@/lib/use-local-state";
import { STORES, STORE_NOTE, listText, packSize, toBuy } from "@/lib/grocery";
import type { ShoppingEntry } from "@/lib/smart-tools";

export function GroceryOrder({ list }: { list: ShoppingEntry[] }) {
  const [storeId, setStore] = useLocalState("trackcal:grocery-store", "blinkit"), [shared, setShared] = useState("");
  const { user } = useAccount(), [sending, setSending] = useState(false), [sent, setSent] = useState("");
  const store = STORES.find(s => s.id === storeId) ?? STORES[0], items = toBuy(list);
  if (!items.length) return null;
  const share = async () => {
    const text = listText(list, t("Shopping list"));
    try {
      if (navigator.share) { await navigator.share({ text }); setShared(""); return; }
      await navigator.clipboard.writeText(text); setShared(t("List copied. Paste it into WhatsApp or a message."));
    } catch { setShared(""); }   // the person closed the share sheet
  };
  // Everything still to buy goes onto the family's shared list; things already on it are merged, not repeated.
  const toFamily = async () => {
    setSending(true); setSent("");
    try {
      const r = await familyRequest<{ added: number }>("list/bulk", { items: items.slice(0, 60).map(i => ({ name: i.name, amount: packSize(i.buy_g) })) });
      setSent(r.added ? t("{count} things added to the family list.", { count: r.added }) : t("Everything is already on the family list."));
    } catch (e) { setSent(e instanceof Error ? e.message : t("That didn't work. Please try again.")); } finally { setSending(false); }
  };
  return <section className="account-card grocery-order"><h2>{t("Order what's left")}</h2>
    <label>{t("Store")}<select value={store.id} onChange={e => setStore(e.target.value)}>
      <optgroup label={t("India")}>{STORES.filter(s => s.region === "in").map(s => <option key={s.id} value={s.id}>{s.name}</option>)}</optgroup>
      <optgroup label={t("Other countries")}>{STORES.filter(s => s.region === "world").map(s => <option key={s.id} value={s.id}>{s.name}</option>)}</optgroup></select></label>
    <ul className="grocery-items">{items.map(item => <li key={item.name}>
      <span><strong>{item.name}</strong> <small>{packSize(item.buy_g)}</small></span>
      <a href={store.search(item.name)} target="_blank" rel="noopener noreferrer" aria-label={t("Find {item} on {store}", { item: item.name, store: store.name })}>
        {t("Find")} <ExternalLink size={14} aria-hidden="true" /></a></li>)}</ul>
    <div className="account-actions"><button type="button" className="account-secondary" onClick={() => void share()}><Share2 size={16} aria-hidden="true" /> {t("Share list")}</button>
      {user && <button type="button" className="account-secondary" disabled={sending} onClick={() => void toFamily()}><Users size={16} aria-hidden="true" /> {t("Send to family list")}</button>}</div>
    {shared && <p role="status">{shared}</p>}
    {sent && <p role="status">{sent} <Link href="/family?tab=list">{t("Open the family list")}</Link></p>}
    <p className="account-fine">{t(STORE_NOTE)}</p>
  </section>;
}
