// The page being opened starts downloading with the translations (src/routes.tsx, production only). It must find the same page the
// router will show, for plain addresses, a trailing slash and addresses with an id, and nothing for an unknown address.
import { describe, it, expect } from "vitest";
import { pageFor, routes } from "@/routes";

const paths = routes[0].children!.map(r => r.path).filter((p): p is string => !!p && p !== "*");

describe("starting the opened page early", () => {
  it("finds a page for every route", () => { for (const path of paths) expect(pageFor(path.replace(/:\w+/g, "abc123")), path).toBeTypeOf("function"); });
  it("matches a trailing slash and ids, the same page as without", () => {
    expect(pageFor("/food/")).toBe(pageFor("/food"));
    expect(pageFor("/")).toBeTypeOf("function");
    expect(pageFor("/segments/42")).toBeTypeOf("function");
    expect(pageFor("/segments/42")).not.toBe(pageFor("/segments"));
  });
  it("finds nothing for an unknown address", () => { expect(pageFor("/no-such-page")).toBeUndefined(); expect(pageFor("/food/extra")).toBeUndefined(); });
});
