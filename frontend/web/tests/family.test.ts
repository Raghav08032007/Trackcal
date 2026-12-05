// Families (Phase 17): turning typed ingredients into list items, the shared list as a message, moving between weeks,
// and which pages a child profile never sees.
import { describe, expect, it } from "vitest";
import { familyListText, ingredientsText, parseIngredients, shiftWeek, type Item } from "@/lib/family";
import { adultOnly } from "@/lib/sections";

describe("family helpers", () => {
  it("keeps an amount typed at the end of an ingredient", () => {
    expect(parseIngredients("rajma 250 g, rice 2 cups, onions 2\ncoriander")).toEqual([
      { name: "rajma", amount: "250 g" }, { name: "rice", amount: "2 cups" }, { name: "onions", amount: "2" }, { name: "coriander", amount: "" }]);
    expect(ingredientsText(parseIngredients("dal 500 g, salt"))).toBe("dal 500 g, salt");
    expect(parseIngredients(" , ,")).toEqual([]);
    expect(parseIngredients(Array.from({ length: 40 }, (_, i) => "item" + i).join(","))).toHaveLength(25);
  });
  it("shares only what is still to buy", () => {
    const items: Item[] = [{ id: "1", name: "Milk", amount: "2 L", checked: false, added_by: "A", checked_by: null, at: "" },
      { id: "2", name: "Rice", amount: "", checked: true, added_by: "A", checked_by: "B", at: "" }];
    expect(familyListText(items, "Home: shopping list")).toBe("Home: shopping list\n• Milk — 2 L");
  });
  it("moves a week at a time across months", () => {
    expect(shiftWeek("2026-11-30", 1)).toBe("2026-12-07");
    expect(shiftWeek("2026-12-07", -1)).toBe("2026-11-30");
  });
  it("closes the adult areas to child profiles but not their own pages", () => {
    for (const path of ["/feed", "/communities", "/events/abc", "/challenges", "/experts", "/experts/sessions", "/expert"]) expect(adultOnly(path)).toBe(true);
    for (const path of ["/", "/family", "/play", "/nutrition", "/expertise"]) expect(adultOnly(path)).toBe(false);
  });
});
