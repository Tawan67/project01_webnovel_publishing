"""req_024: users report novels / chapters / comments; admins review the queue."""

from unittest.mock import patch

from django.core.cache import cache
from django.test import TestCase, override_settings
from rest_framework.test import APIClient
from rest_framework.throttling import SimpleRateThrottle

from accounts.tests.factories import create_admin, create_user, create_writer
from chapters.models import ChapterStatus
from chapters.tests.factories import create_chapter
from moderation.models import BanScope, Report, ReportStatus
from moderation.tests.helpers import ban, client_for
from novels.models import ModerationState
from novels.tests.factories import create_novel
from social.models import Comment

URL = "/api/v1/reports/"


class ReportTestData(TestCase):
    def setUp(self):
        self.writer = create_writer(display_name="Mira")
        self.novel = create_novel(self.writer, title="Dark Magic Academy")
        self.chapter = create_chapter(self.novel, 12, title="Chapter 12 — The Exam")
        self.commenter = create_user(display_name="Troll")
        self.comment = Comment.objects.create(chapter=self.chapter, user=self.commenter, body="Spam spam spam")
        self.reporter = create_user(display_name="Ploy")
        self.client = client_for(self.reporter)

    def report(self, target_type, target_id, reason="Copied from another site", client=None):
        return (client or self.client).post(
            URL, {"target_type": target_type, "target_id": target_id, "reason": reason}, format="json")


class CreateReportTests(ReportTestData):
    def test_tc_024_01_user_reports_novel_chapter_and_comment(self):
        """TC-024-01: user reports a NOVEL, CHAPTER, COMMENT → 201, status OPEN."""
        for target_type, target_id in (("NOVEL", self.novel.id), ("CHAPTER", self.chapter.id),
                                       ("COMMENT", self.comment.id)):
            with self.subTest(target_type=target_type):
                response = self.report(target_type, target_id)

                self.assertEqual(response.status_code, 201)
                self.assertEqual(set(response.json()), {"id", "status", "created_at"})
                self.assertEqual(response.json()["status"], "OPEN")
                report = Report.objects.get(pk=response.json()["id"])
                self.assertEqual((report.reporter, report.target_type, report.target_id),
                                 (self.reporter, target_type, target_id))

    def test_tc_024_02_guest_gets_401(self):
        """TC-024-02: guest reports → 401."""
        response = self.report("NOVEL", self.novel.id, client=APIClient())

        self.assertEqual(response.status_code, 401)
        self.assertEqual(response.json()["error"]["code"], "NOT_AUTHENTICATED")
        self.assertFalse(Report.objects.exists())

    def test_tc_024_03_unknown_target_or_type_returns_400(self):
        """TC-024-03: unknown target_id or invalid target_type → 400."""
        for target_type, target_id in (("NOVEL", 999999), ("CHAPTER", 999999), ("COMMENT", 999999),
                                       ("USER", self.reporter.id), ("NOVEL", "abc")):
            with self.subTest(target_type=target_type, target_id=target_id):
                response = self.report(target_type, target_id)

                self.assertEqual(response.status_code, 400)
                self.assertEqual(response.json()["error"]["code"], "VALIDATION_ERROR")
        self.assertFalse(Report.objects.exists())

    def test_tc_024_06_one_open_report_per_user_per_item(self):
        """TC-024-06: second report while OPEN → 409 REPORT_ALREADY_OPEN; after it is resolved → 201."""
        first = self.report("CHAPTER", self.chapter.id)
        again = self.report("CHAPTER", self.chapter.id, reason="Still copied")
        other_user = self.report("CHAPTER", self.chapter.id, client=client_for(create_user()))
        Report.objects.get(pk=first.json()["id"]).resolve(create_admin(), ReportStatus.DISMISSED)
        after_resolve = self.report("CHAPTER", self.chapter.id)

        self.assertEqual(first.status_code, 201)
        self.assertEqual(again.status_code, 409)
        self.assertEqual(again.json()["error"]["code"], "REPORT_ALREADY_OPEN")
        self.assertEqual(other_user.status_code, 201)
        self.assertEqual(after_resolve.status_code, 201)

    def test_tc_024_07_reason_must_be_1_to_500_characters(self):
        """TC-024-07: empty / spaces-only / 501-character reason → 400; reason is trimmed."""
        for reason in ("", "   ", "x" * 501):
            with self.subTest(length=len(reason)):
                response = self.report("NOVEL", self.novel.id, reason=reason)

                self.assertEqual(response.status_code, 400)
                self.assertEqual(response.json()["error"]["code"], "VALIDATION_ERROR")
                self.assertIn("reason", response.json()["error"]["details"])
        ok = self.report("NOVEL", self.novel.id, reason="  " + "y" * 500 + "  ")

        self.assertEqual(ok.status_code, 201)
        self.assertEqual(Report.objects.get().reason, "y" * 500)

    def test_tc_024_09_hidden_targets_look_unknown(self):
        """TC-024-09: deleted / banned novel, unpublished / banned chapter, deleted comment, site-banned
        writer's content → 400 VALIDATION_ERROR."""
        deleted_novel = create_novel(self.writer, state=ModerationState.DELETED)
        banned_novel = create_novel(self.writer, state=ModerationState.BANNED)
        draft = create_chapter(self.novel, 13, status=ChapterStatus.DRAFT)
        banned_chapter = create_chapter(self.novel, 14, state=ModerationState.BANNED)
        in_banned_novel = create_chapter(banned_novel, 1)
        deleted_comment = Comment.objects.create(chapter=self.chapter, user=self.commenter, body="x", is_deleted=True)
        site_banned = create_writer()
        hidden_writer_novel = create_novel(site_banned)
        hidden_writer_chapter = create_chapter(hidden_writer_novel, 1)
        ban(site_banned, BanScope.SITE)
        site_banned_commenter = create_user()
        hidden_comment = Comment.objects.create(chapter=self.chapter, user=site_banned_commenter, body="x")
        ban(site_banned_commenter, BanScope.SITE)

        for target_type, target in (
            ("NOVEL", deleted_novel), ("NOVEL", banned_novel), ("NOVEL", hidden_writer_novel),
            ("CHAPTER", draft), ("CHAPTER", banned_chapter), ("CHAPTER", in_banned_novel),
            ("CHAPTER", hidden_writer_chapter), ("COMMENT", deleted_comment), ("COMMENT", hidden_comment),
        ):
            with self.subTest(target_type=target_type, id=target.id):
                response = self.report(target_type, target.id)

                self.assertEqual(response.status_code, 400)
                self.assertEqual(response.json()["error"]["code"], "VALIDATION_ERROR")
        self.assertFalse(Report.objects.exists())

    def test_server_owned_fields_are_ignored(self):
        """req_028 A01: status / reporter / resolved_at cannot be set by the reporter."""
        victim = create_user()
        response = self.client.post(URL, {"target_type": "NOVEL", "target_id": self.novel.id, "reason": "x",
                                          "status": "RESOLVED", "reporter": victim.id,
                                          "resolved_at": "2026-01-01T00:00:00Z"}, format="json")
        report = Report.objects.get(pk=response.json()["id"])

        self.assertEqual((report.status, report.reporter, report.resolved_at), ("OPEN", self.reporter, None))


