// Phase 24: partners and work - the rewards page (turn on, rules from the server's limits, a labelled sample reward
// redeemed only after a confirm, partner links marked sponsored), TrackCal at work (consent before joining), the company
// report (groups under 5 show nothing, the people list carries no one's numbers) and the sponsored-challenge note.
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { fireEvent, render, screen, waitFor, within } from "@testing-library/react";

vi.mock("@/lib/navigation", async importOriginal => ({ ...(await importOriginal<typeof import("@/lib/navigation")>()), useRouter: () => ({ push: vi.fn(), replace: vi.fn(), back: vi.fn() }), useSearch: () => "", usePathname: () => "/rewards" }));
vi.mock("@/components/account-session", async importOriginal => ({ ...(await importOriginal<typeof import("@/components/account-session")>()),
  useAccount: () => ({ ready: true, user: { id: "u1", name: "QA", email: "qa@example.com" } }), useWorkspaceScope: () => "account" }));
import RewardsPage from "@/app/rewards/page";
import WorkPage from "@/app/work/page";
import WorkAdminPage from "@/app/work/admin/page";
import { SponsorNote } from "@/components/sponsor-note";
import { searchLocal } from "@/lib/search";
import type { Offer, Rewards, Work, WorkAdmin } from "@/lib/partners";

type Call = [string, RequestInit | undefined];
const calls: Call[] = [];
const stub = (handler: (url: string, init?: RequestInit) => unknown) => {
  vi.stubGlobal("fetch", vi.fn(async (url: string, init?: RequestInit) => { calls.push([String(url), init]); return Response.json(handler(String(url), init)); }));
};
const body = (i: number) => JSON.parse(String(calls[i][1]?.body ?? "{}"));
const limits = { step_block: 1000, steps_max: 15, workout: 5, workouts_max: 2, km_max: 10, day_max: 30, top_up_days: 7 };
const offer = (over: Partial<Offer> = {}): Offer => ({ id: "o1", partner: "Trailhead Gear", title: "15% off running socks", body: "", category: "gear", kind: "reward",
  cost: 60, url: null, regions: "India", sample: true, ends_on: null, left: null, ...over });
const rewards = (over: Partial<Rewards> = {}): Rewards => ({ joined: true, joined_at: "2026-11-20T00:00:00Z", balance: 140, limits,
  today: { points: 12, parts: { steps: 7, workouts: 5, km: 0 }, steps: 7400, workouts: 1, km: 0, max: 30 },
  history: [{ kind: "day", key: "day:2026-12-08", points: 22, detail: null, at: "2026-12-09T00:00:00Z" }],
  rewards: [offer()], links: [offer({ id: "o2", kind: "link", cost: null, partner: "Green Bowl", title: "Healthy lunch boxes", category: "food", url: "https://example.com/green" })], codes: [], ...over });

beforeEach(() => { calls.length = 0; });
afterEach(() => { vi.unstubAllGlobals(); vi.restoreAllMocks(); });

