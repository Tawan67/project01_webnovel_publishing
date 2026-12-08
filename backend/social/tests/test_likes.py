from django.test import TestCase
from rest_framework.test import APIClient

from accounts.tests.factories import create_user, create_writer
from novels.models import ModerationState, Novel
from novels.tests.factories import create_novel
from social.models import Like


def client_for(user):
    client = APIClient()
    client.force_login(user)
    return client


class LikeTests(TestCase):
    def setUp(self):
        self.novel = create_novel(create_writer())
        self.url = f"/api/v1/novels/{self.novel.id}/like/"

    def test_tc_012_01_guest_cannot_like(self):
        """TC-012-01: guest PUT / DELETE like → 401 NOT_AUTHENTICATED."""
        for method in ("put", "delete"):
            with self.subTest(method=method):
                response = getattr(APIClient(), method)(self.url)

                self.assertEqual(response.status_code, 401)
                self.assertEqual(response.json()["error"]["code"], "NOT_AUTHENTICATED")
        self.assertEqual(Like.objects.count(), 0)

    def test_tc_012_02_like_twice_counts_once(self):
        """TC-012-02: like, like again → is_liked = true, total_likes +1 once only."""
        client = client_for(create_user())

        first = client.put(self.url)
        second = client.put(self.url)

        self.assertEqual(first.status_code, 200)
        self.assertEqual(first.json(), {"is_liked": True, "total_likes": 1})
        self.assertEqual(second.json(), {"is_liked": True, "total_likes": 1})
        self.assertEqual(Like.objects.filter(novel=self.novel).count(), 1)
        self.novel.refresh_from_db()
        self.assertEqual(self.novel.total_likes, 1)

    def test_tc_012_02_likes_from_two_users_add_up(self):
        client_for(create_user()).put(self.url)

        response = client_for(create_user()).put(self.url)

        self.assertEqual(response.json()["total_likes"], 2)

    def test_tc_012_03_unlike_twice_counts_once(self):
        """TC-012-03: unlike, unlike again → is_liked = false, total_likes −1 once only."""
        user = create_user()
        client_for(create_user()).put(self.url)  # someone else's like stays
        client = client_for(user)
        client.put(self.url)

        first = client.delete(self.url)
        second = client.delete(self.url)

        self.assertEqual(first.status_code, 200)
        self.assertEqual(first.json(), {"is_liked": False, "total_likes": 1})
        self.assertEqual(second.json(), {"is_liked": False, "total_likes": 1})
        self.assertFalse(Like.objects.filter(user=user).exists())

    def test_tc_012_09_hidden_novel_cannot_be_liked(self):
        """TC-012-09: like a banned / deleted novel → 404."""
        client = client_for(create_user())
        for state in (ModerationState.BANNED, ModerationState.DELETED):
            with self.subTest(state=state):
                Novel.objects.filter(pk=self.novel.pk).update(state=state)

                response = client.put(self.url)

                self.assertEqual(response.status_code, 404)
        self.assertEqual(Like.objects.count(), 0)

    def test_tc_012_10_novel_detail_is_liked(self):
        """TC-012-10: is_liked is null for guests, true / false for the signed-in user."""
        liker, other = create_user(), create_user()
        client_for(liker).put(self.url)
        detail = f"/api/v1/novels/{self.novel.id}/"

        self.assertIsNone(APIClient().get(detail).json()["is_liked"])
        self.assertTrue(client_for(liker).get(detail).json()["is_liked"])
        self.assertFalse(client_for(other).get(detail).json()["is_liked"])
        self.assertEqual(APIClient().get(detail).json()["total_likes"], 1)
