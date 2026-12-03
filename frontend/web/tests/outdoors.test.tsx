// Phase 12, GPS outdoors on the web: map maths, the voice-guided run, step grouping, summary wording, the street map, a guided plan
// run end to end with a simulated GPS, the live location link, and making a running plan.
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { act, fireEvent, render, screen, waitFor } from "@testing-library/react";
import { Guide, fit, latAt, lonAt, metres, nearestOnRoute, noteText, pathLength, stepLine, worldX, worldY, type LatLon, type Step } from "@/lib/outdoors";
import { groupSteps } from "@/components/plan-steps";

const LAT = 12.9716, LON = 77.5946, east = (m: number): LatLon => [LAT, LON + m / (111195 * Math.cos(LAT * Math.PI / 180))];

describe("map maths", () => {
  it("measures routes and loops", () => {
    expect(metres([LAT, LON], east(1000))).toBeCloseTo(1000, -1);
    expect(pathLength([[LAT, LON], east(1000), east(2500)])).toBeCloseTo(2500, -1);
    expect(pathLength([[LAT, LON], east(1000), [LAT + 1000 / 111195, LON]], true)).toBeCloseTo(2000 + 1000 * Math.SQRT2, -1);
  });
  it("finds how far you are off a route and how far along it you are", () => {
    const route: LatLon[] = [[LAT, LON], east(2000)];
    const near = nearestOnRoute(route, [LAT + 60 / 111195, east(500)[1]]);
    expect(near.off).toBeCloseTo(60, 0); expect(near.along).toBeCloseTo(500, -1); expect(near.total).toBeCloseTo(2000, -1);
  });
  it("projects to tiles and back, and fits a route in the box", () => {
    expect(latAt(worldY(LAT, 15), 15)).toBeCloseTo(LAT, 6); expect(lonAt(worldX(LON, 15), 15)).toBeCloseTo(LON, 6);
    const f = fit([[LAT, LON], east(3000)], 360, 300);
    expect(f.zoom).toBeGreaterThanOrEqual(13); expect(f.zoom).toBeLessThanOrEqual(15);
    expect(worldX(east(3000)[1], f.zoom) - worldX(LON, f.zoom)).toBeLessThanOrEqual(360 - 56);
  });
});

describe("the voice-guided run", () => {
  const steps: Step[] = [{ kind: "warmup", duration_s: 60 }, { kind: "run", distance_m: 400, zone: "interval", pace_s: 300, band_s: 12 }, { kind: "recover", duration_s: 90 }, { kind: "run", distance_m: 400, zone: "interval", pace_s: 300, band_s: 12 }];
  it("moves through timed and distance steps, says each one, and keeps each step's metres and seconds", () => {
    const g = new Guide(steps), said: string[] = [];
    said.push(...g.begin().map(e => e.line));
    let m = 0;
    for (let s = 1; s <= 60; s++) { m += 2; said.push(...g.update(m, s).map(e => e.line)); }
    expect(g.index).toBe(1);
    expect(said[0]).toBe("Warm up: 1 minute, easy.");
    expect(said).toContain("10 seconds left.");
    expect(said).toContain("Run 400 metres at 5 minutes per kilometre.");
    for (let s = 61; s <= 61 + 120 && g.index === 1; s++) { m += 400 / 120; g.update(m, s); }
    expect(g.index).toBe(2);
    expect(g.results[1].metres).toBeGreaterThanOrEqual(399); expect(g.results[1].seconds).toBeGreaterThanOrEqual(119);
  });
  it("says to ease off when too fast, at most every 45 seconds, and right on pace once", () => {
    const g = new Guide([{ kind: "run", duration_s: 600, zone: "tempo", pace_s: 300, band_s: 12 }]);
    const cues: string[] = [];
    let m = 0;
    for (let s = 1; s <= 100; s++) { m += 1000 / 250; cues.push(...g.update(m, s).filter(e => e.type === "pace").map(e => e.line)); }   // 4:10 /km: too fast
    expect(cues.length).toBe(2);
    expect(cues[0]).toMatch(/^A little fast\. Ease off to 5 minutes per kilometre/);
    for (let s = 101; s <= 200; s++) { m += 1000 / 300; cues.push(...g.update(m, s).filter(e => e.type === "pace").map(e => e.line)); }   // on pace
    expect(cues.filter(c => c === "Right on pace.")).toHaveLength(1);
  });
  it("finishes, and an early finish still counts the step it was on", () => {
    const g = new Guide([{ kind: "run", distance_m: 1000, zone: "easy", pace_s: 400, band_s: 30 }]);
    const done = g.update(1000, 400);
    expect(done[0].type).toBe("done"); expect(g.finished).toBe(true);
    const h = new Guide([{ kind: "run", distance_m: 1000 }]); h.update(300, 120); h.close(300, 120);
    expect(h.results).toEqual([{ metres: 300, seconds: 120 }]);
    expect(stepLine({ kind: "walk", duration_s: 90 })).toBe("Walk for 1 minute and 30 seconds.");
  });
});

