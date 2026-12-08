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

// TC-G-06: every text / background pair the components use passes WCAG AA (4.5:1), and borders that show
// where a control is pass 3:1 (DESIGN.md §2.1). Values are read from the theme in src/index.css.
function themeColours() {
  const css = fs.readFileSync(path.resolve(import.meta.dirname, "index.css"), "utf8");
  const theme = css.slice(css.indexOf("@theme"));
  return Object.fromEntries([...theme.matchAll(/--color-([\w-]+):\s*(#[0-9a-f]{6})/gi)].map((m) => [m[1], m[2]]));
}

function luminance(hex) {
  const [r, g, b] = [1, 3, 5].map((i) => parseInt(hex.slice(i, i + 2), 16) / 255)
    .map((c) => (c <= 0.04045 ? c / 12.92 : ((c + 0.055) / 1.055) ** 2.4));
  return 0.2126 * r + 0.7152 * g + 0.0722 * b;
}

function contrast(a, b) {
  const [hi, lo] = [luminance(a), luminance(b)].sort((x, y) => y - x);
  return (hi + 0.05) / (lo + 0.05);
}

const TEXT_PAIRS = [
  ...["fg", "fg-soft", "fg-body", "fg-muted", "fg-subtle", "brand-600", "brand-700", "danger-600", "danger-700", "success-700"]
    .flatMap((fg) => ["surface", "canvas", "surface-muted"].map((bg) => [fg, bg])),
  ["on-brand", "brand-600"], ["on-brand", "brand-700"],
  ["brand-700", "brand-50"], ["brand-700", "brand-100"], ["fg", "brand-100"],
  ["danger-700", "danger-50"], ["warning-800", "warning-50"], ["info-900", "info-50"],
];
const BORDER_PAIRS = [["line-strong", "surface"], ["danger-300", "surface"], ["danger-500", "surface"], ["brand-600", "canvas"]];

describe("design tokens", () => {
  it("TC-G-06 text and control borders meet WCAG AA contrast", () => {
    const colours = themeColours();
    const failures = [...TEXT_PAIRS.map((p) => [...p, 4.5]), ...BORDER_PAIRS.map((p) => [...p, 3])]
      .map(([fg, bg, min]) => {
        expect(colours[fg], `--color-${fg}`).toBeDefined();
        expect(colours[bg], `--color-${bg}`).toBeDefined();
        const ratio = contrast(colours[fg], colours[bg]);
        return ratio < min ? `${fg} on ${bg}: ${ratio.toFixed(2)} < ${min}` : null;
      })
      .filter(Boolean);

    expect(failures).toEqual([]);
  });

  it("TC-G-05 no Tailwind palette colour classes outside src/index.css", () => {
    const root = path.resolve(import.meta.dirname, "..");
    const files = [...sourceFiles(path.join(root, "src")), path.join(root, "index.html")];
    const found = files.flatMap((file) =>
      (fs.readFileSync(file, "utf8").match(RAW_COLOUR) ?? []).map((cls) => `${path.relative(root, file)}: ${cls}`));

    expect(files.length).toBeGreaterThan(30);
    expect(found).toEqual([]);
  });
});
