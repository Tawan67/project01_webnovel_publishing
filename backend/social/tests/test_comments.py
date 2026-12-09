from datetime import UTC, datetime, timedelta
from unittest import mock

from django.test import TestCase
from rest_framework.test import APIClient

from accounts.tests.factories import create_admin, create_user, create_writer
from chapters.models import ChapterStatus
from chapters.tests.factories import create_chapter
from moderation.models import Ban, BanScope
from novels.models import ModerationState
from novels.tests.factories import create_novel
from social.models import Comment

NOW = datetime(2026, 12, 7, 12, 0, tzinfo=UTC)


def client_for(user):
    client = APIClient()
    client.force_login(user)
    return client


class CommentCreateTests(TestCase):
    def setUp(self):
        self.chapter = create_chapter(create_novel(create_writer()), 1)
        self.url = f"/api/v1/chapters/{self.chapter.id}/comments/"

    def test_tc_012_01_guest_cannot_comment(self):
        """TC-012-01: guest POST comment → 401 NOT_AUTHENTICATED."""
        response = APIClient().post(self.url, {"body": "Hi"}, format="json")

        self.assertEqual(response.status_code, 401)
        self.assertEqual(response.json()["error"]["code"], "NOT_AUTHENTICATED")
        self.assertEqual(Comment.objects.count(), 0)

    def test_tc_012_04_user_comments(self):
        """TC-012-04: POST /chapters/{id}/comments/ → 201 Comment."""
        user = create_user(display_name="Ploy")

        response = client_for(user).post(self.url, {"body": "  Great chapter!  "}, format="json")

        self.assertEqual(response.status_code, 201)
        data = response.json()
        self.assertEqual(data["chapter_id"], self.chapter.id)
        self.assertEqual(data["user"], {"id": user.id, "display_name": "Ploy", "avatar_url": user.avatar_url})
        self.assertEqual(data["body"], "Great chapter!")
        self.assertEqual((data["is_edited"], data["is_deleted"]), (False, False))
        self.assertEqual((data["can_edit"], data["can_delete"]), (True, True))
        self.assertTrue(data["created_at"].endswith("Z"))

    def test_tc_012_04_body_is_stored_as_plain_text(self):
        """HTML in a comment is kept as text; the frontend never renders it as HTML."""
        response = client_for(create_user()).post(self.url, {"body": "<b>hi</b>"}, format="json")

        self.assertEqual(response.json()["body"], "<b>hi</b>")

    def test_tc_012_05_body_must_be_1_to_2000_characters(self):
        """TC-012-05: empty / whitespace-only / > 2000 characters → 400."""
        client = client_for(create_user())
        for body in ["", "   ", "x" * 2001]:
            with self.subTest(length=len(body)):
                response = client.post(self.url, {"body": body}, format="json")

                self.assertEqual(response.status_code, 400)
                self.assertEqual(response.json()["error"]["code"], "VALIDATION_ERROR")
                self.assertIn("body", response.json()["error"]["details"])
        self.assertEqual(client.post(self.url, {"body": "x" * 2000}, format="json").status_code, 201)

    def test_tc_012_09_cannot_comment_on_hidden_chapters(self):
        """TC-012-09: comment on / list comments of an unpublished, banned or deleted chapter → 404."""
        novel = create_novel(create_writer())
        draft = create_chapter(novel, 1, status=ChapterStatus.DRAFT)
        banned = create_chapter(novel, 2, state=ModerationState.BANNED)
        deleted = create_chapter(novel, 3, state=ModerationState.DELETED)
        in_banned_novel = create_chapter(create_novel(create_writer(), state=ModerationState.BANNED), 1)
        client = client_for(create_user())
        for chapter in (draft, banned, deleted, in_banned_novel):
            url = f"/api/v1/chapters/{chapter.id}/comments/"
            with self.subTest(chapter=chapter.title, novel=chapter.novel_id):
                self.assertEqual(client.post(url, {"body": "Hi"}, format="json").status_code, 404)
                self.assertEqual(client.get(url).status_code, 404)
        self.assertEqual(Comment.objects.count(), 0)


