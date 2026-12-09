"""`ChapterListItem.is_read` — the "✓ Read" mark on the novel page (req_007)."""

from django.test import TestCase
from rest_framework.test import APIClient

from accounts.tests.factories import create_user, create_writer
from chapters.tests.factories import create_chapter
from novels.tests.factories import create_novel

ANON = "0123456789abcdef0123456789abcdef"
OTHER_ANON = "fedcba9876543210fedcba9876543210"


class ReadMarkTests(TestCase):
    def setUp(self):
        self.novel = create_novel(create_writer())
        self.first = create_chapter(self.novel, 1)
        self.second = create_chapter(self.novel, 2)
        self.list_url = f"/api/v1/novels/{self.novel.id}/chapters/"

    def read_marks(self, client):
        response = client.get(self.list_url)
        self.assertEqual(response.status_code, 200)
        return {chapter["id"]: chapter["is_read"] for chapter in response.json()}

    def open_first(self, client):
        self.assertEqual(client.get(f"/api/v1/chapters/{self.first.id}/").status_code, 200)

    def test_tc_007_07_signed_in_user_sees_own_reads_only(self):
        """TC-007-07: a signed-in user's opened chapter is is_read; another user sees nothing read."""
        reader = APIClient()
        reader.force_login(create_user())
        other = APIClient()
        other.force_login(create_user())
        self.assertEqual(self.read_marks(reader), {self.first.id: False, self.second.id: False})

        self.open_first(reader)

        self.assertEqual(self.read_marks(reader), {self.first.id: True, self.second.id: False})
        self.assertEqual(self.read_marks(other), {self.first.id: False, self.second.id: False})

    def test_tc_007_07_guest_reads_follow_the_anon_id_cookie(self):
        """TC-007-07: a guest's reads are found by the same anon_id; another anon_id sees nothing read."""
        guest = APIClient()
        guest.cookies["anon_id"] = ANON
        other_guest = APIClient()
        other_guest.cookies["anon_id"] = OTHER_ANON

        self.open_first(guest)

        self.assertEqual(self.read_marks(guest), {self.first.id: True, self.second.id: False})
        self.assertEqual(self.read_marks(other_guest), {self.first.id: False, self.second.id: False})

    def test_tc_007_07_guest_without_anon_id_gets_no_cookie_from_the_list(self):
        """TC-007-07: guest without anon_id → nothing read, and listing chapters does not set the cookie."""
        response = APIClient().get(self.list_url)

        self.assertEqual([chapter["is_read"] for chapter in response.json()], [False, False])
        self.assertNotIn("anon_id", response.cookies)

    def test_tc_007_07_reads_as_guest_do_not_count_for_the_account(self):
        """TC-007-07: reads made as a guest stay with the anon_id, not with an account signed in later."""
        client = APIClient()
        client.cookies["anon_id"] = ANON
        self.open_first(client)

        client.force_login(create_user())

        self.assertEqual(self.read_marks(client), {self.first.id: False, self.second.id: False})
