import { act, render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, describe, expect, it, vi } from "vitest";
vi.mock("../src/components/account-session", () => ({ useAccount: () => ({ ready: true, user: { id: "member", email_verified: true } }), useWorkspaceScope: () => "member" }));
const push = vi.fn();
vi.mock("../src/lib/navigation", async () => ({ ...(await vi.importActual<object>("../src/lib/navigation")), useRouter: () => ({ push }) }));
vi.mock("../src/components/exercise-demo", () => ({ MoveThumb: ({ title }: { title: string }) => <span>{title}</span> }));
import { ClassesPage } from "../src/components/classes-page";
import { RestTimer } from "../src/components/rest-timer";
import { CLASSES, classCircuit, classIdOf, classMinutes } from "../src/lib/classes";
import { EXERCISES } from "../src/lib/pose/types";
import { lastWorkout, newRecords, personalRecords } from "../src/lib/records";
import type { Session } from "../src/lib/wellness";

describe("the class catalogue", () => {
  it("has ten camera classes in strength, HIIT and mobility, every move one the camera counts, plus yoga", () => {
    const camera = CLASSES.filter(c => !c.href);
    expect(camera).toHaveLength(10);
    expect(new Set(camera.map(c => c.category))).toEqual(new Set(["strength", "hiit", "mobility"]));
    for (const c of camera) for (const [kind, reps] of c.steps) { expect(kind in EXERCISES).toBe(true); expect(reps).toBeGreaterThan(0); }
    expect(CLASSES.filter(c => c.category === "yoga").every(c => c.href?.startsWith("/yoga"))).toBe(true);
    expect(new Set(CLASSES.map(c => c.id)).size).toBe(CLASSES.length);
  });
  it("plays every round in order under an id that never counts as a program day", () => {
    const hiit = CLASSES.find(c => c.id === "hiit-start")!, circuit = classCircuit(hiit);
    expect(circuit.steps).toHaveLength(12); expect(circuit.steps[4]).toEqual({ kind: "jack", target: 30 });
    expect(circuit.id).toBe("class-hiit-start"); expect(circuit.id.includes(":")).toBe(false); expect(classIdOf(circuit.id)).toBe("hiit-start");
    expect(classIdOf("home-start:3")).toBeNull();
  });
  it("estimates a sensible length for each class", () => {
    for (const c of CLASSES) { const m = classMinutes(c); expect(m).toBeGreaterThanOrEqual(5); expect(m).toBeLessThanOrEqual(30); }
  });
});

const session = (id: string, at: string, exercises: Session["details"]["exercises"], tracking?: Session["details"]["tracking"]): Session =>
  ({ id, name: `Workout ${id}`, plan_activity_id: null, status: "completed", revision: 1, minutes: 20, active_seconds: 900, started_at: at, completed_at: at, details: { exercises, notes: "", tracking } }) as Session;
const squat = EXERCISES.squat.template;

describe("personal records and repeating a workout", () => {
  const sessions = [
    session("a", "2026-11-01T08:00:00Z", [{ exercise_id: "bench-press", sets: [{ reps: 8, load: 50, minutes: 0 }, { reps: 5, load: 55, minutes: 0 }] }]),
    session("b", "2026-11-03T08:00:00Z", [{ exercise_id: squat, sets: [] }], { exercise_type: "squat", confidence_mean: .9, sampled_frames: 100, sets: [{ estimated_reps: 14, corrected_reps: 12 }, { estimated_reps: 10, corrected_reps: null }] }),
    session("c", "2026-11-05T08:00:00Z", [{ exercise_id: "bench-press", sets: [{ reps: 6, load: 55, minutes: 0 }] }]),
  ];
  it("keeps the best set, the heaviest weight, the best estimated one-rep max and the reviewed camera count", () => {
    const records = personalRecords(sessions), bench = records.find(r => r.exercise === "bench-press")!, sq = records.find(r => r.exercise === squat)!;
    expect(bench).toMatchObject({ bestReps: 8, bestLoad: 55, best1rm: 66 });            // 55 kg x 6 = 66 kg (Epley) beats 55 x 5 = 64.2
    expect(sq).toMatchObject({ kind: "squat", bestReps: 12, sessionReps: 22 });         // the corrected 12 wins over the camera's 14
  });
  it("spots a record the latest session beat, but not on someone's first try", () => {
    expect(newRecords(sessions)).toEqual([{ exercise: "bench-press", kind: null, what: "1rm", value: 66, before: 64.2 }]);
    expect(newRecords(sessions.slice(0, 1))).toEqual([]);
  });
  it("repeats the last workout: camera moves as steps, anything else by its exercises", () => {
    expect(lastWorkout(sessions)).toEqual({ name: "Workout c", camera: null, exercises: ["bench-press"] });
    expect(lastWorkout(sessions.slice(0, 2))).toEqual({ name: "Workout b", camera: "squat:12", exercises: [squat] });
    expect(lastWorkout([])).toBeNull();
  });
});