describe("plan steps", () => {
  it("groups repeats as 6 × 400 m and run-walk as one row", () => {
    const reps: Step[] = [{ kind: "warmup", duration_s: 600 }];
    for (let i = 0; i < 6; i++) { reps.push({ kind: "run", distance_m: 400, zone: "interval" }); if (i < 5) reps.push({ kind: "recover", duration_s: 90 }); }
    reps.push({ kind: "cooldown", duration_s: 600 });
    const rows = groupSteps(reps);
    expect(rows.map(r => [r.step.kind, r.times])).toEqual([["warmup", 1], ["run", 6], ["cooldown", 1]]);
    expect(rows[2].first).toBe(12);
    const walk: Step[] = [{ kind: "run", duration_s: 60 }, { kind: "walk", duration_s: 90 }, { kind: "run", duration_s: 60 }, { kind: "walk", duration_s: 90 }, { kind: "run", duration_s: 60 }];
    expect(groupSteps(walk).map(r => r.times)).toEqual([3]);
  });
});

describe("summary wording", () => {
  it("words every kind of note", () => {
    const notes = [{ kind: "faster_than_usual", seconds: 12, sport: "run" }, { kind: "negative_split", seconds: 9 }, { kind: "positive_split", seconds: 20 }, { kind: "even_pacing", seconds: 8 },
      { kind: "fastest_km", km: 4, pace_s: 302, sport: "run" }, { kind: "climb", metres: 120, per_km: 24 }, { kind: "longest_this_month", km: 12.4 }, { kind: "record", label: "5 km" },
      { kind: "first", sport: "walk" }, { kind: "usual_pace" }, { kind: "slower_than_usual", seconds: 15, sport: "run" }, { kind: "plan", type: "tempo", verdict: "on" }];
    const words = notes.map(noteText);
    expect(words.every(w => w.length > 10)).toBe(true);
    expect(words[0]).toBe("About 12 s per km faster than your usual pace.");
    expect(words[4]).toBe("Your fastest kilometre was km 4, at 5:02 /km.");
    expect(words[11]).toBe("Planned tempo run done, right on the target pace.");
    expect(noteText({ kind: "unknown" })).toBe("");
  });
});

describe("the street map", () => {
  it("loads tiles only with streets on, and turns a tap into a place", async () => {
    const { StreetMap } = await import("@/components/street-map");
    const route: LatLon[] = [[LAT, LON], east(1500)];
    const off = render(<StreetMap lines={[{ points: route }]} streets={false} label="Plain" />);
    expect(off.container.querySelectorAll(".street-tiles img")).toHaveLength(0);
    expect(off.container.querySelector("polyline")).toBeTruthy();
    off.unmount();
    const tapped: LatLon[] = [];
    const on = render(<StreetMap lines={[{ points: route }]} streets label="Streets" onTap={p => tapped.push(p)} />);
    const tiles = [...on.container.querySelectorAll<HTMLImageElement>(".street-tiles img")];
    expect(tiles.length).toBeGreaterThan(0);
    expect(tiles[0].src).toMatch(/^https:\/\/tile\.openstreetmap\.org\/\d+\/\d+\/\d+\.png$/);
    expect(screen.getByText("© OpenStreetMap contributors")).toBeTruthy();
    const map = screen.getByRole("img", { name: "Streets" });
    vi.spyOn(map, "getBoundingClientRect").mockReturnValue({ left: 0, top: 0, width: 360, height: 320, right: 360, bottom: 320, x: 0, y: 0, toJSON: () => ({}) });
    fireEvent.pointerDown(map, { pointerId: 1, clientX: 100, clientY: 160 }); fireEvent.pointerUp(map, { pointerId: 1, clientX: 100, clientY: 160 });   // jsdom has no layout: the map is 200 px wide
    expect(tapped).toHaveLength(1);
    expect(metres(tapped[0], [LAT, east(750)[1]])).toBeLessThan(150);   // the centre of the map is the middle of the route
  });

  it("route builder: the first tap on the world view zooms in, then every point stays where it was tapped", async () => {
    localStorage.clear();
    vi.stubGlobal("fetch", vi.fn(async (url: string) => url === "/api/account/session" ? Response.json({ id: "u1", email: "a@tests.example.com" }) : Response.json({ routes: [] })));
    const { default: Page } = await import("@/app/routes/page");
    const { AccountSession } = await import("@/components/account-session");
    render(<AccountSession><Page /></AccountSession>);
    fireEvent.click(await screen.findByRole("button", { name: "Draw a new route" }));
    const map = screen.getByRole("img", { name: "Route builder map" });
    vi.spyOn(map, "getBoundingClientRect").mockReturnValue({ left: 0, top: 0, width: 200, height: 420, right: 200, bottom: 420, x: 0, y: 0, toJSON: () => ({}) });
    const tap = (x: number, y: number) => { fireEvent.pointerDown(map, { pointerId: 1, clientX: x, clientY: y }); fireEvent.pointerUp(map, { pointerId: 1, clientX: x, clientY: y }); };
    tap(100, 210);
    expect(screen.getByText("0 points")).toBeTruthy();                    // zoomed in, nothing drawn yet
    tap(50, 100);
    const first = () => map.querySelector(".map-marker-start")?.getAttribute("transform");
    const before = first();
    tap(150, 100); tap(150, 300);
    expect(screen.getByText("3 points")).toBeTruthy();
    expect(first()).toBe(before);                                         // the map didn't move under the finger
    expect(before).toBe("translate(50.0 100.0)");
  });
});

