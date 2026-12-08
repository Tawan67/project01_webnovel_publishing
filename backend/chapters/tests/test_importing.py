"""req_005 — converting uploaded files to chapters (TC-005-04) and natural sort (TC-005-06)."""

from django.test import SimpleTestCase

from api.tests.files import docx_file, txt_file
from chapters.importing import natural_key, read_chapter_file


class ReadChapterFileTests(SimpleTestCase):
    def test_tc_005_04_docx_one_p_per_paragraph(self):
        """TC-005-04: one <p> per non-empty paragraph."""
        title, html = read_chapter_file(docx_file("Chapter 7.docx", ["First", "", "Second <b>x</b>"]))

        self.assertEqual(title, "Chapter 7")
        self.assertEqual(html, "<p>First</p><p>Second &lt;b&gt;x&lt;/b&gt;</p>")

    def test_tc_005_04_utf8_txt_keeps_thai_text(self):
        """TC-005-04: UTF-8 .txt (with BOM, CRLF line ends) with Thai text is unchanged."""
        text = "﻿ตอนที่ 2: ถูกสาวแกลสารภาพรัก\r\n\r\nเธอเป็นคนสวยมาก"

        title, html = read_chapter_file(txt_file("n3918hk_ตอนที่_002.txt", text))

        self.assertEqual(title, "n3918hk_ตอนที่_002")
        self.assertEqual(html, "<p>ตอนที่ 2: ถูกสาวแกลสารภาพรัก</p><p>เธอเป็นคนสวยมาก</p>")


class NaturalSortTests(SimpleTestCase):
    def test_tc_005_06_numbers_sorted_by_value(self):
        names = ["Ch 10.txt", "ch 2.txt", "Ch 1.docx", "ตอนที่_030.txt", "ตอนที่_004.txt"]

        self.assertEqual(sorted(names, key=natural_key),
                         ["Ch 1.docx", "ch 2.txt", "Ch 10.txt", "ตอนที่_004.txt", "ตอนที่_030.txt"])