@override_settings(CACHES={"default": {"BACKEND": "django.core.cache.backends.locmem.LocMemCache"}})
@patch.object(SimpleRateThrottle, "THROTTLE_RATES", {"anon": "100/min", "user": "100/min", "report": "10/hour"})
class ReportRateLimitTests(ReportTestData):
    def setUp(self):
        super().setUp()
        cache.clear()

    def test_tc_024_08_eleventh_report_in_an_hour_is_throttled(self):
        """TC-024-08: 11th report by one user within an hour → 429 THROTTLED; another user still reports."""
        novels = [create_novel(self.writer) for _ in range(11)]
        statuses = [self.report("NOVEL", novel.id).status_code for novel in novels]
        other = self.report("NOVEL", novels[-1].id, client=client_for(create_user()))

        self.assertEqual(statuses, [201] * 10 + [429])
        self.assertEqual(other.status_code, 201)
        self.assertEqual(Report.objects.filter(reporter=self.reporter).count(), 10)


class AdminReportQueueTests(ReportTestData):
    def setUp(self):
        super().setUp()
        self.admin_user = create_admin()
        self.admin = client_for(self.admin_user)

    def make(self, target_type, target_id, **fields):
        return Report.objects.create(reporter=self.reporter, target_type=target_type, target_id=target_id,
                                     reason="Bad", **fields)

    def test_tc_024_04_admin_lists_reports_with_filters_and_preview(self):
        """TC-024-04: GET /admin/reports/?status=OPEN&target_type=COMMENT → filtered list with target_preview."""
        on_comment = self.make("COMMENT", self.comment.id)
        self.make("CHAPTER", self.chapter.id)
        self.make("COMMENT", self.comment.id, status=ReportStatus.DISMISSED)

        response = self.admin.get("/api/v1/admin/reports/?status=OPEN&target_type=COMMENT")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["count"], 1)
        row = response.json()["results"][0]
        self.assertEqual(row["id"], on_comment.id)
        self.assertEqual(row["reporter"]["display_name"], "Ploy")
        self.assertEqual(row["target_preview"], "Troll: Spam spam spam — Chapter 12 — The Exam")
        self.assertEqual(row["target_state"], "ACTIVE")
        self.assertEqual(row["target_link"], {"novel_id": self.novel.id, "chapter_id": self.chapter.id})
        self.assertEqual((row["status"], row["resolved_at"]), ("OPEN", None))

    def test_tc_024_04_list_is_newest_first_and_unfiltered_by_default(self):
        older = self.make("NOVEL", self.novel.id)
        newer = self.make("CHAPTER", self.chapter.id)

        rows = self.admin.get("/api/v1/admin/reports/").json()["results"]

        self.assertEqual([row["id"] for row in rows], [newer.id, older.id])
        self.assertEqual(rows[0]["target_preview"], "Chapter 12 — The Exam (Dark Magic Academy)")
        self.assertEqual(rows[1]["target_link"], {"novel_id": self.novel.id, "chapter_id": None})

    def test_tc_024_05_admin_resolves_or_dismisses(self):
        """TC-024-05: resolve as RESOLVED / DISMISSED → resolved_at set; non-admin → 403."""
        for new_status in ("RESOLVED", "DISMISSED"):
            with self.subTest(status=new_status):
                report = self.make("NOVEL", create_novel(self.writer).id)

                response = self.admin.post(f"/api/v1/admin/reports/{report.id}/resolve/", {"status": new_status},
                                           format="json")

                self.assertEqual(response.status_code, 200)
                self.assertEqual(response.json()["status"], new_status)
                self.assertIsNotNone(response.json()["resolved_at"])
                report.refresh_from_db()
                self.assertEqual((report.status, report.resolved_by), (new_status, self.admin_user))
        report = self.make("CHAPTER", self.chapter.id)
        denied = self.client.post(f"/api/v1/admin/reports/{report.id}/resolve/", {"status": "RESOLVED"},
                                  format="json")

        self.assertEqual(denied.status_code, 403)
        self.assertEqual(denied.json()["error"]["code"], "ADMIN_REQUIRED")

    def test_tc_024_05_resolve_rejects_bad_status_and_unknown_report(self):
        report = self.make("NOVEL", self.novel.id)

        bad = self.admin.post(f"/api/v1/admin/reports/{report.id}/resolve/", {"status": "OPEN"}, format="json")
        missing = self.admin.post("/api/v1/admin/reports/999999/resolve/", {"status": "RESOLVED"}, format="json")

        self.assertEqual(bad.status_code, 400)
        self.assertEqual(missing.status_code, 404)

    def test_tc_024_10_resolving_a_closed_report_returns_409(self):
        """TC-024-10: resolve a report that is not OPEN → 409 REPORT_NOT_OPEN; resolved_at unchanged."""
        report = self.make("NOVEL", self.novel.id)
        self.admin.post(f"/api/v1/admin/reports/{report.id}/resolve/", {"status": "RESOLVED"}, format="json")
        report.refresh_from_db()
        first_resolved_at = report.resolved_at

        response = self.admin.post(f"/api/v1/admin/reports/{report.id}/resolve/", {"status": "DISMISSED"},
                                   format="json")

        self.assertEqual(response.status_code, 409)
        self.assertEqual(response.json()["error"]["code"], "REPORT_NOT_OPEN")
        report.refresh_from_db()
        self.assertEqual((report.status, report.resolved_at), ("RESOLVED", first_resolved_at))

    def test_tc_024_11_reports_stay_listed_after_target_is_hidden(self):
        """TC-024-11: target banned / deleted → still listed with preview, target_state and target_link."""
        on_novel = self.make("NOVEL", self.novel.id)
        on_chapter = self.make("CHAPTER", self.chapter.id)
        on_comment = self.make("COMMENT", self.comment.id)
        gone = self.make("CHAPTER", 999999)
        self.admin.post(f"/api/v1/admin/novels/{self.novel.id}/ban/", {}, format="json")
        self.admin.delete(f"/api/v1/admin/chapters/{self.chapter.id}/")
        self.admin.delete(f"/api/v1/comments/{self.comment.id}/")

        rows = {row["id"]: row for row in self.admin.get("/api/v1/admin/reports/").json()["results"]}

        self.assertEqual((rows[on_novel.id]["target_state"], rows[on_novel.id]["target_preview"]),
                         ("BANNED", "Dark Magic Academy"))
        self.assertEqual(rows[on_chapter.id]["target_state"], "DELETED")
        self.assertEqual(rows[on_chapter.id]["target_link"], {"novel_id": self.novel.id,
                                                              "chapter_id": self.chapter.id})
        self.assertEqual(rows[on_comment.id]["target_state"], "DELETED")
        self.assertIn("Spam spam spam", rows[on_comment.id]["target_preview"])
        self.assertEqual(rows[gone.id]["target_state"], "DELETED")
        self.assertEqual(rows[gone.id]["target_link"], {"novel_id": None, "chapter_id": None})

    def test_report_list_queries_do_not_grow_with_rows(self):
        """Targets of a page are loaded in one query per type (no N+1)."""
        for i in range(3):
            novel = create_novel(self.writer)
            chapter = create_chapter(novel, 1)
            comment = Comment.objects.create(chapter=chapter, user=self.commenter, body=f"c{i}")
            self.make("NOVEL", novel.id)
            self.make("CHAPTER", chapter.id)
            self.make("COMMENT", comment.id)
        self.admin.get("/api/v1/admin/reports/")  # warm up the session / user lookups

        with self.assertNumQueries(8):  # session, user, ban check, count, page, novels, chapters, comments
            self.admin.get("/api/v1/admin/reports/")
