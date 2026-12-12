// Phase 22: calm mind - the 30-day bars and average, course timing, the check-in, the trend words, helplines, courses in
// order, the companion (history, mood, suggestions, helplines, children), sounds without Web Audio, and the Today card.
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { fireEvent, render, screen, waitFor, within } from "@testing-library/react";

let search = "";
const replace = vi.fn((href: string) => { search = href.includes("?") ? href.slice(href.indexOf("?")) : ""; });
vi.mock("@/lib/navigation", async importOriginal => ({ ...(await importOriginal<typeof import("@/lib/navigation")>()), useRouter: () => ({ push: vi.fn(), replace, back: vi.fn() }), useSearch: () => search, usePathname: () => "/mind" }));
vi.mock("@/components/account-session", async importOriginal => ({ ...(await importOriginal<typeof import("@/components/account-session")>()), useAccount: () => ({ ready: true, user: { id: "u1", name: "QA", email: "qa@example.com" } }) }));
import MindPage from "@/app/mind/page";
import { MindCard } from "@/components/mind-card";
import { lastDays, rolling, type Overview } from "@/lib/mind";
import { COURSE_BY_ID, lineTimes } from "@/lib/mind-content";
import { Soundscape, soundAvailable } from "@/lib/soundscape";
import { pageEntries } from "@/lib/search";

type Call = [string, RequestInit | undefined];
const calls: Call[] = [];
const stub = (handler: (url: string, init?: RequestInit) => unknown) => {
  const f = vi.fn(async (url: string, init?: RequestInit) => { calls.push([String(url), init]); return Response.json(handler(String(url), init)); });
  vi.stubGlobal("fetch", f); return f;
};
const body = (i: number) => JSON.parse(String(calls[i][1]!.body));
const overview = (over: Partial<Overview> = {}): Overview => ({
  today: "2026-12-12", checkin: null, minor: false,
  days: [{ day: "2026-12-08", mood: 2, feelings: [] }, { day: "2026-12-10", mood: 3, feelings: [] }, { day: "2026-12-11", mood: 4, feelings: ["calm"] }],
  trend: { average_7: 3, average_prev_7: null, count_7: 3, direction: null, best_weekday: null, by_weekday: {}, feelings: ["calm"], sleep: null, streak: 1, low: false },
  courses: { "calm-basics": [], "sleep-better": [], "stress-less": [] }, course_today: [], minutes_week: { course: 0, story: 0, sleep: 0, focus: 0, breathe: 0 }, recent: [],
  low_notice: null, ...over,
});

beforeEach(() => { search = ""; calls.length = 0; replace.mockClear(); });
afterEach(() => { vi.unstubAllGlobals(); vi.restoreAllMocks(); });

describe("trend helpers and course timing", () => {
  it("fills 30 days with gaps and draws the average only once 3 of 7 days have a check-in", () => {
    const pts = lastDays(overview().days, "2026-12-12", 30);
    expect(pts).toHaveLength(30);
    expect(pts[0].day).toBe("2026-11-13"); expect(pts.at(-1)).toEqual({ day: "2026-12-12", mood: null });
    expect(pts.find(p => p.day === "2026-12-11")!.mood).toBe(4);
    const avg = rolling(pts);
    expect(avg.slice(0, 26).every(v => v === null)).toBe(true);
    expect(avg[28]).toBe(3);                                        // 8th, 10th and 11th
  });
  it("speaks the first line at once and spreads the rest, ending a minute before the close", () => {
    const day = COURSE_BY_ID["calm-basics"].days[0];               // 4 minutes, 5 lines
    expect(lineTimes(day)).toEqual([0, 45, 90, 135, 180]);
  });
  it("says no when Web Audio is missing rather than failing", () => {
    expect(soundAvailable()).toBe(false);
    expect(new Soundscape().toggle("rain")).toBe(false);
  });
  it("is in search", () => {
    expect(pageEntries().some(e => e.href === "/mind")).toBe(true);
  });
});

