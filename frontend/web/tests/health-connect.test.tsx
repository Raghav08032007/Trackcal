import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, describe, expect, it, vi } from "vitest";
vi.mock("../src/components/account-session", () => ({ useAccount: () => ({ ready: true, user: { id: "member", email_verified: true } }), useWorkspaceScope: () => "member" }));
import { HealthConnectPage } from "../src/components/health-connect-page";
import { inAndroidApp, noteAndroidApp } from "../src/lib/health-sync";

const phone = { id: "11111111-1111-1111-1111-111111111111", label: "Google Pixel 8", linked_at: "2026-12-02T10:00:00Z", last_sync_at: "2026-12-02T11:00:00Z",
  last_counts: { days: 30, weights: 2, workouts: 4, glucose: 12 } };

function server(devices = [phone]) {
  const calls: string[] = [];
  vi.stubGlobal("fetch", vi.fn(async (url: string, init?: RequestInit) => {
    calls.push(`${init?.method ?? "GET"} ${url}`);
    if (url.endsWith("/status")) return Response.json({ devices, glucose_readings: 12 });
    if (url.includes("/devices/")) { devices = []; return Response.json({ unlinked: true }); }
    if (url.endsWith("/link")) return Response.json({ code: "c".repeat(32), expires_in: 600, app_link: "intent://health-sync?code=ccc#Intent;scheme=trackcal;package=app.trackcal;end" });
    return Response.json({}, { status: 404 });
  }));
  return calls;
}

afterEach(() => { vi.unstubAllGlobals(); localStorage.clear(); });

describe("Health Connect page", () => {
  it("lists linked phones with their last sync, and unlinks one", async () => {
    const calls = server();
    render(<HealthConnectPage />);
    expect(await screen.findByText("Google Pixel 8")).toBeTruthy();
    expect(screen.getByText(/30 days, 2 weights, 4 workouts, 12 glucose readings/)).toBeTruthy();
    await userEvent.click(screen.getByRole("button", { name: "Unlink" }));
    await waitFor(() => expect(screen.getByText("No phone is linked yet.")).toBeTruthy());
    expect(calls).toContain(`DELETE /api/health-sync/devices/${phone.id}`);
  });

  it("offers Connect only inside the Android app, where a one-time code opens the app's Health Connect screen", async () => {
    server([]);
    const { unmount } = render(<HealthConnectPage />);
    expect(await screen.findByText(/Open TrackCal from the Android app/)).toBeTruthy();
    expect(screen.queryByRole("button", { name: /Connect Health Connect/ })).toBeNull();
    unmount();
    Object.defineProperty(document, "referrer", { value: "android-app://app.trackcal/", configurable: true });
    noteAndroidApp(); expect(inAndroidApp()).toBe(true);
    const calls = server([]), assign = vi.fn();
    vi.stubGlobal("location", { ...window.location, set href(v: string) { assign(v); }, get href() { return "http://localhost/health-connect"; }, search: "" });
    render(<HealthConnectPage />);
    await userEvent.click(await screen.findByRole("button", { name: /Connect Health Connect/ }));
    await waitFor(() => expect(assign).toHaveBeenCalledWith(expect.stringMatching(/^intent:\/\/health-sync\?code=.*package=app\.trackcal/)));
    expect(calls).toContain("POST /api/health-sync/link");
    Object.defineProperty(document, "referrer", { value: "", configurable: true });
  });
});
