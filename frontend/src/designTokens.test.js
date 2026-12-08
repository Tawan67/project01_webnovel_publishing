import fs from "node:fs";
import path from "node:path";
import { describe, expect, it } from "vitest";

// TC-G-05: components use the semantic colour tokens from src/index.css (text-fg, bg-surface, border-line,
// bg-danger-50 …), never Tailwind palette colours, so a theme (dark mode, req_026) only changes index.css.
const PALETTE = "slate|gray|zinc|neutral|stone|red|orange|amber|yellow|lime|green|emerald|teal|cyan|sky|blue|indigo|violet|purple|fuchsia|pink|rose";
const UTILITIES = "bg|text|border|divide|ring|outline|fill|stroke|from|via|to|shadow|decoration|accent|caret|placeholder";
const RAW_COLOUR = new RegExp(`(?<![\\w-])(?:${UTILITIES})-(?:(?:${PALETTE})-\\d{2,3}|white|black)(?![\\w-])`, "g");

function sourceFiles(dir) {
  return fs.readdirSync(dir, { withFileTypes: true }).flatMap((entry) => {
    const full = path.join(dir, entry.name);
    if (entry.isDirectory()) return entry.name === "test" ? [] : sourceFiles(full);
    return /\.(jsx?|html)$/.test(entry.name) && !/\.test\./.test(entry.name) ? [full] : [];
  });
}

describe("design tokens", () => {
  it("TC-G-05 no Tailwind palette colour classes outside src/index.css", () => {
    const root = path.resolve(import.meta.dirname, "..");
    const files = [...sourceFiles(path.join(root, "src")), path.join(root, "index.html")];
    const found = files.flatMap((file) =>
      (fs.readFileSync(file, "utf8").match(RAW_COLOUR) ?? []).map((cls) => `${path.relative(root, file)}: ${cls}`));

    expect(files.length).toBeGreaterThan(30);
    expect(found).toEqual([]);
  });
});
