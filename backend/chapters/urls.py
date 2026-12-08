# Routes for this app. Included under /api/v1/ by api/urls.py.
from django.urls import path

from . import views

urlpatterns = [
    path("chapters/preview/", views.ChapterPreviewView.as_view(), name="chapter-preview"),
    path("images/", views.ChapterImageUploadView.as_view(), name="chapter-image-upload"),
    path("chapters/<int:pk>/", views.ChapterDetailView.as_view(), name="chapter-detail"),
    path("novels/<int:novel_id>/chapters/", views.NovelChapterListView.as_view(), name="novel-chapters"),
]
