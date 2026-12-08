import { act, renderHook } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import { useAction } from "./useAction.js";

describe("useAction", () => {
  it("is busy while running and resolves to true on success", async () => {
    const { result } = renderHook(() => useAction());
    let finish;
    let done;

    act(() => {
      done = result.current.run(() => new Promise((resolve) => { finish = resolve; }));
    });
    expect(result.current.busy).toBe(true);
    await act(async () => {
      finish();
      expect(await done).toBe(true);
    });

    expect(result.current.busy).toBe(false);
    expect(result.current.error).toBeNull();
  });

  it("keeps the error and resolves to false when the action throws; the next run clears it", async () => {
    const { result } = renderHook(() => useAction());
    const failure = new Error("Nope");

    await act(async () => {
      expect(await result.current.run(() => Promise.reject(failure))).toBe(false);
    });
    expect(result.current.error).toBe(failure);

    await act(async () => {
      await result.current.run(async () => {});
    });
    expect(result.current.error).toBeNull();
  });
});
