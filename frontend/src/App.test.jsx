import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import App from "./App";

// Smoke test: proves the Vitest + Testing Library setup works.
// Replace with real component tests (named after TEST_CASES.md ids) as features are built.
describe("App", () => {
  it("renders without crashing", () => {
    render(<App />);
    expect(screen.getByRole("heading", { level: 1 })).toBeInTheDocument();
  });
});
