// Phase 14, Sign in with Google: Google's button and One Tap appear when the server has a client ID, the ID token goes to the
// server and the person lands on onboarding (new account) or their account; the closed beta's invite code goes along; Me → Account
// links and unlinks Google, and a Google-only account is told why it can't unlink. Google's script is played by a fake window.google.
import { act, render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
const push = vi.hoisted(() => vi.fn());
vi.mock("@/lib/navigation", async importOriginal => ({ ...(await importOriginal<typeof import("@/lib/navigation")>()), useRouter: () => ({ push }) }));
import { AuthForm } from "../src/components/auth-form";
import { SignInMethods, type Methods } from "../src/components/sign-in-methods";
import { buttonWidth, GIS_SRC, googleLocale, loadGoogle } from "../src/lib/google-signin";

type Init = { client_id: string; context: string; callback: (r: { credential?: string }) => void; use_fedcm_for_prompt?: boolean; auto_select?: boolean };
function fakeGoogle() {
  const seen = { init: null as Init | null, buttons: [] as Record<string, unknown>[], prompts: 0, cancels: 0 };
  window.google = { accounts: { id: {
    initialize: options => { seen.init = options as Init; },
    renderButton: (parent, options) => { seen.buttons.push(options); const b = document.createElement("div"); b.setAttribute("role", "button"); b.textContent = "Google's button"; parent.replaceChildren(b); },
    prompt: () => { seen.prompts++; }, cancel: () => { seen.cancels++; }, disableAutoSelect: () => {},
  } } };
  return seen;
}
type Call = { url: string; body?: Record<string, unknown> };
function server(config: Record<string, unknown>, google: (body: Record<string, unknown>) => Response = () => Response.json({ status: "Signed in", created: false, linked: false })) {
  const calls: Call[] = [];
  vi.stubGlobal("fetch", vi.fn(async (url: string, init?: RequestInit) => {
    const body = init?.body ? JSON.parse(String(init.body)) : undefined; calls.push({ url, body });
    if (url.endsWith("/signup-config")) return Response.json(config);
    if (url.endsWith("/account/google")) return google(body);
    return Response.json({ status: "ok" });
  }));
  return calls;
}
const signIn = (seen: ReturnType<typeof fakeGoogle>, credential = "google-id-token") => act(() => { seen.init!.callback({ credential }); });

beforeEach(() => { push.mockReset(); });
afterEach(() => { vi.unstubAllGlobals(); delete window.google; });

describe("Sign in with Google on the sign-in and sign-up pages", () => {
  it("draws Google's button, offers One Tap and signs in to the account", async () => {
    const seen = fakeGoogle(), calls = server({ invite_required: false, google_client_id: "cid.apps.googleusercontent.com" });
    render(<AuthForm />);
    expect(await screen.findByText("Google's button")).toBeTruthy();
    expect(screen.getByRole("separator").textContent).toBe("or use your email");
    expect(seen.init).toMatchObject({ client_id: "cid.apps.googleusercontent.com", context: "signin", use_fedcm_for_prompt: true, auto_select: false });
    expect(seen.buttons[0]).toMatchObject({ text: "signin_with", shape: "pill", locale: "en" });
    expect(seen.prompts).toBe(1);
    await signIn(seen);
    await waitFor(() => expect(push).toHaveBeenCalledWith("/account"));
    expect(calls.find(c => c.url === "/api/account/google")?.body).toEqual({ credential: "google-id-token", language_code: "en" });
  });

  it("a new account goes to onboarding, and in the closed beta the invite code is needed first", async () => {
    const seen = fakeGoogle(), calls = server({ invite_required: true, google_client_id: "cid" }, () => Response.json({ status: "Signed in", created: true, linked: false }));
    render(<AuthForm signup />);
    await screen.findByText("Google's button");
    expect(seen.init?.context).toBe("signup"); expect(seen.buttons[0].text).toBe("signup_with");
    await signIn(seen);
    expect((await screen.findByRole("alert")).textContent).toBe("Enter your invite code first, then continue with Google.");
    expect(calls.some(c => c.url === "/api/account/google")).toBe(false);
    await userEvent.type(screen.getByLabelText(/Invite code/), "TC-ABCD-EFGH");
    await signIn(seen);
    await waitFor(() => expect(push).toHaveBeenCalledWith("/onboarding"));
    expect(calls.find(c => c.url === "/api/account/google")?.body).toMatchObject({ invite_code: "TC-ABCD-EFGH" });
  });

  it("shows the server's words when Google's sign-in is refused, and stays on the page", async () => {
    const seen = fakeGoogle();
    server({ google_client_id: "cid" }, () => Response.json({ error: "This account has been closed." }, { status: 403 }));
    render(<AuthForm />);
    await screen.findByText("Google's button");
    await signIn(seen);
    expect((await screen.findByRole("alert")).textContent).toBe("This account has been closed.");
    expect(push).not.toHaveBeenCalled();
  });

  it("without a client ID there is no Google button, only email and password", async () => {
    const seen = fakeGoogle(), calls = server({ invite_required: false, google_client_id: null });
    render(<AuthForm />);
    await waitFor(() => expect(calls.some(c => c.url.endsWith("/signup-config"))).toBe(true));
    expect(screen.queryByRole("separator")).toBeNull(); expect(seen.init).toBeNull();
    expect(screen.getByRole("button", { name: "Sign in" })).toBeTruthy();
  });

  it("says so when Google's script can't load, and the form still works", async () => {
    server({ google_client_id: "cid" });
    render(<AuthForm />);
    await waitFor(() => expect(document.querySelector(`script[src="${GIS_SRC}"]`)).toBeTruthy());
    act(() => { document.querySelector(`script[src="${GIS_SRC}"]`)!.dispatchEvent(new Event("error")); });
    expect(await screen.findByText(/Google sign-in could not load/)).toBeTruthy();
    expect(document.querySelector(`script[src="${GIS_SRC}"]`)).toBeNull();       // removed, so a later visit tries again
  });
});

describe("helpers", () => {
  it("speaks the app's language and keeps the button within Google's sizes", async () => {
    expect(googleLocale("hi")).toBe("hi"); expect(googleLocale("pt")).toBe("pt-BR");
    expect(buttonWidth(0)).toBe(320); expect(buttonWidth(150)).toBe(200); expect(buttonWidth(342.6)).toBe(343); expect(buttonWidth(900)).toBe(400);
    fakeGoogle(); expect(await loadGoogle()).toBe(window.google);
  });
});

describe("Me → Account → Ways to sign in", () => {
  const base: Methods = { password: true, email: "asha@tests.example.com", google_client_id: "cid", google: null };
  function account(start: Methods) {
    let now = start; const calls: Call[] = [];
    vi.stubGlobal("fetch", vi.fn(async (url: string, init?: RequestInit) => {
      const body = init?.body ? JSON.parse(String(init.body)) : undefined; calls.push({ url, body });
      if (url.endsWith("/google-link")) now = { ...now, google: { email: "asha.rao@gmail.example.com", linked_at: "2026-12-03T09:00:00Z", last_used_at: "2026-12-03T09:00:00Z" } };
      if (url.endsWith("/google-unlink")) { if (!now.password) return Response.json({ error: "Set a password first." }, { status: 400 }); now = { ...now, google: null }; }
      return Response.json(now);
    }));
    return calls;
  }

  it("links Google with Google's button and unlinks it", async () => {
    const seen = fakeGoogle(), calls = account(base), changes: Methods[] = [];
    render(<SignInMethods onChange={m => changes.push(m)} />);
    expect(await screen.findByText("Not linked")).toBeTruthy();
    expect(screen.getByText("asha@tests.example.com")).toBeTruthy();
    await screen.findByText("Google's button");
    expect(seen.init?.context).toBe("use"); expect(seen.buttons[0].text).toBe("continue_with"); expect(seen.prompts).toBe(0);   // no One Tap here
    await signIn(seen, "link-token");
    expect(await screen.findByText("Google is linked. You can now sign in with it.")).toBeTruthy();
    expect(calls.find(c => c.url === "/api/account/google-link")?.body).toEqual({ credential: "link-token" });
    expect(screen.getByText(/asha\.rao@gmail\.example\.com · last used/)).toBeTruthy();
    await userEvent.click(screen.getByRole("button", { name: "Unlink" }));
    expect(await screen.findByText("Google is unlinked. Sign in with your email and password.")).toBeTruthy();
    expect(screen.getByText("Not linked")).toBeTruthy();
    expect(changes.every(m => m.password)).toBe(true);
  });

  it("a Google-only account can't unlink its only way in and is shown how to add a password", async () => {
    fakeGoogle();
    const changes: Methods[] = [];
    account({ ...base, password: false, google: { email: "asha.rao@gmail.example.com", linked_at: null, last_used_at: null } });
    render(<SignInMethods onChange={m => changes.push(m)} />);
    expect(await screen.findByText("No password yet.")).toBeTruthy();
    expect((screen.getByRole("button", { name: "Unlink" }) as HTMLButtonElement).disabled).toBe(true);
    expect(screen.getByText(/Google is your only way in/)).toBeTruthy();
    expect(screen.getByRole("link", { name: "Set a password" }).getAttribute("href")).toBe("/forgot-password");
    expect(changes[0].password).toBe(false);                    // the account page hides "Change password"
  });

  it("says when this server has no Google sign-in", async () => {
    account({ ...base, google_client_id: null });
    render(<SignInMethods />);
    expect(await screen.findByText("Sign in with Google is not available on this server yet.")).toBeTruthy();
  });
});
