# Routes for this app. Included under /api/v1/ by api/urls.py.
from django.urls import path

from . import views

urlpatterns = [
    path("novels/<int:novel_id>/chapters/", views.NovelChapterListView.as_view(), name="novel-chapters"),
]
