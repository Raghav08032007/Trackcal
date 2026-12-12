// Phase 23: rings, streaks and the recap - the Today card (rings, streak, freezes, rest today), the rings page (goals, the
// streak calendar), the recap (month and year, private mood, the share card's choices) and the club league (join, table).
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { fireEvent, render, screen, waitFor, within } from "@testing-library/react";

let search = "";
const replace = vi.fn((href: string) => { search = href.includes("?") ? href.slice(href.indexOf("?")) : ""; });
vi.mock("@/lib/navigation", async importOriginal => ({ ...(await importOriginal<typeof import("@/lib/navigation")>()), useRouter: () => ({ push: vi.fn(), replace, back: vi.fn() }), useSearch: () => search, usePathname: () => "/rings" }));
vi.mock("@/components/account-session", async importOriginal => ({ ...(await importOriginal<typeof import("@/components/account-session")>()),
  useAccount: () => ({ ready: true, user: { id: "u1", name: "QA", email: "qa@example.com" } }), useWorkspaceScope: () => "account" }));
import RingsPage from "@/app/rings/page";
import RecapPage from "@/app/recap/page";
import { RingsCard } from "@/components/rings";
import { ClubLeague } from "@/components/club-league";
import { searchLocal } from "@/lib/search";
import type { DayRings, League, Overview, Recap } from "@/lib/rings";

type Call = [string, RequestInit | undefined];
const calls: Call[] = [];
const stub = (handler: (url: string, init?: RequestInit) => unknown, status = 200) => {
  const f = vi.fn(async (url: string, init?: RequestInit) => { calls.push([String(url), init]); return Response.json(handler(String(url), init), { status }); });
  vi.stubGlobal("fetch", f); return f;
};
const ring = (value: number, goal: number) => ({ value, goal, pct: Math.round(100 * value / goal), closed: value >= goal });
const day = (eat: number, move: number, mind: number): DayRings => { const r = { eat: ring(eat, 3), move: ring(move, 30), mind: ring(mind, 5) }; return { ...r, closed: [r.eat, r.move, r.mind].filter(x => x.closed).length }; };
const overview = (over: Partial<Overview> = {}): Overview => ({
  today: "2026-12-09", rings: day(2, 34, 6), goals: { eat: 3, move: 30, mind: 5 }, limits: { eat: [1, 6], move: [10, 180], mind: [1, 60] },
  week: Array.from({ length: 7 }, (_, i) => ({ day: `2026-12-0${i + 3}`, ...day(3, i * 6, 1) })), kcal_today: 1200,
  streak: { current: 9, best: 14, freezes: 1, next_freeze_in: 5, today_counts: true,
    history: [{ day: "2026-12-07", status: "counted", closed: 2 }, { day: "2026-12-08", status: "frozen", closed: 0 }, { day: "2026-12-09", status: "today", closed: 2 }] },
  rule: "A day counts when you close 2 of your 3 rings.", rest: { today: false, planned_weekday: false, weekdays: [], left: 2 }, leagues: [{ slug: "morning-runners", name: "Morning Runners" }], ...over,
});
const recap = (over: Partial<Recap> = {}): Recap => ({
  period: "month", start: "2026-11-01", end: "2026-11-30", today: "2026-12-09", first_year: 2026, days_logged: 24, days_in_period: 30,
  closed: { eat: 20, move: 15, mind: 9 }, perfect_days: 6, counted_days: 18, longest_streak: 11, meals: 82, kcal: 51000, workouts: 14, move_minutes: 960, km: 42.5,
  sports: { run: 42.5 }, mind_minutes: 130, checkins: 21, mood_average: 3.6, top_foods: [{ name: "poha", times: 9 }, { name: "dal", times: 7 }], best_weekday: 5, best_month: null,
  series: Array.from({ length: 30 }, (_, i) => ({ label: `2026-11-${String(i + 1).padStart(2, "0")}`, closed: i % 4, rings: { eat: i % 2 === 0, move: i % 3 === 0, mind: false } })),
  goals: { eat: 3, move: 30, mind: 5 }, ...over,
});

beforeEach(() => { search = ""; calls.length = 0; replace.mockClear(); });
afterEach(() => { vi.unstubAllGlobals(); vi.restoreAllMocks(); });

