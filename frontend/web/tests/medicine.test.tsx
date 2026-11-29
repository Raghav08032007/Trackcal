import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, expect, it, vi } from "vitest";
vi.mock("../src/components/account-session", () => ({ useAccount: () => ({ ready: true, user: { id: "member", email_verified: true } }) }));
import { MedicinePage } from "../src/components/medicine-companion";

const drugs = [{ id: "semaglutide_weekly", name: "Semaglutide injection", brands: "Ozempic, Wegovy", every_days: 7, injection: true, doses: [0.25, 0.5, 1] },
  { id: "semaglutide_oral", name: "Semaglutide tablet", brands: "Rybelsus", every_days: 1, injection: false, doses: [3, 7, 14] }];
const base = { today: "2026-11-29", drugs, sites: ["abdomen_left", "abdomen_right", "thigh_left", "thigh_right", "arm_left", "arm_right"],
  symptoms: { common: ["nausea", "vomiting"], urgent: ["severe_belly_pain"], doctor: ["neck_lump"] }, doses: [], effects: [], weights: [],
  targets: { protein_g: 96, water_ml: 2800, kidney: false }, loss: null, guard: { score: 30, nudges: ["protein", "strength"], strength_7d: 0, protein_avg: 60 } };
const course = { id: "c", drug: "semaglutide_weekly", dose: 0.5, every_days: 7, time: "09:00", start_date: "2026-11-01", ended_on: null };
const due = { due_today: true, current_due: "2026-11-29", current_done: false, overdue_days: 0, next_due: "2026-11-29", missed: ["2026-11-22"], taken_count: 3, adherence: 75 };

afterEach(() => vi.unstubAllGlobals());

it("checks an unusual dose before saving a new medicine", async () => {
  const sent: unknown[] = [];
  vi.stubGlobal("fetch", vi.fn(async (url: string, options?: RequestInit) => {
    if (url === "/api/medicine/course") { const body = JSON.parse(options!.body as string); sent.push(body);
      return body.confirm_unusual ? Response.json({ course }) : Response.json({ error: "That dose isn’t one of the usual steps" }, { status: 409 }); }
    return Response.json({ ...base, course: null, schedule: null, next_site: null });
  }));
  render(<MedicinePage />);
  await userEvent.selectOptions(await screen.findByLabelText("Prescribed dose (mg)", { selector: "select" }), "custom");
  await userEvent.type(screen.getByRole("spinbutton", { name: "Prescribed dose (mg)" }), "25");
  await userEvent.click(screen.getByRole("button", { name: "Save" }));
  expect((await screen.findByRole("alert")).textContent).toContain("isn't one of the usual steps");
  await userEvent.click(screen.getByRole("button", { name: "Yes, this is what my doctor prescribed" }));
  await waitFor(() => expect(sent).toHaveLength(2));
  expect(sent[1]).toMatchObject({ drug: "semaglutide_weekly", dose: 25, confirm_unusual: true });
});

it("marks today's dose with the suggested injection site in one tap", async () => {
  let body: Record<string, unknown> = {};
  vi.stubGlobal("fetch", vi.fn(async (url: string, options?: RequestInit) => {
    if (url === "/api/medicine/doses") { body = JSON.parse(options!.body as string); return Response.json({ dose: { id: "d", ...body } }); }
    return Response.json({ ...base, course, schedule: due, next_site: "thigh_left" });
  }));
  render(<MedicinePage />);
  expect(await screen.findByText("Your 0.5 mg dose is due today.")).toBeTruthy();
  expect((screen.getByRole("radio", { name: /Thigh, left/ }) as HTMLInputElement).checked).toBe(true);
  await userEvent.click(screen.getByRole("button", { name: "I took my dose" }));
  await waitFor(() => expect(body).toMatchObject({ day: "2026-11-29", status: "taken", site: "thigh_left" }));
  expect(screen.getByText(/Protein is below your target/)).toBeTruthy();
});

it("a warning sign says to get help now", async () => {
  vi.stubGlobal("fetch", vi.fn(async (url: string) => url === "/api/medicine/effects" ? Response.json({ effect: {}, advice: "urgent" })
    : Response.json({ ...base, course, schedule: { ...due, due_today: false, current_done: true, next_due: "2026-12-06" }, next_site: "thigh_left" })));
  render(<MedicinePage />);
  await userEvent.click(await screen.findByText("Warning signs: get help"));
  await userEvent.click(screen.getByRole("button", { name: /Severe stomach pain/ }));
  expect((await screen.findByRole("alert")).textContent).toContain("get medical help now");
});
