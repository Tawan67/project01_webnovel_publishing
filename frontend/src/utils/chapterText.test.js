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

describe("images in editor text (req_010)", () => {
  const URL = "/media/chapters/0a1b2c3d4e5f6a7b.webp";

  it("an [image: …] paragraph becomes an <img> of our own media", () => {
    expect(textToHtml(`Before\n\n[image: ${URL}]\n\nAfter`)).toBe(
      `<p>Before</p><img src="${URL}" alt=""><p>After</p>`,
    );
  });

  it("other URLs in the marker stay plain text", () => {
    expect(textToHtml("[image: https://evil.example/x.png]")).toBe("<p>[image: https://evil.example/x.png]</p>");
  });

  it("htmlToText turns images back into markers, also inside a <p>", () => {
    expect(htmlToText(`<p>Before</p><img src="${URL}" data-image-id="8"><p>A<img src="${URL}">B</p>`)).toBe(
      `Before\n\n[image: ${URL}]\n\nA\n\n[image: ${URL}]\n\nB`,
    );
  });
});
