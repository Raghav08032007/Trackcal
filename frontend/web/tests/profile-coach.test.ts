import { afterEach, describe, expect, it, vi } from "vitest";
import { renderHook, waitFor } from "@testing-library/react";
import { coachForSex, resetProfileCoach, useProfileCoach } from "@/lib/avatar-look";

afterEach(() => { resetProfileCoach(); vi.restoreAllMocks(); });

describe("the coach who demonstrates", () => {
  it("is the man for men and the woman for women and everyone else", () => {
    expect(coachForSex("male")).toBe("m");
    expect(coachForSex("female")).toBe("f");
    expect(coachForSex("other")).toBe("f");
    expect(coachForSex(undefined)).toBe("f");
  });
  it("comes from the profile once it loads", async () => {
    vi.doMock("@/lib/personalization", () => ({ personalRequest: async () => ({ preferences: { sex: "male" } }) }));
    const { result } = renderHook(() => useProfileCoach());
    expect(result.current).toBe("f");
    await waitFor(() => expect(result.current).toBe("m"));
    vi.doUnmock("@/lib/personalization");
  });
});
