from django.test import TestCase, override_settings

from accounts.tests.factories import create_user, create_writer
from api.tests.files import image_file, temp_media_root, txt_file
from chapters.models import UploadBatch
from chapters.tests.factories import create_chapter
from moderation.models import BanScope
from moderation.tests.helpers import ban, client_for
from novels.tests.factories import create_novel
from social.models import Comment, Like

MEDIA = temp_media_root()


class NovelBanTests(TestCase):
    def setUp(self):
        self.novel = create_novel(create_writer())
        self.chapter = create_chapter(self.novel, 1)
        self.other_novel = create_novel(create_writer())
        self.other_chapter = create_chapter(self.other_novel, 1)

    def _assert_banned(self, response, expires_at=None):
        self.assertEqual(response.status_code, 403, response.content)
        self.assertEqual(response.json()["error"]["code"], "NOVEL_BANNED_FOR_USER")
        self.assertEqual(response.json()["error"]["details"], {"expires_at": expires_at})

    def test_tc_012_07_banned_reader_cannot_like_or_comment(self):
        """TC-012-07: a user with a per-novel ban likes / comments on that novel → 403 NOVEL_BANNED_FOR_USER."""
        reader = create_user()
        ban(reader, BanScope.NOVEL, novel=self.novel)
        client = client_for(reader)

        self._assert_banned(client.put(f"/api/v1/novels/{self.novel.id}/like/"))
        self._assert_banned(client.post(f"/api/v1/chapters/{self.chapter.id}/comments/", {"body": "hi"}, format="json"))

        self.assertFalse(Like.objects.exists())
        self.assertFalse(Comment.objects.exists())

    def test_tc_013_05_banned_user_cannot_read_or_write_that_novel(self):
        """TC-013-05: read, like, comment, add chapter → 403 for that novel; other novels unaffected."""
        writer = self.novel.writer
        timed = ban(writer, BanScope.NOVEL, novel=self.novel, days=7)
        expires = timed.expires_at.isoformat().replace("+00:00", "Z")
        client = client_for(writer)

        self._assert_banned(client.get(f"/api/v1/chapters/{self.chapter.id}/"), expires)
        self._assert_banned(client.put(f"/api/v1/novels/{self.novel.id}/like/"), expires)
        self._assert_banned(client.post(f"/api/v1/chapters/{self.chapter.id}/comments/", {"body": "x"}, format="json"), expires)
        self._assert_banned(client.post(f"/api/v1/novels/{self.novel.id}/chapters/",
                                        {"title": "New", "content_html": "<p>x</p>"}, format="json"), expires)

        self.assertEqual(client.get(f"/api/v1/chapters/{self.other_chapter.id}/").status_code, 200)
        self.assertEqual(client.put(f"/api/v1/novels/{self.other_novel.id}/like/").status_code, 200)
        self.assertEqual(self.novel.chapters.count(), 1)

    @override_settings(MEDIA_ROOT=MEDIA.name)
    def test_tc_013_18_every_entry_point_of_the_novel_is_closed(self):
        """TC-013-18: novel page, chapter list, comments list, cover, Mode 2 batch → 403 with expires_at."""
        writer = self.novel.writer
        batch = UploadBatch.objects.create(novel=self.novel, created_by=writer)
        ban(writer, BanScope.NOVEL, novel=self.novel)
        client = client_for(writer)

        self._assert_banned(client.get(f"/api/v1/novels/{self.novel.id}/"))
        self._assert_banned(client.patch(f"/api/v1/novels/{self.novel.id}/", {"title": "x"}, format="json"))
        self._assert_banned(client.get(f"/api/v1/novels/{self.novel.id}/chapters/"))
        self._assert_banned(client.get(f"/api/v1/chapters/{self.chapter.id}/comments/"))
        self._assert_banned(client.put(f"/api/v1/novels/{self.novel.id}/cover/", {"file": image_file()}, format="multipart"))
        self._assert_banned(client.post(f"/api/v1/novels/{self.novel.id}/batches/", {"files": [txt_file("ch1.txt", "Hello")]}, format="multipart"))
        self._assert_banned(client.get(f"/api/v1/batches/{batch.id}/"))

    def test_lifted_novel_ban_restores_access(self):
        reader = create_user()
        novel_ban = ban(reader, BanScope.NOVEL, novel=self.novel)
        client_for(create_user(is_admin=True)).post(f"/api/v1/admin/bans/{novel_ban.id}/lift/")

        self.assertEqual(client_for(reader).get(f"/api/v1/chapters/{self.chapter.id}/").status_code, 200)

    def test_novel_ban_does_not_block_the_email(self):
        reader = create_user()

        client_for(create_user(is_admin=True)).post("/api/v1/admin/bans/", {
            "user_id": reader.id, "scope": "NOVEL", "novel_id": self.novel.id, "reason": "", "duration_days": None,
        }, format="json")

        self.assertEqual(client_for(reader).get("/api/v1/me/").status_code, 200)
        from moderation.models import BlockedEmail
        self.assertFalse(BlockedEmail.objects.exists())
