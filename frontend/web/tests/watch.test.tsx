// Phase 13, Me → Watch: the code typed loosely is cleaned and approved, linked watches show and unlink, and a workout from the
// watch shows its time, reps, heart rate chart and where its calories came from.
import { render, screen, waitFor, fireEvent } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, describe, expect, it, vi } from "vitest";
vi.mock("../src/components/account-session", () => ({ useAccount: () => ({ ready: true, user: { id: "member", email_verified: true } }), useWorkspaceScope: () => "member" }));
import { WatchPage } from "../src/components/watch-page";
import { codeComplete, formatCode } from "../src/lib/watch";

const watch = { id: "22222222-2222-2222-2222-222222222222", label: "Pixel Watch 3", linked_at: "2026-12-03T10:00:00Z", last_seen_at: "2026-12-03T14:50:00Z" };
const strength = { id: "33333333-3333-3333-3333-333333333333", kind: "strength", name: "Strength", started_at: "2026-12-03T14:45:00Z", seconds: 1830, reps: 96,
  avg_hr: 124, max_hr: 151, kcal: 212.4, kcal_source: "heart_rate", hr: Array.from({ length: 40 }, (_, i) => [i * 45, 110 + (i % 8) * 5]) };

function server(watches = [watch], workouts: unknown[] = [strength]) {
  const calls: { call: string; body?: unknown }[] = [];
  vi.stubGlobal("fetch", vi.fn(async (url: string, init?: RequestInit) => {
    calls.push({ call: `${init?.method ?? "GET"} ${url}`, body: init?.body ? JSON.parse(String(init.body)) : undefined });
    if (url.endsWith("/status")) return Response.json({ watches, workouts });
    if (url.endsWith("/approve")) {
      const code = JSON.parse(String(init?.body)).code;
      return code === "BCDF-GHJK" ? Response.json({ approved: true, label: "Galaxy Watch7" }) : Response.json({ detail: "That code is wrong or has expired." }, { status: 400 });
    }
    if (url.includes("/devices/")) { watches = []; return Response.json({ unlinked: true }); }
    return Response.json({}, { status: 404 });
  }));
  return calls;
}

afterEach(() => { vi.unstubAllGlobals(); });

describe("watch codes", () => {
  it("cleans what people type: case, spaces, letters a code can't have, and adds the dash", () => {
    expect(formatCode("bcdf ghjk")).toBe("BCDF-GHJK");
    expect(formatCode("bcd")).toBe("BCD");
    expect(formatCode("b0c1d-fOgI")).toBe("BCDF-G");          // 0, 1, O, I never appear in a code
    expect(formatCode("BCDFGHJKMN")).toBe("BCDF-GHJK");
    expect(codeComplete("BCDF-GHJK")).toBe(true); expect(codeComplete("BCDF-GHJ")).toBe(false);
  });
});

describe("Me → Watch", () => {
  it("approves the code from the watch and says the watch finishes by itself", async () => {
    const calls = server([], []);
    render(<WatchPage />);
    expect(await screen.findByText("No watch is linked yet.")).toBeTruthy();
    const button = screen.getByRole("button", { name: "Link watch" });
    expect((button as HTMLButtonElement).disabled).toBe(true);
    await userEvent.type(screen.getByLabelText("Code on your watch"), "bcdf ghjk");
    expect((screen.getByLabelText("Code on your watch") as HTMLInputElement).value).toBe("BCDF-GHJK");
    await userEvent.click(button);
    expect(await screen.findByText(/Galaxy Watch7 is linked/)).toBeTruthy();
    expect(calls.find(c => c.call === "POST /api/watch/approve")?.body).toEqual({ code: "BCDF-GHJK" });
  });

  it("shows the server's words when a code is wrong", async () => {
    server([], []);
    render(<WatchPage />);
    await userEvent.type(await screen.findByLabelText("Code on your watch"), "ZZZZ-ZZZZ");
    await userEvent.click(screen.getByRole("button", { name: "Link watch" }));
    expect((await screen.findByRole("alert")).textContent).toBe("That code is wrong or has expired.");
  });

  it("lists linked watches and their workouts, and unlinks a watch", async () => {
    const calls = server();
    render(<WatchPage />);
    expect(await screen.findByText("Pixel Watch 3")).toBeTruthy();
    expect(screen.getByText("Strength")).toBeTruthy();
    expect(screen.getByText("30:30")).toBeTruthy();
    expect(screen.getByText("96")).toBeTruthy();
    expect(screen.getByText("212")).toBeTruthy();
    expect(screen.getByText("Calories from your heart rate.")).toBeTruthy();
    const chart = screen.getByRole("img", { name: /Heart rate from 110 to 145 bpm/ });
    vi.spyOn(chart, "getBoundingClientRect").mockReturnValue({ left: 0, top: 0, width: 320, height: 88, right: 320, bottom: 88, x: 0, y: 0, toJSON: () => ({}) });
    fireEvent.pointerMove(chart, { clientX: 6 });
    expect(screen.getByText(/0:00 · 110 bpm/)).toBeTruthy();
    await userEvent.click(screen.getByRole("button", { name: "Unlink" }));
    await waitFor(() => expect(screen.getByText("No watch is linked yet.")).toBeTruthy());
    expect(calls.map(c => c.call)).toContain(`DELETE /api/watch/devices/${watch.id}`);
  });
});
