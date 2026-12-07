import { describe, expect, it } from "vitest";
import { formatDate } from "./formatDate.js";

describe("formatDate", () => {
  it("TC-G-03 shows UTC times in Thai time (UTC+7)", () => {
    expect(formatDate("2026-12-07T13:00:00Z")).toBe("7 Dec 2026, 20:00");
  });

  it("TC-G-03 crosses midnight correctly", () => {
    expect(formatDate("2026-12-07T18:30:00Z")).toBe("8 Dec 2026, 01:30");
  });

  it("returns an empty string for null", () => {
    expect(formatDate(null)).toBe("");
  });
});
