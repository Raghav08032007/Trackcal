// Phase 19: glucose next to meals - unit helpers, the page with readings and meals, a suggested time, the unit switch, and the empty state.
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { dayView, daysWithReadings, duration, inUnit, riseIn, type MealResponse, type Summary } from "@/lib/glucose";

vi.mock("@/lib/navigation", async importOriginal => ({ ...(await importOriginal<typeof import("@/lib/navigation")>()), useRouter: () => ({ push: vi.fn() }), usePathname: () => "/glucose" }));
vi.mock("@/components/account-session", async importOriginal => ({ ...(await importOriginal<typeof import("@/components/account-session")>()), useAccount: () => ({ ready: true, user: { id: "u1", name: "QA", email: "qa@example.com" } }) }));
import Page from "@/app/glucose/page";

const meal = (extra: Partial<MealResponse>): MealResponse => ({ meal_id: "m1", at: "2026-12-10T13:00", name: "Lunch", foods: ["Rice", "Dal"], carbs: 70, baseline: 95, peak: 160,
  rise: 65, peak_minutes: 50, back_minutes: 125, level: "spike", overlap: false, readings: 12, curve: [[-15, 95], [0, 96], [30, 140], [50, 160], [120, 100]], sure: true, suggest: null, ...extra });

const summary = (extra: Partial<Summary> = {}): Summary => ({
  range: { kind: "standard", low: 70, high: 140 }, stats: { readings: 6, average: 118, lowest: 92, highest: 160, sensor: true, lows: 0, very_lows: 0, days: 1, in_range: 84, below: 0, above: 16, variability: 18 },
  safety: "ok", meals: [meal({ suggest: "12:25" }), meal({ meal_id: "m2", at: "2026-12-10T08:00", name: "Breakfast", foods: ["Oats"], rise: 18, peak: 112, level: "steady" })],
  foods: { spike: [{ food: "Rice", meals: 3, rise: 62, without: 21, sure: true }], steady: [{ food: "Oats", meals: 2, rise: 18, without: null, sure: false }] },
  unlogged: [{ at: "2026-12-10T17:30", rise: 34 }], days: 14, timezone: "Asia/Kolkata",
  readings: [["2026-12-10T07:45", 94], ["2026-12-10T08:30", 110], ["2026-12-10T12:45", 96], ["2026-12-10T13:50", 160], ["2026-12-09T22:00", 100], ["2026-12-10T15:00", 101]],
  sources: [{ source: "LibreView", readings: 6 }], typed: [], total: 6, ...extra });

describe("helpers", () => {
  it("shows mg/dL whole and mmol/L to one decimal", () => {
    expect(inUnit(99.4, "mg/dL")).toBe("99");
    expect(inUnit(180, "mmol/L")).toBe("10.0");
    expect(riseIn(36, "mmol/L")).toBe("2.0");
  });
  it("lists days newest first and splits one day for the chart", () => {
    const s = summary();
    expect(daysWithReadings(s)).toEqual(["2026-12-10", "2026-12-09"]);
    const v = dayView(s, "2026-12-10");
    expect(v.points.map(p => p.minute)).toEqual([465, 510, 765, 830, 900]);
    expect(v.meals.map(m => m.minute)).toEqual([780, 480]);
  });
  it("splits minutes into hours and minutes", () => { expect(duration(125)).toEqual({ h: 2, m: 5 }); });
});

describe("page", () => {
  let fetcher: ReturnType<typeof vi.fn<(url: string, init?: RequestInit) => Promise<Response>>>;
  beforeEach(() => { localStorage.clear(); });
  afterEach(() => { vi.unstubAllGlobals(); });

  it("shows meals with their rise, the foods, and moves a meal to the suggested time", async () => {
    fetcher = vi.fn(async (url: string) => Response.json(String(url).includes("/time") ? { ok: true } : summary()));
    vi.stubGlobal("fetch", fetcher);
    render(<Page />);
    expect(await screen.findByRole("heading", { name: "Your meals" })).toBeTruthy();
    expect(screen.getByText("+65")).toBeTruthy();
    expect(screen.getByRole("link", { name: "Rice" }).getAttribute("href")).toBe("/food-library?q=Rice");
    expect(screen.getByText(/around 17:30: up 34 mg\/dL/)).toBeTruthy();
    expect(screen.getByText("84%")).toBeTruthy();
    fireEvent.click(screen.getByRole("button", { name: "Set to 12:25" }));
    await waitFor(() => expect(fetcher.mock.calls.some(([u]) => String(u).endsWith("/api/glucose/meals/m1/time"))).toBe(true));
    const call = fetcher.mock.calls.find(([u]) => String(u).endsWith("/time"))!;
    expect(JSON.parse(String(call[1]!.body))).toEqual({ time: "12:25" });
    expect(await screen.findByText("Lunch now starts at 12:25.")).toBeTruthy();
  });

  it("switches to mmol/L and remembers it; filters spikes", async () => {
    vi.stubGlobal("fetch", vi.fn(async () => Response.json(summary())));
    render(<Page />);
    await screen.findByRole("heading", { name: "Your meals" });
    fireEvent.click(screen.getByRole("button", { name: "mmol/L" }));
    expect(screen.getByText("+3.6")).toBeTruthy();
    expect(localStorage.getItem("trackcal:glucose:unit")).toBe("mmol/L");
    fireEvent.click(screen.getByRole("button", { name: "Spikes" }));
    expect(screen.queryByRole("heading", { name: "Breakfast" })).toBeNull();
    expect(screen.getByRole("heading", { name: "Lunch" })).toBeTruthy();
  });

  it("offers the ways to add readings when there are none", async () => {
    vi.stubGlobal("fetch", vi.fn(async () => Response.json(summary({ total: 0, readings: [], meals: [], sources: [], unlogged: [], stats: { readings: 0 } }))));
    render(<Page />);
    expect(await screen.findByRole("heading", { name: "Add your glucose" })).toBeTruthy();
    expect(screen.getByRole("link", { name: /Health Connect/ }).getAttribute("href")).toBe("/health-connect");
    expect(screen.getByText("Import a sensor export")).toBeTruthy();
    expect(screen.queryByRole("heading", { name: "Your meals" })).toBeNull();
  });

  it("shows the urgent low message first", async () => {
    vi.stubGlobal("fetch", vi.fn(async () => Response.json(summary({ safety: "urgent" }))));
    render(<Page />);
    expect(await screen.findByText(/serious low/)).toBeTruthy();
  });
});
