import { describe, expect, it } from "vitest";
import { STORES, listText, packSize, toBuy } from "@/lib/grocery";

const list = [{ name: "Paneer", needed_g: 400, available_g: 0, buy_g: 400, checked: false },
  { name: "Rice", needed_g: 1200, available_g: 0, buy_g: 1200, checked: false },
  { name: "Salt", needed_g: 10, available_g: 500, buy_g: 0, checked: false },
  { name: "Spinach", needed_g: 250, available_g: 0, buy_g: 250, checked: true }];

describe("ordering what's left", () => {
  it("lists only unticked items with something to buy, biggest first", () => {
    expect(toBuy(list).map(i => i.name)).toEqual(["Rice", "Paneer"]);
  });
  it("rounds amounts the way food is sold", () => {
    expect([packSize(30), packSize(400), packSize(1200), packSize(2600)]).toEqual(["50 g", "400 g", "1.25 kg", "2.75 kg"]);
  });
  it("opens each store's search with the item filled in", () => {
    expect(STORES.find(s => s.id === "blinkit")!.search("paneer tikka")).toBe("https://blinkit.com/s/?q=paneer%20tikka");
    expect(STORES.every(s => s.search("dal").startsWith("https://"))).toBe(true);
  });
  it("shares a plain list for WhatsApp", () => {
    expect(listText(list, "Shopping list")).toBe("Shopping list\n• Rice — 1.25 kg\n• Paneer — 400 g");
  });
});