describe("the rewards page", () => {
  it("asks before counting anything, and turns rewards on", async () => {
    let on = false;
    stub((url, init) => { if (init?.method === "POST") on = true; return rewards({ joined: on, balance: 0, today: null, history: [] }); });
    render(<RewardsPage />);
    fireEvent.click(await screen.findByRole("button", { name: "Turn on rewards" }));
    await screen.findByRole("button", { name: "Turn off rewards" });
    const post = calls.findIndex(c => c[1]?.method === "POST");
    expect(calls[post][0]).toBe("/api/rewards/join");
    expect(body(post)).toEqual({ on: true });
  });
  it("shows the rules from the server's limits and labels every partner offer", async () => {
    stub(() => rewards());
    render(<RewardsPage />);
    expect(await screen.findByText("1 point for every 1,000 steps your phone counts, up to 15 a day. Steps typed in by hand earn nothing.")).toBeTruthy();
    expect(screen.getByText("Up to 30 points a day. A day is paid when it ends, and a late phone sync can still add to it for 7 days.")).toBeTruthy();
    expect(screen.getAllByText("Partner offer").length).toBe(2);
    expect(screen.getAllByText("Sample").length).toBe(2);
    expect(screen.getByRole("link", { name: /Open the partner's page/ }).getAttribute("rel")).toBe("sponsored noopener noreferrer");
  });
  it("spends points only after a confirm, then shows the code", async () => {
    stub((url, init) => init?.method === "POST" ? { code: "SAMPLE-AB12CD34", sample: true, balance: 80 } : rewards());
    render(<RewardsPage />);
    fireEvent.click(await screen.findByRole("button", { name: "Get this reward" }));
    expect(calls.some(c => c[1]?.method === "POST")).toBe(false);
    const confirm = screen.getByRole("group", { name: "Spend 60 points?" });
    fireEvent.click(within(confirm).getByRole("button", { name: "Yes, get the code" }));
    expect(await screen.findByText("SAMPLE-AB12CD34")).toBeTruthy();
    expect(screen.getByText("Sample code, for testing only.")).toBeTruthy();
    expect(calls.find(c => c[1]?.method === "POST")?.[0]).toBe("/api/rewards/offers/o1/redeem");
  });
  it("can't spend what isn't there", async () => {
    stub(() => rewards({ balance: 20 }));
    render(<RewardsPage />);
    expect((await screen.findByRole("button", { name: "Points to go: 40" }) as HTMLButtonElement).disabled).toBe(true);
  });
});

describe("TrackCal at work", () => {
  const outside: Work = { min_group: 5, pilot: { days: 30, seats: 60 }, org: null };
  it("shows what the company can and can't see, and joins only after the box is ticked", async () => {
    stub(url => url.endsWith("/preview") ? { org: { name: "Lotus Logistics" }, teams: [{ id: "t1", name: "Sales" }], min_group: 5 } : outside);
    render(<WorkPage />);
    fireEvent.change(await screen.findByLabelText("Code from your company"), { target: { value: "abcde-fghjk" } });
    fireEvent.click(screen.getByRole("button", { name: "Continue" }));
    expect(await screen.findByText("You're joining Lotus Logistics.")).toBeTruthy();
    expect(screen.getAllByText("Your own numbers, on any day.").length).toBeGreaterThan(0);
    const join = screen.getByRole("button", { name: "Join" }) as HTMLButtonElement;
    expect(join.disabled).toBe(true);
    fireEvent.change(screen.getByLabelText("Your team"), { target: { value: "t1" } });
    fireEvent.click(screen.getByLabelText("I understand what my company can see, and I can leave at any time."));
    fireEvent.click(join);
    await waitFor(() => expect(calls.some(c => c[0] === "/api/work/join")).toBe(true));
    expect(body(calls.findIndex(c => c[0] === "/api/work/join"))).toEqual({ code: "ABCDE-FGHJK", team_id: "t1", consent: true });
  });
});

describe("the company report", () => {
  const figures = { people: 7, active_people: 6, active_minutes: 145, workouts: 2.3, steps: 7400, days: 7 };
  const admin: WorkAdmin = {
    org: { id: "org1", name: "Lotus Logistics", plan: "pilot", seats: 60, used: 12, pilot_ends_on: "2027-01-08", timezone: "Asia/Kolkata" },
    teams: [{ id: "t1", name: "Sales", people: 7 }, { id: "t2", name: "Design", people: 2 }],
    people: [{ id: "u1", name: "Asha", team: "Sales", team_id: "t1", role: "admin", joined_on: "2026-11-20", me: true }],
    challenges: [],
    report: { min_group: 5, weeks: [0, 1, 2, 3].map(i => ({ start: ["2026-11-09", "2026-11-16", "2026-11-23", "2026-11-30"][i], end: ["2026-11-15", "2026-11-22", "2026-11-29", "2026-12-06"][i], company: figures,
      teams: [{ team_id: "t1", team: "Sales", figures }, { team_id: "t2", team: "Design", figures: null }] })) },
  };
  it("shows a team under 5 as nothing at all, and lists people without their numbers", async () => {
    stub(() => admin);
    render(<WorkAdminPage />);
    expect((await screen.findAllByText("Fewer than 5 people, so nothing is shown.")).length).toBeGreaterThan(0);
    const people = screen.getByRole("row", { name: /Asha/ });
    expect(within(people).queryByText(/145|7,400|2\.3/)).toBeNull();
  });
});

describe("sponsored challenges and search", () => {
  it("always shows the word Sponsored next to the sponsor", () => {
    render(<SponsorNote sponsor={{ name: "Trailhead Gear", url: "https://example.com/t", prize: "A pair of socks", bonus_points: 200, label: "Sponsored" }} />);
    expect(screen.getByText("Sponsored")).toBeTruthy();
    expect(screen.getByRole("link", { name: "Trailhead Gear" }).getAttribute("rel")).toBe("sponsored noopener noreferrer");
    expect(screen.getByText("+200 rewards points for finishing")).toBeTruthy();
    expect(screen.getByText("Prize: A pair of socks")).toBeTruthy();
  });
  it("finds the new pages", () => {
    expect(searchLocal("rewards").some(r => r.href === "/rewards")).toBe(true);
    expect(searchLocal("company").some(r => r.href === "/work")).toBe(true);
  });
});
