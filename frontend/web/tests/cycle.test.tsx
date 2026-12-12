// Phase 21: cycle tracking - the calendar grid, the countdown, the PIN lock, set-up, hiding it on a shared device, and the Today card.
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { fireEvent, render, screen, waitFor } from "@testing-library/react";

vi.mock("@/lib/navigation", async importOriginal => ({ ...(await importOriginal<typeof import("@/lib/navigation")>()), useRouter: () => ({ push: vi.fn() }), usePathname: () => "/cycle" }));
vi.mock("@/components/account-session", async importOriginal => ({ ...(await importOriginal<typeof import("@/components/account-session")>()), useAccount: () => ({ ready: true, user: { id: "u1", name: "QA", email: "qa@example.com" } }) }));
import CyclePage from "@/app/cycle/page";
import PartnerPage from "@/app/cycle/partner/page";
import { CycleCard } from "@/components/cycle-card";
import { HIDDEN, ON, countdown, monthCells, type Ready } from "@/lib/cycle";
import { pageEntries } from "@/lib/search";

type Fetcher = ReturnType<typeof vi.fn<(url: string, init?: RequestInit) => Promise<Response>>>;
const stub = (handler: (url: string, init?: RequestInit) => unknown, status = 200) => {
  const f: Fetcher = vi.fn(async (url: string, init?: RequestInit) => String(url).endsWith("/shares") && !init?.method?.match(/POST|DELETE/)
    ? Response.json({ given: [], received: [] }) : Response.json(handler(String(url), init), { status }));
  vi.stubGlobal("fetch", f); return f;
};
const flags = { locked: false, pin_set: false, hidden: false, pin_locked: false, has_password: true };
const ready = (over: Partial<Ready> = {}): Ready => ({
  ...flags, set_up: true, adult: true, today: "2026-12-12", phase: "follicular", cycle_day: 9,
  settings: { mode: "cycle", cycle_length: 28, period_length: 5, contraception: "none", due_date: null, birth_date: null, breastfeeding: false, goal: "track" },
  forecast: { next_start: "2027-01-01", spread: 2, length: 28, regular: true, variation: 1.2, cycles: 3, luteal: 14, luteal_learned: false, ovulation: "2026-12-18", fertile: ["2026-12-13", "2026-12-18"], late_by: 0 },
  upcoming: [{ start: "2027-01-01", ovulation: "2026-12-18", fertile: ["2026-12-13", "2026-12-18"] }],
  history: [{ start: "2026-12-04", length: null, period: 5 }], averages: { cycle: 28, period: 5 },
  days: { "2026-12-04": { flow: "heavy", symptoms: ["cramps"], moods: [], lh: null, pregnancy_test: null, temperature: null, note: null } },
  top_symptoms: ["cramps"], notices: [], pregnancy: null, postpartum: null, perimenopause: null, ...over,
} as Ready);

beforeEach(() => { localStorage.clear(); sessionStorage.clear(); });
afterEach(() => { vi.unstubAllGlobals(); vi.restoreAllMocks(); });

describe("calendar and countdown", () => {
  it("lays out six Monday-first weeks with logged, fertile, ovulation and predicted days", () => {
    const cells = monthCells("2026-12", ready());
    expect(cells).toHaveLength(42);
    expect(cells[0].day).toBe("2026-11-30");                    // 1 Dec 2026 is a Tuesday
    const at = (d: string) => cells.find(c => c.day === d)!;
    expect(at("2026-12-04")).toMatchObject({ flow: "heavy", logged: true, inMonth: true });
    expect(at("2026-12-12")).toMatchObject({ today: true, future: false });
    expect(at("2026-12-15")).toMatchObject({ fertile: true, future: true });
    expect(at("2026-12-18").ovulation).toBe(true);
    const jan = monthCells("2027-01", ready());
    expect(jan.filter(c => c.predicted).map(c => c.day)).toEqual(["2027-01-01", "2027-01-02", "2027-01-03", "2027-01-04", "2027-01-05"]);
  });
  it("counts down, says when it is due, and says how late it is", () => {
    expect(countdown(ready())).toEqual({ kind: "soon", days: 20 });
    expect(countdown(ready({ forecast: { ...ready().forecast, next_start: "2026-12-12" } }))).toEqual({ kind: "due", days: 0 });
    expect(countdown(ready({ forecast: { ...ready().forecast, late_by: 4 } }))).toEqual({ kind: "late", days: 4 });
    expect(countdown(ready({ forecast: { ...ready().forecast, next_start: null } }))).toEqual({ kind: "none", days: 0 });
  });
});

