// Grocery ordering from the shopping list (Phase 6): each item opens a store's own search, already filled in. No account
// link, no partnership needed; partner (affiliate) codes can be added to these templates later and are then labelled.
import { msg } from "./i18n";
import type { ShoppingEntry } from "./smart-tools";

export type Store = { id: string; name: string; region: "in" | "world"; search: (query: string) => string };
const q = encodeURIComponent;
export const STORES: Store[] = [
  { id: "blinkit", name: "Blinkit", region: "in", search: s => `https://blinkit.com/s/?q=${q(s)}` },
  { id: "zepto", name: "Zepto", region: "in", search: s => `https://www.zeptonow.com/search?query=${q(s)}` },
  { id: "bigbasket", name: "BigBasket", region: "in", search: s => `https://www.bigbasket.com/ps/?q=${q(s)}` },
  { id: "instamart", name: "Swiggy Instamart", region: "in", search: s => `https://www.swiggy.com/instamart/search?query=${q(s)}` },
  { id: "amazon_in", name: "Amazon.in", region: "in", search: s => `https://www.amazon.in/s?k=${q(s)}` },
  { id: "instacart", name: "Instacart", region: "world", search: s => `https://www.instacart.com/store/s?k=${q(s)}` },
  { id: "amazon", name: "Amazon", region: "world", search: s => `https://www.amazon.com/s?k=${q(s)}` },
];
export const STORE_NOTE = msg("Opens the store's own app or website with the item searched. Prices and stock are the store's; TrackCal doesn't see your order.");

/** What is still to buy: unticked items with something left to buy, biggest first. */
export function toBuy(list: ShoppingEntry[]) {
  return list.filter(i => !i.checked && i.buy_g > 0).sort((a, b) => b.buy_g - a.buy_g);
}

/** Rounded to how food is sold: 50 g steps under 1 kg, then 0.25 kg steps. */
export function packSize(grams: number) {
  if (grams <= 0) return "";
  if (grams < 1000) return `${Math.max(50, Math.ceil(grams / 50) * 50)} g`;
  return `${Math.ceil(grams / 250) * 0.25} kg`;
}

/** The list as plain text for WhatsApp or a message: one line per item with its amount. */
export function listText(list: ShoppingEntry[], title: string) {
  return [title, ...toBuy(list).map(i => `• ${i.name} — ${packSize(i.buy_g)}`)].join("\n");
}