describe("the Today card", () => {
  it("shows the three rings, the streak with its freezes and the last 7 days", async () => {
    stub(() => overview());
    render(<RingsCard />);
    const card = await screen.findByRole("region", { name: "Your rings" });
    expect(within(card).getByRole("img", { name: "Eat: 2 of 3, Move: 34 of 30, Mind: 6 of 5" })).toBeTruthy();
    expect(within(card).getByText("Today counts for your streak.")).toBeTruthy();
    expect(within(card).getByRole("img", { name: "Freezes: 1 of 2" })).toBeTruthy();
    expect(within(card).getByText("Days to the next freeze: 5")).toBeTruthy();
    expect(within(card).getByRole("list", { name: "The last 7 days" }).querySelectorAll("li")).toHaveLength(7);
    expect(within(card).queryByRole("button", { name: /Rest today/ })).toBeNull();    // today already counts
  });
  it("offers rest today when today doesn't count yet, and saves it", async () => {
    let rested = false;
    stub((url, init) => { if (init?.method === "POST") rested = true; return overview({ rings: day(1, 5, 0), streak: { ...overview().streak, today_counts: false }, rest: { today: rested, planned_weekday: false, weekdays: [], left: rested ? 1 : 2 } }); });
    render(<RingsCard />);
    expect(await screen.findByText("Close 2 more to keep your streak.")).toBeTruthy();
    fireEvent.click(screen.getByRole("button", { name: /Rest today/ }));
    expect(await screen.findByText("Rest day")).toBeTruthy();
    const post = calls.find(([u, i]) => u === "/api/rings/rest" && i?.method === "POST")!;
    expect(JSON.parse(String(post[1]!.body))).toEqual({ rest: true });
  });
  it("stays away when the server can't be reached", async () => {
    stub(() => ({ error: "down" }), 503);
    const { container } = render(<RingsCard />);
    await waitFor(() => expect(calls.length).toBe(1));
    expect(container.innerHTML).toBe("");
  });
});

describe("the rings page", () => {
  it("changes the goals within their limits and saves them", async () => {
    stub((url, init) => init?.method === "PUT" ? overview({ goals: JSON.parse(String(init.body)) }) : overview());
    render(<RingsPage />);
    const goals = await screen.findByRole("region", { name: "Daily goals" });
    const save = within(goals).getByRole("button", { name: "Save goals" }) as HTMLButtonElement;
    expect(save.disabled).toBe(true);
    const move = within(goals).getByRole("group", { name: "Move" });
    fireEvent.click(within(move).getByRole("button", { name: "More" }));
    fireEvent.click(within(within(goals).getByRole("group", { name: "Eat" })).getByRole("button", { name: "Less" }));
    fireEvent.click(save);
    expect(await screen.findByText("Saved.")).toBeTruthy();
    const put = calls.find(([, i]) => i?.method === "PUT")!;
    expect(put[0]).toBe("/api/rings/settings");
    expect(JSON.parse(String(put[1]!.body))).toEqual({ eat: 2, move: 35, mind: 5 });
  });
  it("shows the streak calendar with what happened each day, and the leagues", async () => {
    stub(() => overview());
    render(<RingsPage />);
    const cal = await screen.findByRole("list", { name: "The last 5 weeks" });
    expect(within(cal).getByText(/8 December: Covered by a freeze/)).toBeTruthy();
    expect(within(cal).getByText(/9 December: Today, still going/)).toBeTruthy();
    expect(screen.getByRole("link", { name: "Morning Runners" }).getAttribute("href")).toBe("/c/morning-runners#league");
    expect(screen.getByRole("link", { name: /Your recap/ }).getAttribute("href")).toBe("/recap");
  });
});