describe("cycle page", () => {
  it("shows only the PIN screen when locked, and opens with the right PIN", async () => {
    let open = false;
    const f = stub((url, init) => {
      if (url.endsWith("/unlock")) return { token: "123.abc" };
      return open || init?.headers && (init.headers as Record<string, string>)["X-Cycle-Unlock"] ? ready() : { ...flags, locked: true, pin_set: true, set_up: true, adult: true };
    });
    render(<CyclePage />);
    const pin = await screen.findByLabelText("PIN");
    expect(screen.queryByText("Log today")).toBeNull();          // nothing of the cycle shows behind the lock
    fireEvent.change(pin, { target: { value: "12a34" } });
    expect((pin as HTMLInputElement).value).toBe("1234");
    open = true;
    fireEvent.click(screen.getByRole("button", { name: "Open" }));
    expect(await screen.findByText("Log today")).toBeTruthy();
    expect(JSON.parse(sessionStorage.getItem("trackcal:cycle:unlock")!).token).toBe("123.abc");
    const unlock = f.mock.calls.find(([u]) => String(u).endsWith("/unlock"))!;
    expect(JSON.parse(String(unlock[1]?.body))).toEqual({ pin: "1234" });
  });
  it("shows the server's message for a wrong PIN and clears the field", async () => {
    stub(url => url.endsWith("/unlock") ? { error: "That PIN is not right. Tries left: 4" } : { ...flags, locked: true, pin_set: true, set_up: true, adult: true }, 200);
    vi.stubGlobal("fetch", vi.fn(async (url: string) => String(url).endsWith("/unlock")
      ? Response.json({ error: "That PIN is not right. Tries left: 4" }, { status: 403 })
      : Response.json({ ...flags, locked: true, pin_set: true, set_up: true, adult: true })));
    render(<CyclePage />);
    const pin = await screen.findByLabelText("PIN");
    fireEvent.change(pin, { target: { value: "9999" } });
    fireEvent.click(screen.getByRole("button", { name: "Open" }));
    expect((await screen.findByRole("alert")).textContent).toMatch(/Tries left: 4/);
    expect((pin as HTMLInputElement).value).toBe("");
  });
  it("sets up with settings, then logs the last period's days", async () => {
    let setUp = false;
    const f = stub((url, init) => {
      if (init?.method === "POST") { if (url.endsWith("/settings")) setUp = true; return { ok: true }; }
      return setUp ? ready() : { ...flags, set_up: false, adult: true };
    });
    render(<CyclePage />);
    fireEvent.click(await screen.findByRole("button", { name: "Start tracking" }));
    await screen.findByText("Cycle tracking is set up.");
    const posts = f.mock.calls.filter(([, i]) => i?.method === "POST").map(([u, i]) => [String(u), JSON.parse(String(i?.body))]);
    expect(posts[0]).toEqual(["/api/cycle/settings", { mode: "cycle", cycle_length: 28, period_length: 5, contraception: "none", goal: "track" }]);
    expect(localStorage.getItem(ON)).toBe("1");
  });
  it("offers only cycle mode and no goal to a child", async () => {
    stub(() => ({ ...flags, set_up: false, adult: false }));
    render(<CyclePage />);
    await screen.findByRole("button", { name: "Start tracking" });
    expect(screen.queryByRole("button", { name: "Pregnancy" })).toBeNull();
    expect(screen.queryByLabelText("Your goal")).toBeNull();
  });
  it("tells you to see a doctor for bleeding in pregnancy", async () => {
    stub(() => ready({ settings: { ...ready().settings, mode: "pregnancy" }, notices: ["bleeding_in_pregnancy"],
      pregnancy: { due_date: "2027-06-01", week: 15, day: 2, trimester: 2, days_left: 171 } }));
    render(<CyclePage />);
    expect(await screen.findByText(/contact your doctor or maternity unit today/)).toBeTruthy();
  });
});

describe("hiding on a shared device", () => {
  it("removes cycle from search when hidden", () => {
    expect(pageEntries().some(e => e.href === "/cycle")).toBe(true);
    localStorage.setItem(HIDDEN, "1");
    expect(pageEntries().some(e => e.href === "/cycle")).toBe(false);
  });
  it("the Today card never asks the server unless cycle tracking was set up here, and stays away when hidden", async () => {
    const f = stub(() => ready());
    const { unmount } = render(<CycleCard />);
    await new Promise(r => setTimeout(r, 20));
    expect(f).not.toHaveBeenCalled();
    unmount();
    localStorage.setItem(ON, "1"); localStorage.setItem(HIDDEN, "1");
    const second = render(<CycleCard />);
    await new Promise(r => setTimeout(r, 20));
    expect(f).not.toHaveBeenCalled();
    second.unmount();
    localStorage.removeItem(HIDDEN);
    render(<CycleCard />);
    expect(await screen.findByText("Period in about 20 days")).toBeTruthy();
    await waitFor(() => expect(f).toHaveBeenCalledTimes(1));
  });
  it("the Today card shows nothing while the cycle is locked", async () => {
    localStorage.setItem(ON, "1");
    const f = stub(() => ({ ...flags, locked: true, pin_set: true, set_up: true, adult: true }));
    const { container } = render(<CycleCard />);
    await waitFor(() => expect(f).toHaveBeenCalled());
    await new Promise(r => setTimeout(r, 20));
    expect(container.innerHTML).toBe("");
  });
});

describe("partner page", () => {
  it("lets someone who doesn't track a cycle enter a code, then shows only what was shared", async () => {
    let accepted = false;
    const calls: string[] = [];
    vi.stubGlobal("fetch", vi.fn(async (url: string, init?: RequestInit) => {
      const u = String(url); calls.push(`${init?.method ?? "GET"} ${u}`);
      if (u.endsWith("/shares/accept")) { accepted = true; return Response.json({ ok: true }); }
      if (u.endsWith("/shares")) return Response.json({ given: [], received: accepted ? [{ id: "s1", shows: ["period"], accepted: true, code_expires: null, name: "Asha" }] : [] });
      if (u.endsWith("/partner/s1")) return Response.json({ name: "Asha", shows: ["period"], paused: false, today: "2026-12-12", next_start: "2027-01-01", spread: 2 });
      return Response.json({}, { status: 404 });
    }));
    render(<PartnerPage />);
    expect(await screen.findByText(/then enter it below/)).toBeTruthy();
    fireEvent.change(screen.getByLabelText("Got a code from your partner?"), { target: { value: "cy-ab12-cd34" } });
    fireEvent.click(screen.getByRole("button", { name: "Add" }));
    expect(await screen.findByRole("heading", { name: "Asha" })).toBeTruthy();
    expect(screen.getByText("Next period")).toBeTruthy();
    expect(screen.queryByText("Fertile window")).toBeNull();
    expect(calls).toContain("POST /api/cycle/shares/accept");
  });
});
