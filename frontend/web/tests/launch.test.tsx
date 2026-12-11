// Phase 20: the public accuracy record, the beta form, the rating card on Today (no review gating) and the launch room.
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import { RECORD, reportError } from "@/lib/launch";

vi.mock("@/lib/navigation", async importOriginal => ({ ...(await importOriginal<typeof import("@/lib/navigation")>()), useRouter: () => ({ push: vi.fn() }), usePathname: () => "/" }));
import HowAccurate from "@/app/how-accurate/page";
import Beta from "@/app/beta/page";
import LaunchRoom from "@/app/launch/page";
import { RatingCard } from "@/components/rating-card";

type Fetcher = ReturnType<typeof vi.fn<(url: string, init?: RequestInit) => Promise<Response>>>;
const stub = (handler: (url: string, init?: RequestInit) => unknown, status = 200) => {
  const f: Fetcher = vi.fn(async (url: string, init?: RequestInit) => Response.json(handler(String(url), init), { status }));
  vi.stubGlobal("fetch", f); return f;
};
const body = (f: Fetcher, part: string) => JSON.parse(String(f.mock.calls.find(([u, i]) => String(u).includes(part) && i?.method === "POST")?.[1]?.body));

beforeEach(() => { localStorage.clear(); });
afterEach(() => { vi.unstubAllGlobals(); });

describe("how accurate is TrackCal", () => {
  it("shows every measured score with its target, kind and weak spots, and says which fall short", async () => {
    stub(() => ({ days: 90, min_samples: 30, areas: [{ area: "food_photo", enough: true, samples: 40, within_target: 0.82 }, { area: "camera_reps", enough: false, samples: 3 }] }));
    render(<HowAccurate />);
    const met = RECORD.filter(r => r.meets).length;
    expect(screen.getByLabelText(`${met} of ${RECORD.length} meet our target`)).toBeTruthy();
    expect(screen.getAllByText("Meets our target")).toHaveLength(met);
    expect(screen.getAllByText("Not there yet")).toHaveLength(RECORD.length - met);
    const photo = screen.getByRole("heading", { name: "Food photos" }).closest("article")!;
    expect(within(photo).getByText("67% · 81%")).toBeTruthy();
    expect(within(photo).getByText(/Mutton or chicken in biryani/)).toBeTruthy();
    expect(screen.getAllByText("Simulated data").length).toBeGreaterThan(0);
    expect(screen.getByText("Two weeks with a real glucose sensor")).toBeTruthy();
    expect(await screen.findByText("82%")).toBeTruthy();   // enough real corrections
    expect(screen.getByText("Not enough yet")).toBeTruthy(); // too few: no number
  });
  it("still shows the published record when the live figures are unavailable", async () => {
    stub(() => ({ error: "down" }), 503);
    render(<HowAccurate />);
    expect(await screen.findByText("Not enough corrections yet to show.")).toBeTruthy();
    expect(screen.getByRole("link", { name: "Become a beta tester" }).getAttribute("href")).toBe("/beta");
  });
});

describe("beta form", () => {
  it("needs consent, then sends the application with interests and language", async () => {
    const f = stub(() => ({ status: "waiting" }));
    render(<Beta />);
    fireEvent.change(screen.getByLabelText("Your name"), { target: { value: "Asha" } });
    fireEvent.change(screen.getByLabelText("Email"), { target: { value: "asha@example.com" } });
    fireEvent.click(screen.getByRole("button", { name: "Glucose and meals" }));
    fireEvent.click(screen.getByLabelText("iPhone"));
    fireEvent.click(screen.getByRole("button", { name: "Send my application" }));
    expect(screen.getByRole("alert").textContent).toMatch(/Tick the box/);
    expect(f).not.toHaveBeenCalled();
    fireEvent.click(screen.getByRole("checkbox"));
    fireEvent.click(screen.getByRole("button", { name: "Send my application" }));
    expect(await screen.findByText("Thank you. You are on the list.")).toBeTruthy();
    expect(body(f, "/api/launch/beta")).toMatchObject({ name: "Asha", email: "asha@example.com", phone: "iphone", interests: ["glucose"], consent: true, language: "en" });
  });
  it("tells someone with an account to sign in instead", async () => {
    stub(() => ({ status: "has_account" }));
    render(<Beta />);
    fireEvent.change(screen.getByLabelText("Your name"), { target: { value: "Ravi" } });
    fireEvent.change(screen.getByLabelText("Email"), { target: { value: "ravi@example.com" } });
    fireEvent.click(screen.getByRole("checkbox"));
    fireEvent.click(screen.getByRole("button", { name: "Send my application" }));
    expect(await screen.findByText("You already have an account")).toBeTruthy();
    expect(screen.getByRole("link", { name: "Sign in" }).getAttribute("href")).toBe("/login");
  });
});

