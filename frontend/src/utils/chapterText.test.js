import { describe, expect, it } from "vitest";
import { htmlToText, textToHtml } from "./chapterText.js";

describe("textToHtml", () => {
  it("turns blank-line separated text into paragraphs and single newlines into <br>", () => {
    expect(textToHtml("First line\nsame paragraph\n\nSecond paragraph")).toBe(
      "<p>First line<br>same paragraph</p><p>Second paragraph</p>",
    );
  });

  it("escapes HTML the writer types, so it shows as text", () => {
    expect(textToHtml('<script>alert("x")</script> & co')).toBe(
      "<p>&lt;script&gt;alert(&quot;x&quot;)&lt;/script&gt; &amp; co</p>",
    );
  });
});

describe("htmlToText", () => {
  it("is the reverse of textToHtml", () => {
    const text = "One <b>\nline two\n\nPara 2 & more";
    expect(htmlToText(textToHtml(text))).toBe(text);
  });
});