// ── The recorder with a plan, and the live link ─────────────────────────────
const step = (o: Partial<Step>): Step => ({ kind: "run", ...o } as Step);
const run = { key: "w1d1", week: 1, day: 1, date: "2026-12-01", type: "intervals", status: "today", result: null, metres: 1200, seconds: 420,
  steps: [step({ kind: "warmup", duration_s: 30 }), step({ distance_m: 200, zone: "interval", pace_s: 300, band_s: 12 }), step({ kind: "cooldown", duration_s: 30 })] };
const plan = { id: "p".repeat(8) + "-pppp-4ppp-8ppp-" + "p".repeat(12), goal: "5k", level: "regular", days: 3, weeks: 8, week: 1, start_date: "2026-11-30", status: "active",
  paces: { easy: 450, long: 460, tempo: 389, interval: 353, race: 360 }, predicted_s: 1800, p5_source: "typed", runs: [run], done: 0, total: 24, next: run, changes: [] };

describe("a guided run and the live link", () => {
  let emit: ((p: GeolocationPosition) => void) | null = null;
  const calls: { url: string; method: string; body: unknown }[] = [];
  beforeEach(() => {
    localStorage.clear(); calls.length = 0; emit = null;
    Object.defineProperty(navigator, "geolocation", { configurable: true, value: { watchPosition: (ok: (p: GeolocationPosition) => void) => { emit = ok; return 1; }, clearWatch: vi.fn() } });
    vi.stubGlobal("fetch", vi.fn(async (url: string, init?: RequestInit) => {
      const body = init?.body ? JSON.parse(String(init.body)) : undefined, method = init?.method ?? "GET"; calls.push({ url, method, body });
      if (url === "/api/account/session") return Response.json({ id: "u1", email: "a@tests.example.com" });
      if (url === "/api/outdoors/plan") return Response.json({ plan });
      if (url === "/api/outdoors/live" && method === "POST") return Response.json({ id: "l".repeat(8) + "-llll-4lll-8lll-" + "l".repeat(12), token: "x".repeat(32), path: "/live/" + "x".repeat(32) }, { status: 201 });
      if (url.startsWith("/api/outdoors/live/")) return Response.json({ ok: true });
      if (url.startsWith(`/api/outdoors/plan/${plan.id}/runs/`)) return Response.json({ result: { verdict: "on", completed: 1 }, changes: [], plan });
      if (url === "/api/activities" && method === "POST") return Response.json({ activity: { id: body.id, sport: "run", name: "Morning run", distance_m: 1200, moving_s: 420, elapsed_s: 430, elevation_gain_m: 0, splits: [], best_efforts: [], route: [], mine: true }, new_records: [] }, { status: 201 });
      if (url.startsWith("/api/wellness/sessions/")) return Response.json({ awarded_xp: 20 });
      if (url === "/api/wellness/sessions") return Response.json({ session: { revision: 1 } });
      return Response.json({});
    }));
  });
  afterEach(() => { vi.useRealTimers(); window.history.replaceState(null, "", "/"); });

  it("guides the steps, shares a live link, and counts the run for the plan with how it felt", async () => {
    window.history.replaceState(null, "", `/workouts/gps?plan=${plan.id}&run=w1d1`);
    const { GpsTracker } = await import("@/components/gps-tracker");
    const { AccountSession } = await import("@/components/account-session");
    let clock = 1000; vi.spyOn(performance, "now").mockImplementation(() => clock);
    render(<AccountSession><GpsTracker /></AccountSession>);
    expect(await screen.findByRole("heading", { name: "Intervals" })).toBeTruthy();
    fireEvent.click(screen.getByLabelText("Share my live location with someone I trust"));
    fireEvent.change(screen.getByLabelText(/Name they'll see/), { target: { value: "Asha" } });
    fireEvent.click(screen.getByRole("button", { name: "Start guided run" }));
    await waitFor(() => expect(emit).toBeTruthy());
    await waitFor(() => expect(calls.some(c => c.url === "/api/outdoors/live" && (c.body as { name: string }).name === "Asha")).toBe(true));
    expect(await screen.findByText("Live location is on")).toBeTruthy();
    const t0 = Date.now();
    act(() => { for (let k = 0; k < 200; k++) { clock += 1000; emit!({ coords: { latitude: LAT, longitude: LON + k * 0.00003, accuracy: 5, altitude: null }, timestamp: t0 + k * 1000 } as unknown as GeolocationPosition); } });
    const points = calls.filter(c => c.url.endsWith("/point"));
    expect(points.length).toBeGreaterThanOrEqual(12); expect(points.length).toBeLessThanOrEqual(14);   // one every 15 s, not every fix
    expect(document.querySelector(".plan-steps [aria-current=step]")).toBeTruthy();
    fireEvent.click(screen.getByRole("button", { name: "Finish" }));
    await waitFor(() => expect(calls.some(c => c.url.endsWith("/end"))).toBe(true));
    fireEvent.click(screen.getByRole("button", { name: "Hard" }));
    fireEvent.click(screen.getByRole("button", { name: "Save run" }));
    expect(await screen.findByText(/Counted for your plan: right on pace/)).toBeTruthy();
    const counted = calls.find(c => c.url.startsWith(`/api/outdoors/plan/${plan.id}/runs/w1d1`))!.body as { activity_id: string; effort: number; steps: { metres: number; seconds: number }[] };
    expect(counted.effort).toBe(3); expect(counted.steps.length).toBeGreaterThanOrEqual(2); expect(counted.steps[0].seconds).toBeGreaterThanOrEqual(29);
    expect(screen.getByRole("link", { name: "Back to your plan" })).toBeTruthy();
  });

  it("stops the live link when a recording is discarded", async () => {
    const { GpsTracker } = await import("@/components/gps-tracker");
    const { AccountSession } = await import("@/components/account-session");
    let clock = 1000; vi.spyOn(performance, "now").mockImplementation(() => clock);
    render(<AccountSession><GpsTracker /></AccountSession>);
    fireEvent.click(await screen.findByLabelText("Share my live location with someone I trust"));
    fireEvent.click(screen.getByRole("button", { name: "Start run" }));
    await screen.findByText("Live location is on");
    act(() => { for (let k = 0; k < 40; k++) { clock += 1000; emit!({ coords: { latitude: LAT, longitude: LON + k * 0.00003, accuracy: 5, altitude: null }, timestamp: Date.now() + k * 1000 } as unknown as GeolocationPosition); } });
    fireEvent.click(screen.getByRole("button", { name: "Finish" }));
    fireEvent.click(screen.getByRole("button", { name: "Discard" }));
    await waitFor(() => expect(calls.some(c => c.method === "DELETE" && c.url.startsWith("/api/outdoors/live/"))).toBe(true));
  });
});

describe("making a running plan", () => {
  beforeEach(() => {
    vi.stubGlobal("fetch", vi.fn(async (url: string, init?: RequestInit) => {
      if (url === "/api/account/session") return Response.json({ id: "u1", email: "a@tests.example.com" });
      if (url === "/api/outdoors/plan" && init?.method === "POST") return Response.json({ plan: { ...plan, goal: JSON.parse(String(init.body)).goal } }, { status: 201 });
      if (url === "/api/outdoors/plan") return Response.json({ plan: null, recent_5k_s: 1620 });
      return Response.json({});
    }));
  });
  it("starts from the setup, uses a recent GPS 5 km, and shows the next run with its steps", async () => {
    const { default: Page } = await import("@/app/run-plan/page");
    const { AccountSession } = await import("@/components/account-session");
    render(<AccountSession><Page /></AccountSession>);
    expect(await screen.findByText(/best recent GPS 5 km: 27:00/)).toBeTruthy();
    fireEvent.click(screen.getByRole("radio", { name: /10 km/ }));
    fireEvent.click(screen.getByRole("button", { name: "New to running" }));
    expect((screen.getByRole("radio", { name: /Marathon/ }) as HTMLButtonElement).disabled).toBe(true);
    fireEvent.click(screen.getByRole("button", { name: "Make my plan" }));
    expect(await screen.findByRole("heading", { name: "Your 10 km plan" })).toBeTruthy();
    expect(screen.getByRole("link", { name: "Start guided run" }).getAttribute("href")).toBe(`/workouts/gps?plan=${plan.id}&run=w1d1`);
    expect(document.querySelectorAll(".plan-steps li").length).toBe(3);
  });
});
