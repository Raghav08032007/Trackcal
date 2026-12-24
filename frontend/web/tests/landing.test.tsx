// Signed-out visitors first see what TrackCal is (components/landing-page.tsx); "Try it first" opens the guest home and is remembered,
// and a guest who already keeps data on this device goes straight to it (components/home-dashboard.tsx).
import { render, screen, fireEvent, cleanup } from "@testing-library/react";
import { it, expect, vi, afterEach } from "vitest";
const router = vi.hoisted(() => ({ push: vi.fn(), replace: vi.fn() }));
const account = vi.hoisted(() => ({ ready: true, user: null as null | { id: number } }));
vi.mock("@/lib/navigation", async importOriginal => ({ ...(await importOriginal<typeof import("@/lib/navigation")>()), usePathname: () => "/", useRouter: () => router }));
vi.mock("../src/components/account-session", () => ({ useAccount: () => account, useWorkspaceScope: () => "guest", AccountLink: () => null }));
import { HomeDashboard, EXPLORE_KEY, exploringAsGuest } from "../src/components/home-dashboard";
import { LOCALES } from "../src/lib/i18n/locales";

afterEach(() => { cleanup(); localStorage.clear(); account.user = null; history.replaceState(null, "", "/"); });

it("shows a new visitor what TrackCal is, with a way to sign up and a way to try it first", async () => {
  const { container } = render(<HomeDashboard />);
  expect(await screen.findByRole("heading", { level: 1, name: /Feel better/ })).toBeTruthy();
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
  fireEvent.click((await screen.findAllByRole("button", { name: "Try it first, no account" }))[0]);
  expect(await screen.findByRole("heading", { name: "What would help you today?" })).toBeTruthy();
  expect(localStorage.getItem(EXPLORE_KEY)).toBe("1");
  cleanup(); render(<HomeDashboard />);
  expect(await screen.findByRole("heading", { name: "What would help you today?" })).toBeTruthy();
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
  expect(await screen.findByRole("heading", { name: "What would help you today?" })).toBeTruthy();
});

it("keeps meal ideas shared by link working for visitors", async () => {
  history.replaceState(null, "", "/?mealIdea=poha");
  render(<HomeDashboard />);
  await screen.findByRole("heading", { name: "What would help you today?" });
  expect(router.replace).toHaveBeenCalledWith("/describe?mealIdea=poha");
});
