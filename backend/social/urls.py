# Routes for this app. Included under /api/v1/ by api/urls.py.
from django.urls import path

from . import views

urlpatterns = [
    path("novels/<int:pk>/like/", views.NovelLikeView.as_view(), name="novel-like"),
    path("chapters/<int:pk>/comments/", views.ChapterCommentListView.as_view(), name="chapter-comments"),
    path("comments/<int:pk>/", views.CommentDetailView.as_view(), name="comment-detail"),
]