describe("the check-in and trend", () => {
  it("saves the mood with one tap, then feelings and a note", async () => {
    stub((url, init) => url.endsWith("/checkins") ? { checkin: JSON.parse(String(init!.body)), support: false } : overview());
    render(<MindPage />);
    fireEvent.click(await screen.findByRole("radio", { name: "Good" }));
    expect(await screen.findByText("Saved for today.")).toBeTruthy();
    expect(calls[1][0]).toBe("/api/mind/checkins"); expect(body(1)).toEqual({ mood: 4, feelings: [], note: null });
    fireEvent.click(screen.getByRole("button", { name: "Add feelings or a note" }));
    fireEvent.click(screen.getByRole("button", { name: "Grateful" })); fireEvent.click(screen.getByRole("button", { name: "Tired" }));
    fireEvent.change(screen.getByLabelText(/A note for yourself/), { target: { value: "Long day" } });
    fireEvent.click(screen.getByRole("button", { name: "Save" }));
    await waitFor(() => expect(calls.filter(c => c[0].endsWith("/checkins"))).toHaveLength(2));
    const last = calls.filter(c => c[0].endsWith("/checkins")).at(-1)!;
    expect(JSON.parse(String(last[1]!.body))).toEqual({ mood: 4, feelings: ["grateful", "tired"], note: "Long day" });
  });
  it("allows at most three feelings", async () => {
    stub((url, init) => url.endsWith("/checkins") ? { checkin: JSON.parse(String(init!.body)), support: false } : overview({ checkin: { mood: 3, feelings: [] } }));
    render(<MindPage />);
    fireEvent.click(await screen.findByRole("button", { name: "Add feelings or a note" }));
    for (const f of ["Calm", "Happy", "Hopeful"]) fireEvent.click(screen.getByRole("button", { name: f }));
    expect((screen.getByRole("button", { name: "Sad" }) as HTMLButtonElement).disabled).toBe(true);
  });
  it("brings up the helplines when a note needs support", async () => {
    stub((url, init) => url.endsWith("/checkins") ? { checkin: JSON.parse(String(init!.body)), support: true } : overview());
    render(<MindPage />);
    fireEvent.click(await screen.findByRole("radio", { name: "Very low" }));
    const help = await screen.findByRole("region", { name: /carry this alone/ });
    expect(within(help).getByRole("link", { name: /Tele-MANAS/ }).getAttribute("href")).toBe("tel:14416");
    expect(within(help).getByRole("link", { name: /988/ }).getAttribute("href")).toBe("tel:988");
  });
  it("shows the trend in words, with a table and the low-mood notice", async () => {
    stub(() => overview({ trend: { ...overview().trend, direction: "up", average_7: 3.6, average_prev_7: 2.4, streak: 3, best_weekday: 5, sleep: { rested: 4, short: 2.5, difference: 1.5 } },
      low_notice: "Your mood has been low for a while." }));
    render(<MindPage />);
    expect(await screen.findByText("Your mood is rising over the last two weeks.")).toBeTruthy();
    expect(screen.getByText(/the week before: 2.4/)).toBeTruthy();
    expect(screen.getByText("Saturdays tend to be your best days.")).toBeTruthy();
    expect(screen.getByText(/After 7 hours of sleep or more your mood averages 4/)).toBeTruthy();
    expect(screen.getByText("Your mood has been low for a while.")).toBeTruthy();
    expect(screen.getAllByRole("link", { name: /Tele-MANAS/ }).length).toBeGreaterThan(0);
    expect(screen.getByRole("table").querySelectorAll("tbody tr")).toHaveLength(3);
    expect(screen.getByRole("img", { name: /Daily mood bars/ }).querySelectorAll(".mind-bar")).toHaveLength(3);
  });
});

describe("courses", () => {
  it("offers the next course day as today's pick and opens the courses", async () => {
    stub(() => overview({ courses: { "calm-basics": [1], "sleep-better": [], "stress-less": [] } }));
    render(<MindPage />);
    expect(await screen.findByText(/Day 2: Body scan/)).toBeTruthy();
    fireEvent.click(screen.getByRole("button", { name: "Start" }));
    expect(replace).toHaveBeenCalledWith("/mind?tab=courses");
  });
  it("lists days in order and starts a session", async () => {
    search = "?tab=courses";
    stub(() => overview({ courses: { "calm-basics": [1], "sleep-better": [], "stress-less": [] } }));
    render(<MindPage />);
    expect(await screen.findByText("1 of 5 days")).toBeTruthy();
    expect((screen.getAllByRole("button", { name: "Day 3 opens after day 2" })[0] as HTMLButtonElement).disabled).toBe(true);
    fireEvent.click(screen.getByRole("button", { name: "Day 2: Body scan" }));
    expect(screen.getByRole("heading", { name: "Body scan" })).toBeTruthy();
    expect(screen.getByRole("timer").getAttribute("aria-label")).toBe("5:00 left");
  });
});

