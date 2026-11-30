import { render, screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
vi.mock("../src/components/account-session", () => ({ useAccount: () => ({ ready: true, user: { id: "member", email_verified: true } }), useWorkspaceScope: () => "member" }));
import { resetDays } from "../src/lib/days";
import { HabitsPage } from "../src/components/habits-page";
import { LESSONS, courseScore, doneToday, nextLesson, yourData, type Insights } from "../src/lib/habit-course";
import { PHASES, eatingFrom, phaseAt } from "../src/lib/fasting-phases";

const data: Insights = { today: "2026-11-29", days_logged: 5, meals: 18, meal_share: { breakfast: 20, lunch: 30, dinner: 45, snack: 5 }, biggest_meal: "dinner", biggest_share: 45,
  snacks: 3, late_meals: 4, sleep_nights: 5, sleep_avg_h: 6.4, protein_avg_g: 52, protein_target_g: 80, water_today_ml: 750, water_goal_ml: 2800, water_expected_ml: 1400, weight_known: true };

describe("the week-1 course", () => {
  it("has seven lessons, each with three cards and a valid answer", () => {
    expect(LESSONS).toHaveLength(7);
    for (const l of LESSONS) { expect(l.cards).toHaveLength(3); expect(l.options[l.answer]).toBeTruthy(); expect(new Set(LESSONS.map(x => x.id)).size).toBe(7); }
  });
  it("opens lessons in order, suggests one a day and scores progress out of 100", () => {
    expect(nextLesson({})).toBe(0);
    const two = { portions: { done: "2026-11-28", right: true }, hunger: { done: "2026-11-29", right: false } };
    expect(nextLesson(two)).toBe(2); expect(doneToday(two, "2026-11-29")).toBe(true); expect(doneToday(two, "2026-11-30")).toBe(false);
    expect(courseScore(two)).toBe(29);
    expect(nextLesson(Object.fromEntries(LESSONS.map(l => [l.id, { done: "2026-11-29", right: true }])))).toBe(7);
  });
  it("quotes your own week in each lesson, and says what to log when there is nothing yet", () => {
    expect(yourData("portions", data)).toBe("In the last 7 days, dinner gave you 45% of your calories.");
    expect(yourData("stress", data)).toBe("4 of your 18 meals in the last 7 days were after 9 pm.");
    expect(yourData("sleep", data)).toBe("You slept 6.4 hours on average over the 5 nights you logged.");
    expect(yourData("protein", data)).toBe("You averaged 52 g of protein a day; your target is 80 g.");
    expect(yourData("water", data)).toBe("Today you've had 750 of your 2,800 ml water goal.");
    const empty = { ...data, meals: 0, biggest_meal: null, biggest_share: null, sleep_avg_h: null, protein_avg_g: null };
    expect(yourData("portions", empty)).toMatch(/^Log a few meals/); expect(yourData("sleep", empty)).toMatch(/^Log your sleep/);
  });
});

describe("fasting phases", () => {
  it("names the stage for the hours fasted", () => {
    expect(phaseAt(0).title).toBe("Digesting"); expect(phaseAt(5).title).toBe("Settling");
    expect(phaseAt(13.5).title).toBe("Switching to fat"); expect(phaseAt(20).title).toBe("Burning more fat");
    expect(PHASES.map(p => p.from)).toEqual([0, 4, 12, 16]);
  });
  it("works out when eating can start again", () => {
    expect(eatingFrom(Date.UTC(2026, 10, 29, 20), 16).toISOString()).toBe("2026-11-30T12:00:00.000Z");
  });
});

describe("the habits page", () => {
  let posted: Record<string, unknown>[] = [], water = 750;
  beforeEach(() => {
    posted = []; water = 750; localStorage.clear(); resetDays();
    vi.stubGlobal("fetch", vi.fn(async (url: string, options?: RequestInit) => {
      const day = () => Response.json({ day: "2026-11-29", water_ml: water, water_goal_ml: 2800, water_goal_set: false, water_goal_basis: "weight", steps: 0, active_minutes: 0,
        activity: "", burn_kcal: 0, route_kcal: 0, burned_total: 0, weight_kg: null, sleep_hours: null, sleep_quality: null, energy: null, sore: null, saved: true });
      if (url === "/api/personalization/days/2026-11-29") {
        if (options?.method === "POST") { const b = JSON.parse(options.body as string); posted.push(b); water += b.add?.water_ml ?? 0; }
        return day();
      }
      return Response.json({ ...data, water_today_ml: water });
    }));
  });
  afterEach(() => vi.unstubAllGlobals());

  it("adds a glass of water in one tap and can undo it", async () => {
    render(<HabitsPage />);
    expect(await screen.findByText("750 of 2,800 ml")).toBeTruthy();
    await userEvent.click(screen.getByRole("button", { name: "+ Glass (250 ml)" }));
    await waitFor(() => expect(screen.getByText("1,000 of 2,800 ml")).toBeTruthy());
    await waitFor(() => expect(posted[0]).toEqual({ add: { water_ml: 250 } }));   // the same day record the Today card uses
    await userEvent.click(screen.getByRole("button", { name: "Undo" }));
    expect(await screen.findByText("Removed.")).toBeTruthy();
    await waitFor(() => expect(screen.getByText("750 of 2,800 ml")).toBeTruthy());
  });

  it("walks through day 1: cards, a quiz that must be right, your data, then done", async () => {
    render(<HabitsPage />);
    const day1 = await screen.findByRole("button", { name: "Day 1: Portions with your hand" });
    expect((screen.getByRole("button", { name: "Day 2: Hunger or habit?" }) as HTMLButtonElement).disabled).toBe(true);
    await userEvent.click(day1);
    for (let i = 0; i < 2; i++) await userEvent.click(screen.getByRole("button", { name: "Next" }));
    await userEvent.click(screen.getByRole("button", { name: "Quick question" }));
    const options = within(screen.getByRole("group", { name: "Which is about one portion of cooked rice?" }));
    await userEvent.click(options.getByRole("button", { name: "A full plate" }));
    expect(screen.getByRole("status").textContent).toContain("Not quite");
    expect((screen.getByRole("button", { name: "Next" }) as HTMLButtonElement).disabled).toBe(true);
    await userEvent.click(options.getByRole("button", { name: "A cupped hand" }));
    await userEvent.click(screen.getByRole("button", { name: "Next" }));
    expect(screen.getByText("In the last 7 days, dinner gave you 45% of your calories.")).toBeTruthy();
    await userEvent.click(screen.getByRole("button", { name: "Done" }));
    expect(await screen.findByText("1 of 7 lessons")).toBeTruthy();
    expect((screen.getByRole("button", { name: "Day 2: Hunger or habit?" }) as HTMLButtonElement).disabled).toBe(false);
    expect(JSON.parse(localStorage.getItem("trackcal:account:member:trackcal:habit-course")!)).toEqual({ portions: { done: "2026-11-29", right: false } });
  });
});