describe("the rest timer", () => {
  afterEach(() => vi.useRealTimers());
  it("counts down the chosen rest, adds 15 s and can be skipped", async () => {
    vi.useFakeTimers(); localStorage.clear();
    render(<RestTimer />);
    act(() => { screen.getByRole("button", { name: "1:30" }).click(); });
    expect(screen.getByRole("timer").textContent).toBe("1:30");
    for (let i = 0; i < 3; i++) act(() => { vi.advanceTimersByTime(1000); });
    expect(screen.getByRole("timer").textContent).toBe("1:27");
    act(() => { screen.getByRole("button", { name: "+15 s" }).click(); });
    expect(screen.getByRole("timer").textContent).toBe("1:42");
    act(() => { screen.getByRole("button", { name: "Skip rest" }).click(); });
    expect(screen.queryByRole("timer")).toBeNull();
  });
});

describe("the classes page", () => {
  afterEach(() => { vi.unstubAllGlobals(); push.mockReset(); });
  it("filters classes, opens a class in the camera, shows its leaderboard, and repeats the last workout", async () => {
    vi.stubGlobal("fetch", vi.fn(async (url: string) => {
      if (url.startsWith("/api/wellness/training")) return Response.json({ sessions: [session("b", "2026-11-03T08:00:00Z", [{ exercise_id: squat, sets: [] }], { exercise_type: "squat", confidence_mean: .9, sampled_frames: 100, sets: [{ estimated_reps: 15, corrected_reps: null }] })] });
      if (url === "/api/classes/core-10/board") return Response.json({ class_id: "core-10", people: 3, public: true, step_avg: [], you: { reps: 80, minutes: 9, place: 2, beat_percent: 50 },
        top: [{ rank: 1, name: "@asha", you: false, reps: 95, minutes: 10 }, { rank: 2, name: "You", you: true, reps: 80, minutes: 9 }] });
      return Response.json({});
    }));
    render(<ClassesPage />);
    await userEvent.click(await screen.findByRole("button", { name: "HIIT" }));
    expect(screen.getAllByRole("heading", { level: 2 }).map(h => h.textContent)).toEqual(expect.arrayContaining(["HIIT starter", "HIIT burner", "Low-impact cardio"]));
    expect(screen.queryByText("Core in 10")).toBeNull();
    expect(screen.getAllByRole("link", { name: "Start class" })[0].getAttribute("href")).toBe("/workouts/camera?class=hiit-start");
    await userEvent.click(screen.getByRole("button", { name: "All" }));
    const core = screen.getByText("Core in 10").closest("section")!;
    await userEvent.click(core.querySelector("summary")!);
    expect(await screen.findByText("@asha")).toBeTruthy();
    expect(core.textContent).toContain("place 2 of 3");
    expect(screen.getByText("15 reps in a set")).toBeTruthy();
    await userEvent.click(screen.getByRole("button", { name: "Do it again" }));
    await waitFor(() => expect(push).toHaveBeenCalledWith("/workouts/camera?steps=squat%3A15"));
  });
});