describe("rating card", () => {
  it("stays hidden unless the server asks", async () => {
    const f = stub(() => ({ ask: false }));
    const { container } = render(<RatingCard />);
    await waitFor(() => expect(f).toHaveBeenCalled());
    expect(container.innerHTML).toBe("");
  });
  it("offers the Play Store link on Android after a low rating too (no review gating)", async () => {
    localStorage.setItem("trackcal:android-app", "1");
    const f = stub((url, init) => url.includes("rating-prompt") ? { ask: true } : { id: "r1", stars: JSON.parse(String(init?.body)).stars, store: true });
    render(<RatingCard />);
    fireEvent.click(await screen.findByRole("radio", { name: /2 of 5/ }));
    fireEvent.change(screen.getByLabelText(/What should we fix first/), { target: { value: "Rotis are wrong" } });
    fireEvent.click(screen.getByRole("button", { name: "Send" }));
    expect(await screen.findByText(/Thank you for telling us/)).toBeTruthy();
    expect(screen.getByRole("link", { name: "Review on Google Play" }).getAttribute("href")).toContain("id=app.trackcal");
    expect(body(f, "/api/launch/ratings")).toEqual({ stars: 2, comment: "Rotis are wrong", platform: "android" });
  });
  it("\"Not now\" sends no stars and hides the card", async () => {
    const f = stub(url => url.includes("rating-prompt") ? { ask: true } : { id: "r2", stars: null, store: false });
    const { container } = render(<RatingCard />);
    fireEvent.click(await screen.findByRole("button", { name: "Not now" }));
    await waitFor(() => expect(container.innerHTML).toBe(""));
    expect(body(f, "/api/launch/ratings")).toEqual({ stars: null, comment: null, platform: "web" });
  });
});

describe("launch room", () => {
  const room = { ready: false, checks: [{ key: "backup", status: "pass", value: 3 }, { key: "mail", status: "block", value: false }, { key: "beta_testers", status: "warn", value: 1 }] };
  const ratings = { days: 90, count: 2, later: 1, average: 4.5, spread: { 1: 0, 2: 0, 3: 0, 4: 1, 5: 1 }, notes: [{ stars: 5, comment: "Love the yoga", platform: "web", at: "2026-12-10T10:00:00Z" }] };
  const app = (id: string, status: string, joined = false) => ({ id, name: `Tester ${id}`, email: `${id}@example.com`, country: "IN", phone: "android", interests: ["food"], language: "hi", note: null, status, joined, at: "2026-12-10T10:00:00Z" });
  const errors = { days: 14, open: 1, errors: [{ id: "fp1", source: "web", kind: "TypeError", message: "x is undefined", where: "/glucose", stack: null, release: "abc", count: 4, first_seen: "2026-12-09T10:00:00Z", last_seen: "2026-12-10T10:00:00Z", resolved: false }] };
  it("shows the checks, invites a tester (code shown when mail is off) and marks a crash fixed", async () => {
    let invited = false;
    const f = stub((url, init) => {
      if (url.endsWith("/room")) return room;
      if (url.endsWith("/ratings")) return ratings;
      if (url.includes("/beta/a1") && init?.method === "POST") { invited = true; return { status: "invited", code: "TC-ABCD-EFGH", emailed: false }; }
      if (url.endsWith("/beta")) return { target: 50, waiting: invited ? 0 : 1, invited: invited ? 2 : 1, joined: 1, by_phone: {}, applications: [app("a1", invited ? "invited" : "waiting"), app("a2", "invited", true)] };
      if (url.includes("/resolve")) return { id: "fp1", resolved: true };
      return errors;
    });
    render(<LaunchRoom />);
    expect(await screen.findByText("Not ready to launch")).toBeTruthy();
    expect(screen.getByText("3 hours ago")).toBeTruthy();
    expect(screen.getByText("Blocks launch")).toBeTruthy();
    expect(screen.getByText("1 of 50")).toBeTruthy();
    expect(screen.getByText("Love the yoga")).toBeTruthy();
    expect(screen.getByText("Joined")).toBeTruthy();
    fireEvent.click(screen.getByRole("button", { name: "Invite" }));
    expect(await screen.findByText("TC-ABCD-EFGH")).toBeTruthy();
    expect(body(f, "/beta/a1")).toEqual({ approve: true });
    fireEvent.click(screen.getByRole("button", { name: "Mark fixed" }));
    await waitFor(() => expect(f.mock.calls.some(([u]) => String(u).includes("/errors/fp1/resolve"))).toBe(true));
  });
  it("tells non-admins the page is for the team", async () => {
    stub(() => ({ detail: "Only TrackCal's team can see this page." }), 403);
    render(<LaunchRoom />);
    expect((await screen.findByRole("alert")).textContent).toMatch(/Only TrackCal's team/);
  });
});

describe("crash reports", () => {
  it("sends each distinct error once, without the query string", () => {
    const f = stub(() => ({}));
    reportError(new TypeError("boom"), "/glucose?token=secret");
    reportError(new TypeError("boom"), "/glucose?token=secret");
    expect(f).toHaveBeenCalledTimes(1);
    const sent = JSON.parse(String(f.mock.calls[0][1]?.body));
    expect(sent).toMatchObject({ kind: "TypeError", message: "boom", where: "/glucose" });
    expect(JSON.stringify(sent)).not.toContain("secret");
  });
});
