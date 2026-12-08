import { act, renderHook } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import { useHideOnScroll } from "./useHideOnScroll.js";

function scrollTo(y) {
  act(() => {
    window.scrollY = y;
    window.dispatchEvent(new Event("scroll"));
  });
}

describe("useHideOnScroll (req_006)", () => {
  it("TC-006-10 hides when scrolling down, shows when scrolling up or near the top", () => {
    window.scrollY = 0;
    const { result } = renderHook(() => useHideOnScroll(true));
    expect(result.current).toBe(false);

    scrollTo(400);
    expect(result.current).toBe(true);

    scrollTo(396); // tiny move: no change
    expect(result.current).toBe(true);

    scrollTo(300);
    expect(result.current).toBe(false);

    scrollTo(900);
    expect(result.current).toBe(true);

    scrollTo(40); // near the top
    expect(result.current).toBe(false);
  });

  it("TC-006-10 never hides while inactive", () => {
    window.scrollY = 0;
    const { result } = renderHook(() => useHideOnScroll(false));

    scrollTo(800);

    expect(result.current).toBe(false);
  });
});