describe("the recap", () => {
  it("tells the month in numbers, keeps mood private and leaves it out of the picture by default", async () => {
    stub(() => recap());
    render(<RecapPage />);
    expect(await screen.findByRole("heading", { name: "November 2026" })).toBeTruthy();
    expect(screen.getByText("44 rings closed over 30 days.")).toBeTruthy();
    expect(screen.getByText("Your most active day: Saturday.")).toBeTruthy();
    const mood = screen.getByText("average mood, out of 5").closest("li")!;
    expect(within(mood).getByText("Only you see this")).toBeTruthy();
    const share = screen.getByRole("region", { name: "Share your recap" });
    expect((within(share).getByRole("checkbox", { name: /Average mood/ }) as HTMLInputElement).checked).toBe(false);
    expect((within(share).getByRole("checkbox", { name: /Favourite foods/ }) as HTMLInputElement).checked).toBe(false);
    expect((within(share).getByRole("checkbox", { name: /Rings and streak/ }) as HTMLInputElement).checked).toBe(true);
    expect(screen.getByText("poha")).toBeTruthy();
    expect(calls[0][0]).toBe("/api/rings/recap?period=month");
  });
  it("switches to the year, with a bar for each month", async () => {
    search = "?period=year&at=2026";
    stub(() => recap({ period: "year", start: "2026-01-01", end: "2026-12-09", best_month: "2026-11", mood_average: null,
      series: Array.from({ length: 12 }, (_, i) => ({ label: `2026-${String(i + 1).padStart(2, "0")}`, closed: i * 3, perfect: 0, move: 100 })) }));
    render(<RecapPage />);
    expect(await screen.findByRole("heading", { name: "2026" })).toBeTruthy();
    expect(screen.getByText("Your best month was November 2026.")).toBeTruthy();
    expect(screen.getByText("November 2026: Rings closed: 30")).toBeTruthy();
    expect(screen.queryByText("average mood, out of 5")).toBeNull();
    fireEvent.click(screen.getByRole("button", { name: "Month" }));
    expect(replace).toHaveBeenCalledWith("/recap?period=month");
  });
  it("says so kindly when nothing was logged", async () => {
    stub(() => recap({ days_logged: 0, closed: { eat: 0, move: 0, mind: 0 }, top_foods: [], mood_average: null }));
    render(<RecapPage />);
    expect(await screen.findByText("Nothing logged in this period yet. Your recap fills in as you go.")).toBeTruthy();
    expect(screen.queryByRole("region", { name: "Share your recap" })).toBeNull();
  });
});

describe("the club league", () => {
  const league = (joined: boolean): League => ({ club: { slug: "morning-runners", name: "Morning Runners" }, joined, can_join: true, week: { start: "2026-12-07", end: "2026-12-13", days_left: 4 },
    table: joined ? [{ handle: "asha", display_name: "Asha", character_id: null, me: false, points: 640, closed: 7, perfect: 1, rank: 1 }, { handle: "me", display_name: "Me", character_id: null, me: true, points: 400, closed: 4, perfect: 0, rank: 2 }]
      : [{ handle: "asha", display_name: "Asha", character_id: null, me: false, points: 640, closed: 7, perfect: 1, rank: 1 }],
    last_week: [{ handle: "asha", display_name: "Asha", character_id: null, me: false, points: 1500, closed: 15, perfect: 3, rank: 1 }], rule: "Each ring gives up to 100 points a day." });
  it("joins, then shows the person's own row in the table", async () => {
    stub((url, init) => league(init?.method === "POST"));
    render(<ClubLeague slug="morning-runners" member />);
    expect(await screen.findByText("Days left this week: 4")).toBeTruthy();
    fireEvent.click(screen.getByRole("button", { name: "Join the league" }));
    expect(await screen.findByRole("button", { name: "Leave the league" })).toBeTruthy();
    const rows = screen.getAllByRole("row");
    expect(rows).toHaveLength(3);
    expect(rows[2].getAttribute("data-me")).toBe("true");
    expect(within(screen.getByRole("list", { name: "Last week's top three" })).getByText("Asha")).toBeTruthy();
    expect(JSON.parse(String(calls.find(([, i]) => i?.method === "POST")![1]!.body))).toEqual({ join: true });
  });
  it("is hidden when communities are off", async () => {
    stub(() => ({ error: "Not found" }), 404);
    const { container } = render(<ClubLeague slug="x-club" member={false} />);
    await waitFor(() => expect(calls.length).toBe(1));
    expect(container.innerHTML).toBe("");
  });
});

it("search finds the rings and the recap by everyday words", () => {
  expect(searchLocal("streak freeze")[0]?.href).toBe("/rings");
  expect(searchLocal("year in review").some(h => h.href === "/recap")).toBe(true);
});