class CommentListTests(TestCase):
    def test_tc_012_06_list_is_paginated_oldest_first(self):
        """TC-012-06: GET /chapters/{id}/comments/ → paginated, oldest first."""
        chapter = create_chapter(create_novel(create_writer()), 1)
        user = create_user()
        for i in (2, 0, 1):
            with mock.patch("django.utils.timezone.now", return_value=NOW + timedelta(minutes=i)):
                Comment.objects.create(chapter=chapter, user=user, body=f"c{i}")
        for i in range(3, 23):
            with mock.patch("django.utils.timezone.now", return_value=NOW + timedelta(minutes=i)):
                Comment.objects.create(chapter=chapter, user=user, body=f"c{i}")

        response = APIClient().get(f"/api/v1/chapters/{chapter.id}/comments/")

        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertEqual(data["count"], 23)
        self.assertEqual([c["body"] for c in data["results"]], [f"c{i}" for i in range(20)])
        self.assertEqual(data["next"], f"/api/v1/chapters/{chapter.id}/comments/?page=2")
        self.assertEqual((data["results"][0]["can_edit"], data["results"][0]["can_delete"]), (False, False))

    def test_comments_of_other_chapters_are_not_listed(self):
        novel = create_novel(create_writer())
        first, second = create_chapter(novel, 1), create_chapter(novel, 2)
        Comment.objects.create(chapter=second, user=create_user(), body="elsewhere")

        response = APIClient().get(f"/api/v1/chapters/{first.id}/comments/")

        self.assertEqual(response.json()["count"], 0)


class CommentDeleteTests(TestCase):
    def setUp(self):
        self.author = create_user()
        chapter = create_chapter(create_novel(create_writer()), 1)
        self.comment = Comment.objects.create(chapter=chapter, user=self.author, body="Hello")
        self.url = f"/api/v1/comments/{self.comment.id}/"
        self.list_url = f"/api/v1/chapters/{chapter.id}/comments/"

    def test_tc_018_02_other_user_cannot_delete(self):
        """TC-018-02 (DELETE): another user → 403 NOT_OWNER; the comment is unchanged."""
        for user in (create_user(), create_writer()):
            with self.subTest(role=user.active_role):
                response = client_for(user).delete(self.url)

                self.assertEqual(response.status_code, 403)
                self.assertEqual(response.json()["error"]["code"], "NOT_OWNER")
        self.comment.refresh_from_db()
        self.assertFalse(self.comment.is_deleted)

    def test_tc_018_03_author_soft_deletes(self):
        """TC-018-03: author DELETE → 204; list shows is_deleted = true, body = null; DB row kept."""
        client = client_for(self.author)

        response = client.delete(self.url)

        self.assertEqual(response.status_code, 204)
        listed = client.get(self.list_url).json()["results"][0]
        self.assertEqual((listed["is_deleted"], listed["body"]), (True, None))
        self.assertEqual((listed["can_edit"], listed["can_delete"]), (False, False))
        self.assertTrue(Comment.objects.filter(pk=self.comment.pk, body="Hello", is_deleted=True).exists())
        self.assertEqual(client.delete(self.url).status_code, 204)  # deleting again changes nothing

    def test_tc_018_04_admin_deletes_any_comment(self):
        """TC-018-04: admin DELETE any comment → 204."""
        client = client_for(create_admin())
        listed = client.get(self.list_url).json()["results"][0]
        self.assertTrue(listed["can_delete"])
        self.assertFalse(listed["can_edit"])

        with self.assertLogs("security", level="INFO") as logs:
            response = client.delete(self.url)

        self.assertEqual(response.status_code, 204)
        self.comment.refresh_from_db()
        self.assertTrue(self.comment.is_deleted)
        self.assertTrue(any("comment_deleted_by_admin" in line for line in logs.output))

    def test_guest_cannot_delete(self):
        response = APIClient().delete(self.url)

        self.assertEqual(response.status_code, 401)

    def test_unknown_comment_is_404(self):
        self.assertEqual(client_for(self.author).delete("/api/v1/comments/999999/").status_code, 404)


