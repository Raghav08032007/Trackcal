import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, describe, expect, it, vi } from "vitest";
vi.mock("../src/components/account-session", () => ({ useAccount: () => ({ ready: true, user: { id: "member", email_verified: true } }), useWorkspaceScope: () => "member" }));
import { SleepPage } from "../src/components/sleep-page";
import { alarmPlan, hoursBetween, restless, shouldRing, type Readiness } from "../src/lib/sleep";

const H = 3600000, M = 60000;
describe("smart alarm", () => {
  it("aims for the last sleep-cycle end inside the wake-up window", () => {
    const bed = Date.UTC(2026, 10, 29, 23, 0), wakeBy = Date.UTC(2026, 10, 30, 7, 0);
    const plan = alarmPlan(bed, wakeBy, 30);        // asleep 23:15, cycles end 00:45 ... 06:45
    expect(new Date(plan.target).toISOString()).toBe("2026-11-30T06:45:00.000Z");
    expect(alarmPlan(bed, wakeBy, 10).cycleEnd).toBeNull();   // 06:50-07:00 holds no cycle end: ring at 07:00
  });
  it("rings on movement inside the window, at the cycle end, and always by the wake-by time", () => {
    const plan = { opens: 6.5 * H, wakeBy: 7 * H, target: 6.75 * H, cycleEnd: 6.75 * H };
    expect(shouldRing(plan, 6.4 * H, true)).toBe(false);
    expect(shouldRing(plan, 6.6 * H, true)).toBe(true);
    expect(shouldRing(plan, 6.6 * H, false)).toBe(false);
    expect(shouldRing(plan, 6.75 * H, false)).toBe(true);
    expect(shouldRing(plan, 7 * H, false)).toBe(true);
  });
  it("counts movement as three strong samples in the last minute", () => {
    const now = 10 * M, s = (ago: number, strength: number) => ({ at: now - ago, strength });
    expect(restless([s(5000, 1), s(20000, .9), s(50000, .7)], now)).toBe(true);
    expect(restless([s(5000, 1), s(20000, .2), s(90000, 2)], now)).toBe(false);
  });
  it("works out hours across midnight", () => { expect(hoursBetween("23:30", "06:45")).toBe(7.25); });
});

const base: Readiness = { today: "2026-11-29", sleep: null, report: null, heart: null, load_ratio: null, muscles: 100, readiness: null, notes: [], good_night: 70,
  night: { bed_time: null, wake_time: null, awakenings: null, sleep_quality: null, sleep_hours: null, resting_hr: null, sore: null, energy: null }, nights: [] };
const scored: Readiness = { ...base,
  sleep: { score: 82, hours: 7.5, bedtime_shift_min: 10, target: [7, 9], parts: { duration: { points: 50, max: 50, percent: 100 }, restfulness: { points: 21, max: 30, percent: 70 }, consistency: { points: 20, max: 20, percent: 100 } } },
  report: { score: 82, label: "Good", hours: 7.5, week_avg_hours: 7, vs_week_min: 30, tip_key: "restfulness", tip: "Woken in the night? Keep the room dark and cool.", short_by_min: 0 },
  heart: { today: 66, normal: 59, diff: 7, score: 44 }, readiness: { score: 55, label: "Go easy", advice: "Pick an easy session today.", parts: { sleep: 82, heart: 44, body: 100 }, missing: ["load"] },
  notes: ["Your resting heart rate is 7 beats above your normal."], nights: [{ day: "2026-11-28", hours: 7, score: 75 }, { day: "2026-11-29", hours: 7.5, score: 82 }] };
const training = () => Response.json({ sessions: [], has_more: false, current: null, templates: [], plan: null, insights: { completed: 0, recorded_minutes: 0, note: "" } });

describe("the sleep page", () => {
  afterEach(() => vi.unstubAllGlobals());
  it("asks for last night first, then saves it with the hours worked out", async () => {
    let saved: Record<string, unknown> | null = null;
    vi.stubGlobal("fetch", vi.fn(async (url: string, options?: RequestInit) => {
      if (url.startsWith("/api/wellness/training")) return training();
      if (url === "/api/personalization/days/2026-11-29") { saved = JSON.parse(options!.body as string).set; return Response.json({ awarded_xp: 10 }); }
      return Response.json(saved ? scored : base);
    }));
    render(<SleepPage />);
    expect(await screen.findByText("Last night")).toBeTruthy();
    expect(screen.getByText("Log last night's sleep or this morning's resting heart rate to see how ready you are.")).toBeTruthy();
    await userEvent.click(screen.getByRole("button", { name: "One more" }));
    await userEvent.click(screen.getByRole("button", { name: "Rested" }));
    await userEvent.type(screen.getByLabelText("Resting heart rate on waking (optional)"), "58");
    await userEvent.click(screen.getByRole("button", { name: "Save last night" }));
    await waitFor(() => expect(saved).toEqual({ bed_time: "23:00", wake_time: "07:00", sleep_hours: 8, awakenings: 1, sleep_quality: "good", resting_hr: 58 }));
    expect(await screen.findByText("Your morning report")).toBeTruthy();
  });
  it("shows the morning report, readiness with its parts and warnings, and the last nights", async () => {
    vi.stubGlobal("fetch", vi.fn(async (url: string) => url.startsWith("/api/wellness/training") ? training() : Response.json(scored)));
    render(<SleepPage />);
    expect(await screen.findByRole("img", { name: "Sleep score: 82 out of 100" })).toBeTruthy();
    expect(screen.getByRole("img", { name: "Readiness: 55 out of 100" })).toBeTruthy();
    expect(screen.getByText("Go easy")).toBeTruthy();
    expect(screen.getByRole("note").textContent).toContain("7 beats above");
    expect(screen.getByText("A good night: +10 XP for your character.")).toBeTruthy();
    expect(screen.getByText(/Not counted yet: Training load/)).toBeTruthy();
    expect(screen.getByRole("list", { name: "Sleep score by night" }).children).toHaveLength(2);
  });
});
