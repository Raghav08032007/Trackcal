// Phase 18: results grouped as doctors read them, how each value moved, foods that help, questions for the doctor and the printed sheet.
import { describe, expect, it, vi } from "vitest";
import { fireEvent, render, screen, within } from "@testing-library/react";
import { change, grouped, type Finding } from "@/lib/health";
import { Results } from "@/components/health-results";

const f = (code: string, value: number, low: number | null, high: number | null, extra: Partial<Finding> = {}): Finding => ({
  code, name: code.toUpperCase(), value, unit: "x", low, high, range_from: "your lab", status: low !== null && value < low ? "low" : high !== null && value > high ? "high" : "normal",
  severity: "ok", rule: null, explanation: "", ...extra });

describe("grouped", () => {
  it("puts tests in their doctor's sections, out-of-range first, unknown tests last", () => {
    const g = grouped([f("hdl", 50, 40, null), f("ldl", 160, null, 100), f("hba1c", 5.2, 4, 5.6), f("mystery", 1, null, null)]);
    expect(g.map(x => x.key)).toEqual(["sugar", "heart", "other"]);
    expect(g[1].findings.map(x => x.code)).toEqual(["ldl", "hdl"]);
  });
  it("leaves out empty sections", () => { expect(grouped([])).toEqual([]); });
});

describe("change", () => {
  it("says better when a high value comes down toward the range", () => { expect(change(f("ldl", 130, null, 100), 160)).toBe("better"); });
  it("says worse when a low value drops further", () => { expect(change(f("vitamin_d", 12, 30, 100), 20)).toBe("worse"); });
  it("says same when both are in range or barely moved", () => {
    expect(change(f("hba1c", 5.0, 4, 5.6), 5.4)).toBe("same");
    expect(change(f("ldl", 160, null, 100), 160.5)).toBe("same");
  });
  it("says nothing without an earlier value", () => { expect(change(f("ldl", 160, null, 100), undefined)).toBeNull(); });
});

describe("results", () => {
  const data = {
    report: { report_date: "2026-11-08", lab_name: "City Lab" },
    findings: [f("ldl", 130, null, 100, { name: "LDL cholesterol", about: "The cholesterol that builds up in arteries.", foods: [{ name: "Oats", query: "oats" }] }), f("hba1c", 5.2, 4, 5.6, { name: "HbA1c" })],
    safety: "ok" as const, safety_message: "", plan: null, disclaimer: "Not a diagnosis.",
    questions: ["My LDL cholesterol is high. What could be causing it?", "When should I test again?"],
  };
  const history = { ldl: [{ date: "2026-05-01", value: 160 }, { date: "2026-11-08", value: 130 }] };

  it("shows sections, plain words, foods linked to the library, how it moved, and the questions", async () => {
    const write = vi.fn().mockResolvedValue(undefined);
    Object.defineProperty(navigator, "clipboard", { value: { writeText: write }, configurable: true });
    render(<Results data={data} history={history} onAdd={() => {}} />);
    const nav = screen.getByRole("navigation", { name: "Sections of your report" });
    expect(within(nav).getAllByRole("link").map(a => a.getAttribute("href"))).toEqual(["#g-sugar", "#g-heart"]);
    expect(screen.getByText("1 of 2 results need attention.")).toBeTruthy();
    expect(screen.getByText("The cholesterol that builds up in arteries.")).toBeTruthy();
    expect(screen.getByRole("link", { name: "Oats" }).getAttribute("href")).toBe("/food-library?q=oats");
    expect(screen.getByText(/Closer to normal than on/)).toBeTruthy();
    fireEvent.click(screen.getByRole("button", { name: "Copy" }));
    await screen.findAllByText("Copied");
    expect(write).toHaveBeenCalledWith("1. My LDL cholesterol is high. What could be causing it?\n2. When should I test again?");
  });
  it("prints a sheet for the doctor with every value and range", () => {
    const print = vi.spyOn(window, "print").mockImplementation(() => {});
    const { container } = render(<Results data={data} history={{}} onAdd={() => {}} />);
    fireEvent.click(screen.getByRole("button", { name: "Print for my doctor" }));
    expect(print).toHaveBeenCalled();
    const sheet = container.querySelector(".health-print")!;
    expect(sheet.textContent).toContain("City Lab");
    expect(sheet.textContent).toContain("under 100");
    expect(sheet.textContent).toContain("4 – 5.6");
    expect(sheet.textContent).toContain("When should I test again?");
  });
});