class CommentEditTests(TestCase):
    def setUp(self):
        self.author = create_user()
        self.novel = create_novel(create_writer())
        self.chapter = create_chapter(self.novel, 1)
        self.comment = Comment.objects.create(chapter=self.chapter, user=self.author, body="Hello")
        self.url = f"/api/v1/comments/{self.comment.id}/"
        self.client = client_for(self.author)

    def edit(self, body, client=None):
        return (client or self.client).patch(self.url, {"body": body}, format="json")

    def test_tc_018_01_author_edits_comment(self):
        """TC-018-01: author PATCH → 200, body updated (trimmed), is_edited = true; the list shows it."""
        response = self.edit("  Hello again!  ")

        self.assertEqual(response.status_code, 200)
        self.assertEqual((response.json()["body"], response.json()["is_edited"]), ("Hello again!", True))
        self.assertTrue(response.json()["can_edit"])
        listed = self.client.get(f"/api/v1/chapters/{self.chapter.id}/comments/").json()["results"][0]
        self.assertEqual((listed["body"], listed["is_edited"]), ("Hello again!", True))

    def test_tc_018_02_other_user_cannot_edit(self):
        """TC-018-02 (PATCH): another user → 403 NOT_OWNER; the comment is unchanged."""
        response = self.edit("Hacked", client=client_for(create_user()))

        self.assertEqual(response.status_code, 403)
        self.assertEqual(response.json()["error"]["code"], "NOT_OWNER")
        self.comment.refresh_from_db()
        self.assertEqual((self.comment.body, self.comment.is_edited), ("Hello", False))

    def test_tc_018_05_admin_cannot_edit_someone_elses_comment(self):
        """TC-018-05: admin PATCH another user's comment → 403 NOT_OWNER."""
        response = self.edit("Moderated", client=client_for(create_admin()))

        self.assertEqual(response.status_code, 403)
        self.assertEqual(response.json()["error"]["code"], "NOT_OWNER")

    def test_tc_018_06_invalid_body_is_rejected(self):
        """TC-018-06: empty / spaces only / 2001 characters → 400 VALIDATION_ERROR (details.body)."""
        for body in ("", "   ", "x" * 2001):
            with self.subTest(length=len(body)):
                response = self.edit(body)

                self.assertEqual(response.status_code, 400)
                self.assertEqual(response.json()["error"]["code"], "VALIDATION_ERROR")
                self.assertIn("body", response.json()["error"]["details"])
        self.comment.refresh_from_db()
        self.assertEqual(self.comment.body, "Hello")

    def test_tc_018_06_same_text_is_not_marked_edited(self):
        """TC-018-06: sending the same text → 200, is_edited stays false."""
        response = self.edit(" Hello ")

        self.assertEqual(response.status_code, 200)
        self.assertFalse(response.json()["is_edited"])

    def test_tc_018_06_deleted_comment_is_404(self):
        """TC-018-06: editing a deleted comment → 404."""
        self.comment.soft_delete()

        self.assertEqual(self.edit("Back").status_code, 404)

    def test_tc_018_06_hidden_chapter_is_404(self):
        """TC-018-06: the chapter was banned → 404 (same rules as posting)."""
        self.chapter.state = ModerationState.BANNED
        self.chapter.save()

        self.assertEqual(self.edit("Still here?").status_code, 404)

    def test_tc_018_06_author_banned_from_novel_gets_403(self):
        """TC-018-06: the author is banned from the novel → 403 NOVEL_BANNED_FOR_USER."""
        Ban.objects.create(user=self.author, scope=BanScope.NOVEL, novel=self.novel)

        response = self.edit("Let me in")

        self.assertEqual(response.status_code, 403)
        self.assertEqual(response.json()["error"]["code"], "NOVEL_BANNED_FOR_USER")

    def test_guest_cannot_edit(self):
        self.assertEqual(self.edit("x", client=APIClient()).status_code, 401)
