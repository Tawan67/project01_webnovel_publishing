from django.test import SimpleTestCase

from chapters.sanitize import sanitize_chapter_html


class SanitizeTests(SimpleTestCase):
    def test_tc_004_02_dangerous_html_is_removed(self):
        """TC-004-02: <script>, on* handlers, <iframe> and external images are removed."""
        dirty = (
            '<p onclick="steal()">Hi<script>alert(1)</script></p>'
            '<iframe src="https://evil.example"></iframe>'
            '<img src="https://evil.example/x.png" onerror="alert(1)">'
            '<img src="//evil.example/y.png">'
            '<p style="color:red">styled</p>'
            '<a href="javascript:alert(1)">link</a>'
        )

        clean = sanitize_chapter_html(dirty)

        for bad in ["script", "alert", "onclick", "onerror", "iframe", "evil.example", "style=", "javascript:", "<a"]:
            with self.subTest(bad=bad):
                self.assertNotIn(bad, clean)
        self.assertIn("<p>Hi</p>", clean)
        self.assertIn("<p>styled</p>", clean)

    def test_tc_004_02_allowed_tags_are_kept(self):
        """TC-004-02: p, br, strong, em, u, h2, h3, blockquote, hr and own img are kept."""
        html = (
            "<h2>Title</h2><h3>Sub</h3><p>A<br><strong>b</strong><em>c</em><u>d</u></p>"
            "<blockquote>q</blockquote><hr>"
            '<img src="/media/chapters/88.webp" alt="map" data-image-id="88">'
        )

        clean = sanitize_chapter_html(html)

        for tag in ["<h2>", "<h3>", "<p>", "<br>", "<strong>", "<em>", "<u>", "<blockquote>", "<hr>"]:
            with self.subTest(tag=tag):
                self.assertIn(tag, clean)
        self.assertIn('src="/media/chapters/88.webp"', clean)
        self.assertIn('data-image-id="88"', clean)