describe("sleep and focus", () => {
  it("says when sound is unavailable and lists the stories", async () => {
    search = "?tab=sleep";
    stub(() => overview());
    render(<MindPage />);
    expect(await screen.findByRole("button", { name: /The lighthouse keeper/ })).toBeTruthy();
    fireEvent.click(screen.getByRole("button", { name: "Rain" }));
    expect(screen.getByText("Sound isn't available in this browser.")).toBeTruthy();
  });
  it("shows a 25-minute focus timer by default", async () => {
    search = "?tab=focus";
    stub(() => overview());
    render(<MindPage />);
    expect((await screen.findByRole("timer")).getAttribute("aria-label")).toBe("25:00 left");
    fireEvent.click(screen.getByRole("button", { name: "50 min" }));
    expect(screen.getByRole("timer").getAttribute("aria-label")).toBe("50:00 left");
  });
});

describe("the companion", () => {
  it("sends the message with recent turns and today's mood, and shows the reply with a suggestion", async () => {
    search = "?tab=talk";
    let n = 0;
    stub(url => url.endsWith("/companion") ? { reply: n++ ? "Glad to hear it." : "That sounds like a lot. Would slow breathing help?", suggest: n === 1 ? "breathe" : "none", safety: null, helplines: false }
      : overview({ checkin: { mood: 2, feelings: [] } }));
    render(<MindPage />);
    fireEvent.change(await screen.findByLabelText("Your message"), { target: { value: "Work is a lot" } });
    fireEvent.click(screen.getByRole("button", { name: "Send" }));
    expect(await screen.findByText("That sounds like a lot. Would slow breathing help?")).toBeTruthy();
    expect(body(1)).toEqual({ message: "Work is a lot", history: [], mood: 2 });
    expect(screen.getByRole("link", { name: "Try slow breathing" }).getAttribute("href")).toBe("/yoga?tab=breathing");
    fireEvent.change(screen.getByLabelText("Your message"), { target: { value: "Thanks" } });
    fireEvent.click(screen.getByRole("button", { name: "Send" }));
    expect(await screen.findByText("Glad to hear it.")).toBeTruthy();
    expect(body(2).history).toEqual([{ role: "user", text: "Work is a lot" }, { role: "assistant", text: "That sounds like a lot. Would slow breathing help?" }]);
    expect(screen.queryByRole("link", { name: /Tele-MANAS/ })).toBeNull();
  });
  it("puts the helplines on screen when the reply says so", async () => {
    search = "?tab=talk";
    stub(url => url.endsWith("/companion") ? { reply: "Please call a helpline below.", suggest: "none", safety: "crisis", helplines: true } : overview());
    render(<MindPage />);
    fireEvent.change(await screen.findByLabelText("Your message"), { target: { value: "I want to die" } });
    fireEvent.click(screen.getByRole("button", { name: "Send" }));
    expect(await screen.findByRole("link", { name: /Samaritans/ })).toBeTruthy();
  });
  it("is closed to children, who see helplines and who to talk to", async () => {
    search = "?tab=talk";
    stub(() => overview({ minor: true }));
    render(<MindPage />);
    expect(await screen.findByText(/talk to a parent, a teacher/)).toBeTruthy();
    expect(screen.queryByLabelText("Your message")).toBeNull();
    expect(screen.getAllByRole("link", { name: /Tele-MANAS/ }).length).toBe(1);
  });
});

describe("the Today card", () => {
  it("offers the faces, then shows the mood and the trend", async () => {
    stub((url, init) => url.endsWith("/checkins") ? { checkin: JSON.parse(String(init!.body)), support: false } : overview({ trend: { ...overview().trend, direction: "steady" } }));
    render(<MindCard />);
    fireEvent.click(await screen.findByRole("radio", { name: "Great" }));
    expect(await screen.findByText("Your mood has been steady.")).toBeTruthy();
    expect(screen.getByRole("link", { name: /Calm mind/ }).getAttribute("href")).toBe("/mind");
  });
  it("stays away when the server can't be reached", async () => {
    vi.stubGlobal("fetch", vi.fn(async () => { throw new Error("offline"); }));
    const { container } = render(<MindCard />);
    await new Promise(r => setTimeout(r, 20));
    expect(container.innerHTML).toBe("");
  });
});
