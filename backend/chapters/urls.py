# Routes for this app. Included under /api/v1/ by api/urls.py.
from django.urls import path

from . import batches, views

urlpatterns = [
    path("chapters/preview/", views.ChapterPreviewView.as_view(), name="chapter-preview"),
    path("images/", views.ChapterImageUploadView.as_view(), name="chapter-image-upload"),
    path("chapters/<int:pk>/", views.ChapterDetailView.as_view(), name="chapter-detail"),
    path("chapters/<int:pk>/restore/", views.ChapterRestoreView.as_view(), name="chapter-restore"),
    path("novels/<int:novel_id>/chapters/", views.NovelChapterListView.as_view(), name="novel-chapters"),
    # Mode 2 upload batches (req_005)
    path("novels/<int:novel_id>/batches/", batches.NovelBatchCreateView.as_view(), name="novel-batches"),
    path("batches/<int:batch_id>/", batches.BatchDetailView.as_view(), name="batch-detail"),
    path("batches/<int:batch_id>/chapters/<int:chapter_id>/", batches.BatchChapterView.as_view(),
         name="batch-chapter"),
    path("batches/<int:batch_id>/confirm/", batches.BatchConfirmView.as_view(), name="batch-confirm"),
]
