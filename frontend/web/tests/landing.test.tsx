// Signed-out visitors first see what TrackCal is (components/landing-page.tsx); "Try it first" opens the guest home and is remembered,
// and a guest who already keeps data on this device goes straight to it (components/home-gate.tsx).
import { render, screen, fireEvent, cleanup, act } from "@testing-library/react";
import { it, expect, vi, afterEach, describe } from "vitest";
import fs from "node:fs";
const router = vi.hoisted(() => ({ push: vi.fn(), replace: vi.fn() }));
const account = vi.hoisted(() => ({ ready: true, user: null as null | { id: number } }));
vi.mock("@/lib/navigation", async importOriginal => ({ ...(await importOriginal<typeof import("@/lib/navigation")>()), usePathname: () => "/", useRouter: () => router }));
vi.mock("../src/components/account-session", () => ({ useAccount: () => account, useWorkspaceScope: () => "guest", AccountLink: () => null }));
import { HomeDashboard, EXPLORE_KEY, exploringAsGuest } from "../src/components/home-gate";
import { LOCALES } from "../src/lib/i18n/locales";
import { setLocale } from "../src/lib/i18n";

const wait = { timeout: 5000 };   // the page and its texts load lazily; a busy machine needs more than the default second

afterEach(() => { cleanup(); localStorage.clear(); account.user = null; history.replaceState(null, "", "/"); });

it("shows a new visitor what TrackCal is, with a way to sign up and a way to try it first", async () => {
  const { container } = render(<HomeDashboard />);
  expect(await screen.findByRole("heading", { level: 1, name: /Feel better/ }, wait)).toBeTruthy();
  expect(screen.getAllByRole("link", { name: "Start free" }).every(a => a.getAttribute("href") === "/signup")).toBe(true);
  expect(screen.getByRole("link", { name: "Sign in" }).getAttribute("href")).toBe("/login");
  expect(screen.getAllByRole("button", { name: "Try it first, no account" })).toHaveLength(2);
  expect(screen.getAllByRole("heading", { level: 3 }).length).toBeGreaterThanOrEqual(12);   // six features, three steps, three promises
  expect(container.querySelectorAll(".lp-marquee ul:not([aria-hidden]) li")).toHaveLength(LOCALES.length);
  expect(screen.getByRole("img", { name: /example day/i })).toBeTruthy();
  for (const img of container.querySelectorAll("img")) expect(img.getAttribute("alt")).toBe("");   // mascots are decoration
});

it("opens the guest home on 'Try it first' and remembers the choice", async () => {
  render(<HomeDashboard />);
  fireEvent.click((await screen.findAllByRole("button", { name: "Try it first, no account" }, wait))[0]);
  expect(await screen.findByRole("heading", { name: "What would help you today?" }, wait)).toBeTruthy();
  expect(localStorage.getItem(EXPLORE_KEY)).toBe("1");
  cleanup(); render(<HomeDashboard />);
  expect(await screen.findByRole("heading", { name: "What would help you today?" }, wait)).toBeTruthy();
  expect(screen.queryByRole("link", { name: "Start free" })).toBeNull();
});

it("takes a guest who already keeps data here straight to it, and never shows the page to someone signed in", async () => {
  expect(exploringAsGuest()).toBe(false);
  localStorage.setItem("trackcal:journal:2026-12-01", "[]");
  expect(exploringAsGuest()).toBe(true);
  localStorage.clear(); localStorage.setItem("trackcal:locale", "ta");
  expect(exploringAsGuest()).toBe(false);   // a language choice alone is not guest data
  account.user = { id: 7 };
  render(<HomeDashboard />);
  expect(await screen.findByRole("heading", { name: "What would help you today?" }, wait)).toBeTruthy();
});

it("keeps meal ideas shared by link working for visitors", async () => {
  history.replaceState(null, "", "/?mealIdea=poha");
  render(<HomeDashboard />);
  await screen.findByRole("heading", { name: "What would help you today?" }, wait);
  expect(router.replace).toHaveBeenCalledWith("/describe?mealIdea=poha");
});

it("downloads the dashboard only for people who get it: the home page and its gate never import it directly", () => {
  const sources = ["src/app/page.tsx", "src/components/home-gate.tsx"].map(f => fs.readFileSync(f, "utf8")).join("\n");
  expect(sources).not.toMatch(/from\s+["'](?:@\/components|\.)\/home-dashboard["']/);
  expect(sources).not.toMatch(/from\s+["'](?:@\/components|\.)\/landing-page["']/);
  expect(sources).toContain('import("./home-dashboard")');
  expect(sources).toContain('import("./landing-page")');
});

describe("the landing page in other languages", () => {
  afterEach(async () => { await setLocale("en"); localStorage.clear(); });

  it("draws in the visitor's language and follows a language switch", async () => {
    await setLocale("hi");
    render(<HomeDashboard />);
    expect(await screen.findByRole("heading", { level: 1, name: /बेहतर महसूस करें/ }, wait)).toBeTruthy();
    expect(screen.getAllByRole("link", { name: "मुफ़्त शुरू करें" }).length).toBeGreaterThan(0);
    await act(() => setLocale("de"));
    expect(await screen.findByRole("heading", { level: 1, name: /Fühl dich besser/ }, wait)).toBeTruthy();
  });

  it("has a file for every language but English, each with the same texts and placeholders", () => {
    const files = Object.fromEntries(fs.readdirSync("src/lib/i18n/screens/landing").map(f => [f.replace(".json", ""), JSON.parse(fs.readFileSync(`src/lib/i18n/screens/landing/${f}`, "utf8"))]));
    expect(Object.keys(files).sort()).toEqual(LOCALES.filter(l => l.code !== "en").map(l => l.code).sort());
    const keys = Object.keys(files.hi).sort();
    expect(keys.length).toBeGreaterThan(40);
    for (const [code, texts] of Object.entries(files)) {
      expect(Object.keys(texts).sort(), code).toEqual(keys);
      for (const key of keys) expect((texts[key].match(/\{\w+\}/g) ?? []).sort(), `${code}: ${key}`).toEqual((key.match(/\{\w+\}/g) ?? []).sort());
    }
  });
});
